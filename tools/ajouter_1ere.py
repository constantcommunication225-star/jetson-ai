# Range les cours de Première (séries A, C, D) puis les ajoute au corpus et aux images de Jetson AI, SANS toucher au reste.
# Usage : python tools/ajouter_1ere.py <dossier_1rd> <dossier_sortie_rangé> [--corpus]
# Règles : matières communes (philosophie, arts plastiques, musique, EPS) -> séries A, C et D ; sciences -> la série de leur dossier ;
# un même fichier présent en C et en D (Physique-Chimie) -> séries C et D. Relançable sans danger. Ne lance jamais build_corpus.py.
import json, re, sys, io, hashlib, shutil, collections, logging, unicodedata
logging.disable(logging.CRITICAL)
from pathlib import Path
from pypdf import PdfReader
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lire_formules import lire_pdf as lire_formules

ICI = Path(__file__).resolve().parent.parent
SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2])
LOT = "1ere-v46"
SEL = sys.argv[sys.argv.index("--matieres") + 1].split(",") if "--matieres" in sys.argv else None  # ne refaire que ces matières
COMMUN = {"philo": "Philosophie", "aplastique": "Arts plastiques", "musique": "Musique", "eps": "EPS"}
SCI = {"math": "Mathématiques", "pc": "Physique-Chimie", "svt": "SVT"}
FORMULES = ("Mathématiques", "Physique-Chimie")
MOTS = {"vih": "VIH", "sida": "SIDA", "edhc": "EDHC"}

# les noms de fichiers ont perdu leurs apostrophes : on les remet
APOS = [(r"\bLiIntroduction\b", "L'introduction"), (r"\bLintroduction\b", "L'introduction"), (r"\bLessai\b", "L'essai"), (r"\bLéthanol\b", "L'éthanol"), (r"\bLévolution\b", "L'évolution"),
        (r"\bLhistoire\b", "L'histoire"), (r"\blhistoire\b", "l'histoire"), (r"\bdun\b", "d'un"), (r"\bdune\b", "d'une"), (r"\bdions\b", "d'ions"), (r"\bloptique\b", "l'optique"), (r"\bdAfrique\b|\bdafrique\b", "d'Afrique"),
        (r"\blespace\b", "l'espace"), (r"\bdeau\b", "d'eau"), (r"\bimpôt\b", "l'impôt") if False else (r"\blimpôt\b", "l'impôt"), (r"\bCexode\b", "Exode"), (r"\bhabitat\b", "habitat"), (r"\bloptique\b", "l'optique"),
        (r"\bLamplificateur\b|\bLamplificateur\b", "L'amplificateur"), (r"\bdhabitat\b", "d'habitat"), (r"\bdivoire\b", "d'Ivoire"), (r"\bdAfrique\b", "d'Afrique"), (r"\bLintroduction\b", "L'introduction"), (r"\bLabsorption\b", "L'absorption")]
def dec(s): return re.sub(r"#U([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), s)
def fold(s): return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")
def phrase(t):
    t = re.sub(r"[_]+", " ", t); t = re.sub(r"\s*-\s*copie\b|\(\d+\)|\b(?:ok|okok|valid[ée]?|d[ée]finitif)\b", "", t, flags=re.I)
    t = re.sub(r"\s+", " ", t).strip(" .-_")
    if t.isupper() or sum(c.isupper() for c in t) > 0.6 * max(1, sum(c.isalpha() for c in t)): t = t.lower()
    t = t[:1].upper() + t[1:]
    t = " ".join(MOTS.get(w.lower(), w) for w in t.split(" "))
    for a, b in APOS: t = re.sub(a, b, t)
    return t
def page1(p, n=1500):
    try: return (PdfReader(str(p)).pages[0].extract_text() or "")[:n]
    except Exception: return ""
def contenu_num(txt):
    m = re.search(r"LE[CÇ]ON\s*(?:N°)?\s*(\d+)", txt, re.I)
    return int(m.group(1)) if m else None

def classer(p):
    """-> dict(matiere, niveau, series, numero, titre, kind) ou None (à écarter)"""
    rel = p.relative_to(SRC).parts; serie = rel[0].upper(); dossier = fold(dec(rel[1])); nom = dec(p.stem); txt = page1(p)
    if dec(p.suffix).lower() != ".pdf": return None
    if "TC-Maths" in nom or dossier.startswith("technologie"):  # leçon de Terminale C rangée par erreur dans MATH ou dans « Technologie »
        return dict(matiere="Mathématiques", niveau="Terminale", series=["C"], numero=13, titre="Leçon 13 : Nombres complexes et géométrie du plan", cat="Autres niveaux/Terminale C/Mathématiques")
    if dossier == "fr":  # les dossiers FR contiennent en réalité des cours de 6ème (et 1 de 3ème)
        if nom.startswith("3e_EDHC"): return dict(matiere="EDHC", niveau="3e", series=None, numero=12, titre="Leçon 12 : La protection des parcs nationaux", cat="Autres niveaux/3e/EDHC")
        return dict(matiere="Français", niveau="6e", series=None, numero=nom, titre=phrase(re.sub(r"^6e_", "", nom)), cat="Autres niveaux/6e/Français")
    if dossier in COMMUN:
        m = COMMUN[dossier]
        if re.match(r"4[eè]me EPS", nom): 
            n = int(re.search(r"(\d+)", nom.split("_")[1]).group(1)); return dict(matiere="EPS", niveau="4e", series=None, numero=n, titre="Leçon %d : %s" % (n, phrase(nom.split("_", 2)[-1])), cat="Autres niveaux/4e/EPS")
        if m == "Philosophie":
            k = re.search(r"Le[çc]\s*(\d+)_(.+)", nom); n = int(k.group(1)); t = k.group(2)
        elif m == "Arts plastiques":
            k = re.search(r"_L(\d+)_(.+)", nom); n = int(k.group(1)); t = k.group(2)
        elif m == "Musique":
            k = re.search(r"_L(\d+)\s+(.+)", nom); n = int(k.group(1)); t = k.group(2)
        else:
            k = re.search(r"_L(\d+)_\s*(.+)", nom); n = int(k.group(1)); t = k.group(2)
        cn = contenu_num(txt) if m == "Arts plastiques" else None  # un fichier AP porte le numéro d'une autre leçon : on croit le contenu
        return dict(matiere=m, niveau="1ère", series=["A", "C", "D"], numero=cn or n, titre="Leçon %d : %s" % (cn or n, phrase(t)), cat="Première/Toutes séries (A, C, D)/" + m, ap_nom=n)
    if dossier in SCI:
        m = SCI[dossier]
        if "TC-Maths" in nom or re.search(r"LEÇON 13 : NOMBRES COMPLEXES", txt) and "terminale" in fold(txt[:400]):
            return dict(matiere="Mathématiques", niveau="Terminale", series=["C"], numero=13, titre="Leçon 13 : Nombres complexes et géométrie du plan", cat="Autres niveaux/Terminale C/Mathématiques")
        if m == "Mathématiques":
            if re.search(r"1cmathl2", nom, re.I): return dict(matiere=m, niveau="1ère", series=["C"], numero=2, titre="Leçon 2 : Barycentre", cat="Première/Série C/Mathématiques")
            k = re.search(r"le[çc]on[\s-]*(\d+)\s*(.*)", nom, re.I); n = int(k.group(1))
            return dict(matiere=m, niveau="1ère", series=[serie], numero=n, titre="Leçon %d : %s" % (n, phrase(k.group(2))), cat="Première/Série %s/Mathématiques" % serie)
        if m == "SVT":
            k = re.search(r"_L(\d+)_\s*(.+)", nom)
            if k: n, t = int(k.group(1)), k.group(2)
            else:
                k2 = re.search(r"LE[CÇ]ON\s*(\d+)\s*:\s*([^\n]{5,80})", txt, re.I); n, t = int(k2.group(1)), k2.group(2)
            return dict(matiere=m, niveau="1ère", series=[serie], numero=n, titre="Leçon %d : %s" % (n, phrase(t)), cat="Première/Série %s/SVT" % serie)
        # Physique-Chimie
        k = re.search(r"(?:CD|C)[-_ ]*(C|P)[_ ]*([\d]+)(?:,\d+)?\s*(.*)", nom)
        if k:
            disc = "Chimie" if k.group(1) == "C" else "Physique"; t = k.group(3)
        else:
            t2 = re.search(r"TITRE DE LA LEÇON\s*:?\s*([^\n]{4,90})", txt, re.I) or re.search(r"TITRE[^\n]{0,20}:\s*([^\n]{4,90})", txt, re.I)
            disc, t = ("Physique", t2.group(1) if t2 else nom)
        return dict(matiere=m, niveau="1ère", series=None, numero=0, titre="%s : %s" % (disc, phrase(t)), cat="Première/Physique-Chimie", pc=True)
    return None

def rassembler():
    fichiers = sorted(p for p in SRC.rglob("*") if p.is_file())
    groupes, rejets = collections.defaultdict(list), []
    for p in fichiers:
        h = hashlib.md5(p.read_bytes()).hexdigest()
        c = classer(p)
        if c is None: rejets.append((dec(p.name), "fichier incomplet ou non reconnu (pas un PDF)")); continue
        c.update(chemin=p, origine="/".join(dec(x) for x in p.relative_to(SRC).parts), serie_dossier=p.relative_to(SRC).parts[0].upper(), h=h)
        groupes[h].append(c)
    lecons = []
    for h, L in groupes.items():
        # même contenu : on garde une copie ; Physique-Chimie vue en C et en D -> séries C et D
        L.sort(key=lambda c: (bool(re.search(r"\(\d+\)", c["origine"])), len(c["origine"])))
        base = dict(L[0])
        if base.get("pc"):
            base["series"] = sorted({c["serie_dossier"] for c in L if c["serie_dossier"] in ("C", "D")}) or ["C", "D"]
            base["cat"] = "Première/%s/Physique-Chimie" % ("Séries C et D" if len(base["series"]) == 2 else "Série " + base["series"][0])
        if base["niveau"] == "Terminale": base["series"] = ["C"]
        # un fichier de nom sans rapport (ex. s.pdf, ssss.pdf) renommé d'après son contenu
        base["renomme"] = bool(re.fullmatch(r"s+", fold(dec(L[0]["chemin"].stem)))) or any(re.fullmatch(r"s+", fold(dec(c["chemin"].stem))) for c in L if c is not base)
        for c in L[1:]:
            if True: rejets.append((c["origine"], "copie identique de « %s »" % base["origine"]))
        lecons.append(base)
    # deuxième passe : deux fichiers pour la même leçon d'une matière/série (ex. suites numériques x2 non identiques) -> garde le plus long
    final, vus = [], {}
    for c in sorted(lecons, key=lambda c: -len(PdfReader(str(c["chemin"])).pages) if c["chemin"].suffix.lower() == ".pdf" else 0):
        k = (c["matiere"], c["niveau"], tuple(c["series"] or []), c["numero"] if not c.get("pc") else c["titre"])
        if k in vus and c["numero"] != 0 or (c.get("pc") and k in vus):
            rejets.append((c["origine"], "même leçon que « %s » (version plus complète gardée)" % vus[k])); continue
        vus[k] = c["origine"]; final.append(c)
    return final, rejets

def ranger(lecons):
    if OUT.exists(): shutil.rmtree(OUT)
    par = collections.defaultdict(list)
    for L in lecons: par[L["cat"]].append(L)
    index = ["INDEX DES COURS DE PREMIÈRE (A, C, D) — rangés par série, matière et numéro de leçon", "",
             "Règle : philosophie, arts plastiques, musique et EPS valent pour les séries A, C et D ; les sciences sont rangées dans la série de leur dossier d'origine ; la Physique-Chimie présente en C et en D est rangée dans « Séries C et D ».", ""]
    for cat in sorted(par):
        rep = OUT / cat; rep.mkdir(parents=True, exist_ok=True)
        Ls = sorted(par[cat], key=lambda L: (L["numero"] if isinstance(L["numero"], int) else 0, L["titre"]))
        index.append("== %s (%d leçons)" % (cat, len(Ls)))
        for L in Ls:
            n = L["numero"] if isinstance(L["numero"], int) and L["numero"] else 0
            nm = ("%02d - " % n if n else "") + re.sub(r"[\\/*?\"<>|]", " ", re.sub(r"^(Leçon \d+ : )", "", L["titre"]).replace(" : ", " - "))[:110].strip() + ".pdf"
            shutil.copy(L["chemin"], rep / nm); L["fichier"] = "%s/%s" % (cat, nm)
            index.append("   %s%s" % (nm, "   [renommé / déplacé depuis : %s]" % L["origine"] if L["renomme"] or L["serie_dossier"] != (L["series"] or [""])[0] and L["niveau"] != "1ère" or L["cat"].startswith("Autres") else ""))
        nums = sorted(L["numero"] for L in Ls if isinstance(L["numero"], int) and L["numero"])
        if nums and not any(L.get("pc") for L in Ls):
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

def etiquette(L):
    s = L["series"]
    if not s or L["niveau"] != "1ère" or len(s) == 3: return L["titre"]
    return "%s (1ère %s)" % (L["titre"], " et ".join(s))

def corpus(lecons):
    cp = ICI / "corpus.jsonl"
    ancien = [json.loads(l) for l in open(cp, encoding="utf8")]
    garde = [d for d in ancien if not (d.get("lot") == LOT and (SEL is None or d["matiere"] in SEL))]
    nid = max(d["id"] for d in garde) + 1; neuf = []; deja = 0
    # empreintes du corpus existant pour ne pas ré-ajouter ce qui y est déjà (cours de 6ème en Français)
    exist = {}
    for d in garde:
        if d["niveau"] in ("6e", "3e") and d["matiere"] in ("Français", "EDHC"): exist.setdefault((d["niveau"], d["matiere"]), set()).update(empreintes(d["texte"]))
    for L in sorted(lecons, key=lambda L: (L["cat"], str(L["numero"]), L["titre"])):
        if SEL and L["matiere"] not in SEL: continue
        try: brut = lire_formules(L["chemin"]) if L["matiere"] in FORMULES else "\n".join((pg.extract_text() or "") for pg in PdfReader(str(L["chemin"])).pages)
        except Exception as e: print("  Problème lecture", L["origine"], e); continue
        lignes = nettoyer(brut)
        if not lignes: print("  Aucun texte :", L["origine"]); continue
        vus = set(); ex = exist.get((L["niveau"], L["matiere"]), set()); gardes = 0
        for m in decouper(lignes):
            emp = empreintes(m)
            if emp and len(emp & ex) / len(emp) >= 0.6: deja += 1; continue
            if emp and len(emp & vus) / len(emp) >= 0.7: continue
            vus |= emp
            e = {"id": nid, "matiere": L["matiere"], "discipline": L["matiere"], "niveau": L["niveau"], "lecon": etiquette(L), "type": "cours", "source": L["fichier"], "texte": m, "lot": LOT}
            if L["series"] and L["niveau"] in ("1ère", "Terminale"): e["series"] = L["series"]
            neuf.append(e); nid += 1; gardes += 1
        if gardes == 0: L["deja"] = True
    with open(cp, "w", encoding="utf8") as f:
        for d in garde + neuf: f.write(json.dumps(d, ensure_ascii=False) + "\n")
    return len(ancien) - len(garde), len(neuf), deja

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
        if d.get("lot") == LOT:
            try: (ICI / "images" / d["fichier"]).unlink()
            except Exception: pass
    garde = [d for d in ancien if d.get("lot") != LOT]
    connus = set()
    for d in garde:
        try: im = Image.open(ICI / "images" / d["fichier"]); im.load(); connus.add(hash_img(im)[0])
        except Exception: pass
    nid = max([d["id"] for d in garde] + [0]) + 1; brut, cnt = [], collections.Counter()
    for L in lecons:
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
        e = {"id": nid, "fichier": nom, "matiere": L["matiere"], "niveau": L["niveau"], "source": L["fichier"], "page": no, "legende": legende(texte), "contexte": " ".join(lines)[:700], "w": img.size[0], "h": img.size[1], "lot": LOT}
        if L["series"] and L["niveau"] in ("1ère", "Terminale"): e["series"] = L["series"]
        neuf.append(e); nid += 1
    with open(ip, "w", encoding="utf8") as f:
        for d in garde + neuf: f.write(json.dumps(d, ensure_ascii=False) + "\n")
    return len(neuf), len(brut) - len(neuf)

if __name__ == "__main__":
    lecons, rejets = rassembler()
    index = ranger(lecons)
    index += ["== FICHIERS ÉCARTÉS (doublons ou incomplets)"] + ["   %s : %s" % r for r in rejets]
    (OUT / "INDEX-1ere.txt").write_text("\n".join(index), encoding="utf8")
    print("\n".join(index))
    if "--corpus" in sys.argv:
        r, n, dj = corpus(lecons); print("Corpus : %d anciennes entrées du même lot remplacées, %d extraits ajoutés, %d extraits déjà présents (non ré-ajoutés)." % (r, n, dj))
        if SEL: sys.exit(0)
        n, e = images(lecons); print("Images : %d ajoutées, %d écartées (logos, doublons)." % (n, e))
