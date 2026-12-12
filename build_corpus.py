# Lit tous les cours du dossier "cours" (PDF et Word .docx) et construit la mémoire de Jetson AI (corpus.jsonl).
# Organisation attendue : cours/<Matière>/<niveau>/... (6ème, 5ème, 4ème, 3ème, 2nde, 1ere, Tle)
import json, re, sys, zipfile, unicodedata, hashlib, html
from pathlib import Path
try:
    from pypdf import PdfReader
except ImportError:
    sys.exit("Il manque pypdf. Tape d'abord dans le terminal :  pip install pypdf")

ICI = Path(__file__).resolve().parent
RACINE = ICI / "cours"

def fold(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")

def niveau_de(parts):
    for p in parts:
        f = fold(p).strip()
        if re.match(r"^6(e|eme)?$", f): return "6e"
        if re.match(r"^5(e|eme)?$", f): return "5e"
        if re.match(r"^4(e|eme)?$", f): return "4e"
        if re.match(r"^3(e|eme)?$", f): return "3e"
        if re.match(r"^2(nde|de)?$", f): return "2nde"
        if re.match(r"^1(ere|re)?$", f): return "1ère"
        if re.match(r"^(tle|terminale)$", f): return "Terminale"
    return ""

def discipline_de(parts, nom, matiere):
    t = fold(" ".join(parts[1:] + [nom]))
    if "hist" in t and "geo" not in t: return "Histoire"
    if "geo" in t and "hist" not in t: return "Géographie"
    for p in parts[1:-1]:
        f = fold(p)
        if f.startswith("hist"): return "Histoire"
        if f.startswith("geo"): return "Géographie"
    return matiere

def lire_pdf(p):
    r = PdfReader(str(p))
    return "\n".join((pg.extract_text() or "") for pg in r.pages)

def lire_docx(p):
    with zipfile.ZipFile(p) as z:
        xml = z.read("word/document.xml").decode("utf8", "ignore")
    xml = re.sub(r"</w:p>", "\n", xml)
    xml = re.sub(r"<w:tab/>", " ", xml)
    return html.unescape(re.sub(r"<[^>]+>", "", xml))

def nettoyer(t):
    t = t.replace("\u00a0", " ").replace("\ufeff", "")
    lignes = [re.sub(r"[ \t]+", " ", l).strip() for l in t.splitlines()]
    return [l for l in lignes if l]

def decouper(lignes, cible=900, maxi=1500):
    morceaux, cur = [], ""
    for l in lignes:
        if cur and (len(cur) > maxi or (len(cur) > cible and re.search(r"[.:;!?]$", cur))):
            morceaux.append(cur); cur = cur.split("\n")[-1]  # petit recouvrement
        cur = (cur + "\n" + l) if cur else l
    if len(cur) > 80: morceaux.append(cur)
    return morceaux

def titre_lecon(texte, nom):
    m = re.search(r"LE[CÇ]ON\s*\d*\s*[:\-–]?\s*([^\n]{5,120})", texte[:4000], re.I)
    return m.group(1).strip() if m else Path(nom).stem

def empreintes(txt):
    mots = re.findall(r"[a-z0-9]+", fold(txt))
    return {hashlib.md5(" ".join(mots[i:i+6]).encode()).hexdigest()[:12] for i in range(0, max(len(mots) - 5, 0))}

def main():
    fichiers = [p for p in RACINE.rglob("*") if p.is_file() and not p.name.startswith("~$")
                and p.suffix.lower() in (".pdf", ".docx")]
    fichiers.sort(key=lambda p: (p.suffix.lower() != ".pdf", str(p)))  # PDF d'abord, Word ensuite
    vus, sortie, doublons, erreurs = set(), [], 0, []
    for p in fichiers:
        parts = p.relative_to(RACINE).parts
        matiere = parts[0]
        try:
            brut = lire_pdf(p) if p.suffix.lower() == ".pdf" else lire_docx(p)
        except Exception as e:
            erreurs.append((p.name, str(e)[:60])); continue
        lignes = nettoyer(brut)
        if not lignes: erreurs.append((p.name, "aucun texte")); continue
        texte = "\n".join(lignes)
        niv = niveau_de(parts[:-1]) or niveau_de([p.stem.split()[0]] if p.stem else [])
        disc = discipline_de(list(parts), p.name, matiere)
        lecon = titre_lecon(texte, p.name)
        kind = "sujet_corrige" if re.search(r"sujet|correct", fold(" ".join(parts))) else "cours"
        for m in decouper(lignes):
            emp = empreintes(m)
            if emp and len(emp & vus) / len(emp) >= 0.7:
                doublons += 1; continue
            vus |= emp
            sortie.append({"id": len(sortie), "matiere": matiere, "discipline": disc, "niveau": niv,
                           "lecon": lecon, "type": kind, "source": "/".join(parts), "texte": m})
    with open(ICI / "corpus.jsonl", "w", encoding="utf8") as f:
        for r in sortie: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{len(fichiers)} fichiers lus, {len(sortie)} extraits gardés, {doublons} doublons ignorés.")
    for e in erreurs: print("  Problème :", e)

if __name__ == "__main__":
    main()
