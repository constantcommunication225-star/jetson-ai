# Range les cours de 5e (dossier reçu), puis les ajoute au corpus et aux images de Jetson AI SANS toucher au reste.
# Usage : python tools/ajouter_5e.py <dossier_5ieme> <dossier_sortie_rangé>
# Idempotent : relancer remplace les entrées 5e déjà ajoutées par ce script. Ne lance jamais build_corpus.py.
import json, re, sys, io, os, hashlib, shutil, collections, logging, unicodedata
logging.disable(logging.CRITICAL)
from pathlib import Path
from pypdf import PdfReader
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lire_formules import lire_pdf as lire_formules

ICI = Path(__file__).resolve().parent.parent
SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2])
DOSS = {"anglais": "Anglais", "aplastique": "Arts plastiques", "edhc": "EDHC", "math": "Mathématiques", "musique": "Musique", "pc": "Physique-Chimie", "svt": "SVT",
        "technologie de l'information et de la communication": "Informatique-TIC", "eps": "EPS", "fr": "Français"}
FORMULES = ("Mathématiques", "Physique-Chimie")
MOTS = {"vih": "VIH", "sida": "SIDA", "ist": "IST", "tice": "TICE", "eps": "EPS"}

def dec(s): return re.sub(r"#U([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), s)
def fold(s): return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")
def phrase(t):
    t = re.sub(r"[_]+", " ", t); t = re.sub(r"\s*-\s*copie\b", "", t, flags=re.I); t = re.sub(r"\(\d+\)", "", t)
    t = re.sub(r"\s+", " ", t).strip(" .-_")
    if t.isupper() or sum(c.isupper() for c in t) > 0.6 * max(1, sum(c.isalpha() for c in t)): t = t.lower()
    t = t[:1].upper() + t[1:]
    return " ".join(MOTS.get(w.lower().strip(",.;:"), w) if w.lower().strip(",.;:") in MOTS else w for w in t.split(" "))

def premiere_page(p, n=1800):
    try: return (PdfReader(str(p)).pages[0].extract_text() or "")[:n]
    except Exception: return ""

def identifier(p, matiere):
    """-> (numéro, titre) ; numéro = int ou (unité, leçon) pour l'anglais."""
    nom = dec(p.stem); txt = premiere_page(p)
    if matiere == "Anglais":
        m = re.search(r"unit\w*\s*(\d+)[\W_]+(?:le[çc]on|lesson|l\.esson)\s*(\d+)", fold(nom).replace("é", "e"), re.I)
        u, l = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
        t = re.search(r"LESSON\s*\d+\s*[:\-–]\s*([^\n]{3,130})", txt, re.I) or re.search(r"Lesson\s*\d+\s*:\s*([^\n]{3,130})", txt)
        return (u, l), "Unit %d, Lesson %d : %s" % (u, l, phrase(t.group(1)) if t else "")
    if matiere == "Informatique-TIC":
        m = re.search(r"_S(\d)_(.+)$", nom); n = int(m.group(1)); return n, "Séquence %d : %s" % (n, phrase(m.group(2)))
    pats = {"Mathématiques": r"l[eèéê]?[çc]on\s*(\d+)\s*[_ ]*(.*)", "EDHC": r"L_(\d+)_(.+)", "EPS": r"L[eéè]?[çc]on\s*(\d+)_(.+)", "Musique": r"_L(\d+)[ _-]+(.+)"}
    m = re.search(pats.get(matiere, r"_L(\d+)_(.+)"), nom, re.I)
    if m and not re.search(r"^S+\.?$|^S{2,}", nom):
        if matiere == "Mathématiques":  # le titre officiel est écrit dans le PDF
            t = re.search(r"CLASSE DE CINQUI[EÈ]ME\s*:\s*([^\n]{4,100})", txt)
            if t: return int(m.group(1)), "Leçon %d : %s" % (int(m.group(1)), phrase(t.group(1)))
        return int(m.group(1)), "Leçon %d : %s" % (int(m.group(1)), phrase(m.group(2)))
    m = re.search(r"Le[çc]on\s*(\d+)\s*[:\-–]\s*([^\n]{5,140})", txt, re.I)  # nom illisible : on lit le titre dans le PDF
    if m: return int(m.group(1)), "Leçon %d : %s" % (int(m.group(1)), phrase(re.sub(r"\s+", " ", m.group(2))))
    return 0, phrase(nom)

def rassembler():
    lecons, rejets, vus_hash = {}, [], {}
    def suspect(p):
        # nom sans rapport avec le contenu (S.pdf, SSSS.pdf, « EPS » rangé dans MATH…) : passe en dernier pour ne jamais être préféré à un fichier bien nommé
        n = dec(p.stem); d = fold(dec(p.relative_to(SRC).parts[0]))
        return bool(re.fullmatch(r"s+", fold(n))) or (d == "math" and "eps" in fold(n)) or p.parent == SRC
    fichiers = sorted((p for p in SRC.rglob("*.pdf") if p.is_file()), key=lambda p: (suspect(p), str(p)))
    for p in fichiers:
        dossier = dec(p.relative_to(SRC).parts[0]); matiere = DOSS.get(fold(dossier))
        if not matiere:
            if p.parent == SRC or fold(dossier).endswith(".pdf"):
                m2 = re.match(r"(PC|SVT|AP|MATH|EPS|EDHC)", dec(p.name))  # fichier posé à la racine
                matiere = {"PC": "Physique-Chimie", "SVT": "SVT", "AP": "Arts plastiques", "MATH": "Mathématiques", "EPS": "EPS", "EDHC": "EDHC"}.get(m2.group(1)) if m2 else None
            if not matiere: rejets.append((dec(p.name), "dossier inconnu")); continue
        h = hashlib.md5(p.read_bytes()).hexdigest()
        txt1 = premiere_page(p)
        # fichier rangé dans la mauvaise discipline : on le reconnaît à son contenu
        if re.search(r"CLASSE DE CINQUIEME\s*:\s*NOMBRES? PREMIERS|THEME\s*:\s*CALCULS", txt1): matiere_reelle = "Mathématiques"
        else: matiere_reelle = matiere
        numero, titre = identifier(p, matiere_reelle)
        cle = (matiere_reelle, numero)
        if h in vus_hash:
            rejets.append((dec(p.name), "copie identique de « %s »" % vus_hash[h])); continue
        if cle in lecons and numero != 0:
            rejets.append((dec(p.name), "même leçon déjà présente (%s)" % lecons[cle]["titre"])); continue
        vus_hash[h] = dec(p.name)
        lecons[cle] = {"chemin": p, "matiere": matiere_reelle, "numero": numero, "titre": titre, "origine": "%s/%s" % (dossier, dec(p.name)), "corrige": matiere_reelle != matiere or (dec(p.name).startswith(("S", "s")) and len(dec(p.stem)) < 6)}
    return lecons, rejets

def nom_propre(L):
    n = L["numero"]; pref = ("U%d-L%d" % n) if isinstance(n, tuple) else "%02d" % n
    t = re.sub(r"[\\/:*?\"<>|]", " ", L["titre"]); t = re.sub(r"\s+", " ", t).strip()[:110]
    return "%s - %s.pdf" % (pref, t)

def ranger(lecons):
    if OUT.exists(): shutil.rmtree(OUT)
    index = ["INDEX DES COURS DE 5ème (rangés par discipline et par numéro de leçon)", ""]
    par = collections.defaultdict(list)
    for L in lecons.values(): par[L["matiere"]].append(L)
    for mat in sorted(par):
        rep = OUT / "5ème" / mat; rep.mkdir(parents=True, exist_ok=True)
        Ls = sorted(par[mat], key=lambda L: (L["numero"] if isinstance(L["numero"], tuple) else (L["numero"], 0)))
        index.append("== %s (%d leçons)" % (mat, len(Ls)))
        for L in Ls:
            nm = nom_propre(L); shutil.copy(L["chemin"], rep / nm); L["fichier"] = "%s/5ème/%s" % (mat, nm)
            index.append("   %s%s" % (nm, "   [déplacé / renommé depuis : %s]" % L["origine"] if L["corrige"] else ""))
        nums = sorted(L["numero"] for L in Ls if isinstance(L["numero"], int))
        if nums:
            manque = [i for i in range(1, nums[-1] + 1) if i not in nums]
            if manque: index.append("   ⚠ numéros de leçon absents : %s" % ", ".join(map(str, manque)))
        index.append("")
    return index

def nettoyer(t):
    t = t.replace(" ", " ").replace("﻿", "")
    L = [re.sub(r"[ \t]+", " ", l).strip() for l in t.splitlines()]
    return [l for l in L if l]
def decouper(lignes, cible=900, maxi=1500):
    out, cur = [], ""
    for l in lignes:
        if cur and (len(cur) > maxi or (len(cur) > cible and re.search(r"[.:;!?]$", cur))):
            out.append(cur); cur = cur.split("\n")[-1]
        cur = (cur + "\n" + l) if cur else l
    if len(cur) > 80: out.append(cur)
    return out
def empreintes(txt):
    mots = re.findall(r"[a-z0-9]+", fold(txt))
    return {hashlib.md5(" ".join(mots[i:i + 6]).encode()).hexdigest()[:12] for i in range(0, max(len(mots) - 5, 0))}

def corpus(lecons):
    cp = ICI / "corpus.jsonl"
    ancien = [json.loads(l) for l in open(cp, encoding="utf8")]
    garde = [d for d in ancien if not (d.get("niveau") == "5e" and d.get("type") == "cours" and EST_A_NOUS(d.get("source", "")))]
    nid = max(d["id"] for d in garde) + 1; neuf = []
    for L in sorted(lecons.values(), key=lambda L: (L["matiere"], str(L["numero"]))):
        try: brut = lire_formules(L["chemin"]) if L["matiere"] in FORMULES else "\n".join((pg.extract_text() or "") for pg in PdfReader(str(L["chemin"])).pages)
        except Exception as e: print("  Problème lecture", L["origine"], e); continue
        lignes = nettoyer(brut)
        if not lignes: print("  Aucun texte :", L["origine"]); continue
        vus = set()
        for m in decouper(lignes):
            emp = empreintes(m)
            if emp and len(emp & vus) / len(emp) >= 0.7: continue
            vus |= emp
            neuf.append({"id": nid, "matiere": L["matiere"], "discipline": L["matiere"], "niveau": "5e", "lecon": L["titre"], "type": "cours", "source": L["fichier"].replace("/5ème/", "/5ème/", 1), "texte": m}); nid += 1
    with open(cp, "w", encoding="utf8") as f:
        for d in garde + neuf: f.write(json.dumps(d, ensure_ascii=False) + "\n")
    return len(ancien) - len(garde), len(neuf)

def EST_A_NOUS(src):
    # sources écrites par ce script : <Matière ajoutée>/5ème/... (l'Histoire-Géographie 5e et la progression ne sont jamais touchées)
    return src.split("/")[0] in set(DOSS.values()) and "/5ème/" in src
MIN_COTE, MIN_AIRE, MAX_RATIO, MAX_PX = 110, 24000, 6.0, 1100
def propre(t): return re.sub(r"\s+", " ", (t or "").replace("\xa0", " ")).strip()
def legende(texte):
    for l in texte.splitlines():
        l = propre(l)
        if re.match(r"^(document|doc\.?|figure|fig\.?|carte|sch[ée]ma|croquis|courbe|graphique|tableau|photo|image|illustration)\s*[n°]*\s*\d*\s*[:\-–.]?", l, re.I) and 6 < len(l) < 160: return l
    return ""
def hash_img(img):
    w, h = img.size; g = img.convert("L").resize((16, 16)); px = list(g.getdata()); m = sum(px) / 256
    return hashlib.md5(bytes(int(v > m) for v in px) + bytes([w // 50, h // 50])).hexdigest(), px
def images(lecons):
    ip = ICI / "images.jsonl"; (ICI / "images").mkdir(exist_ok=True)
    ancien = [json.loads(l) for l in open(ip, encoding="utf8")]
    for d in ancien:
        if d.get("niveau") == "5e" and EST_A_NOUS(d.get("source", "")):
            try: (ICI / "images" / d["fichier"]).unlink()
            except Exception: pass
    garde = [d for d in ancien if not (d.get("niveau") == "5e" and EST_A_NOUS(d.get("source", "")))]
    connus = set()
    for d in garde:
        try: im = Image.open(ICI / "images" / d["fichier"]); im.load(); connus.add(hash_img(im)[0])
        except Exception: pass
    nid = max([d["id"] for d in garde] + [0]) + 1; brut, cnt = [], collections.Counter()
    for L in lecons.values():
        try: r = PdfReader(str(L["chemin"]))
        except Exception: continue
        for no, pg in enumerate(r.pages, 1):
            try: texte = pg.extract_text() or ""
            except Exception: texte = ""
            try: ims = list(pg.images)
            except Exception: continue
            for im in ims:
                try: img = Image.open(io.BytesIO(im.data)); img.load()
                except Exception: continue
                w, h = img.size
                if min(w, h) < MIN_COTE or w * h < MIN_AIRE or max(w, h) / min(w, h) > MAX_RATIO: continue
                hh, px = hash_img(img)
                if max(px) - min(px) < 12: continue
                cnt[hh] += 1; brut.append((hh, L, no, img, texte))
    neuf, deja = [], set()
    for hh, L, no, img, texte in brut:
        if cnt[hh] >= 4 or hh in deja or hh in connus: continue
        deja.add(hh)
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGBA"); fond = Image.new("RGB", img.size, "white"); fond.paste(img, mask=img.split()[-1]); img = fond
        else: img = img.convert("RGB")
        if max(img.size) > MAX_PX: img.thumbnail((MAX_PX, MAX_PX))
        nom = "%05d.jpg" % nid; img.save(ICI / "images" / nom, "JPEG", quality=82, optimize=True)
        lines = [propre(l) for l in texte.splitlines() if len(propre(l)) > 3]
        neuf.append({"id": nid, "fichier": nom, "matiere": L["matiere"], "niveau": "5e", "source": L["fichier"], "page": no, "legende": legende(texte), "contexte": " ".join(lines)[:700], "w": img.size[0], "h": img.size[1]}); nid += 1
    with open(ip, "w", encoding="utf8") as f:
        for d in garde + neuf: f.write(json.dumps(d, ensure_ascii=False) + "\n")
    return len(neuf), len(brut) - len(neuf)

if __name__ == "__main__":
    lecons, rejets = rassembler()
    index = ranger(lecons)
    index += ["== FICHIERS ÉCARTÉS (doublons)"] + ["   %s : %s" % r for r in rejets]
    (OUT / "INDEX-5eme.txt").write_text("\n".join(index), encoding="utf8")
    print("\n".join(index))
    if "--corpus" in sys.argv:
        r, n = corpus(lecons); print("Corpus : %d anciennes entrées 5e remplacées, %d extraits ajoutés." % (r, n))
        n, e = images(lecons); print("Images : %d ajoutées, %d écartées (logos, doublons)." % (n, e))
