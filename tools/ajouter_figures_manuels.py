# Ajoute au catalogue d'images (images.jsonl + dossier images/) les pages des manuels de Mathématiques (figures, diagrammes, tableaux).
# Usage : python tools/ajouter_figures_manuels.py dossier_ocr dossier_manuels   (pdftoppm et Pillow nécessaires)
import json, re, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image
ICI = Path(__file__).resolve().parent.parent
OCR, MAN = Path(sys.argv[1]), Path(sys.argv[2])
T6 = {1: "Nombres entiers naturels", 2: "Nombres décimaux relatifs", 3: "Fractions", 4: "Proportionnalité", 5: "Statistique", 6: "Droites et points", 7: "Segments", 8: "Cercles et disques", 9: "Angles", 10: "Triangles", 11: "Parallélogramme", 12: "Pavés droits et cylindres droits", 13: "Figures symétriques par rapport à un point"}
DEB6 = {1: 5, 2: 12, 3: 20, 4: 27, 5: 34, 6: 40, 7: 49, 8: 55, 9: 61, 10: 68, 11: 75, 12: 83, 13: 90}
T4 = {1: "Nombres décimaux relatifs", 2: "Angles", 3: "Nombres rationnels", 4: "Distances", 5: "Calcul littéral", 6: "Cercles et triangles", 7: "Équations et inéquations", 8: "Vecteurs", 9: "Symétries et translations", 10: "Statistique", 11: "Perspective cavalière"}
def propre(t): return re.sub(r"\s+", " ", t).strip()
def lire(f): return propre(f.read_text(encoding="utf8", errors="ignore")) if f.exists() else ""
def blanche(img):
    g = img.convert("L").resize((40, 40)); px = list(g.tobytes())
    return max(px) - min(px) < 40
images = [json.loads(l) for l in open(ICI / "images.jsonl", encoding="utf8")]
images = [i for i in images if not i.get("source", "").startswith("Manuels/Mathématiques/")]
nid = max([i["id"] for i in images] + [0])
(ICI / "images").mkdir(exist_ok=True)
for f in (ICI / "images").glob("man_*.jpg"): f.unlink()
tmp = Path(tempfile.mkdtemp())
def ajoute(img, nom, niveau, lecon, source, page, ctx):
    global nid
    if blanche(img): return
    nid += 1
    if max(img.size) > 1100: img.thumbnail((1100, 1100))
    img.convert("RGB").save(ICI / "images" / nom, "JPEG", quality=72, optimize=True)
    images.append({"id": nid, "fichier": nom, "matiere": "Mathématiques", "niveau": niveau, "source": source, "page": page, "lecon": lecon,
                   "legende": "Page du manuel – " + lecon + " (page %d)" % page, "contexte": ctx[:700], "w": img.size[0], "h": img.size[1]})
# 6e : planches de 2 pages
src6 = "Manuels/Mathématiques/6e/Manuel Sésamath 6e"
for p in range(1, 100):
    subprocess.run(["pdftoppm", "-r", "120", "-f", str(p), "-l", str(p), "-png", "-singlefile", str(MAN / "Manuel_sesamath_6ème-1.pdf"), str(tmp / "p")], check=True)
    im = Image.open(tmp / "p.png").convert("RGB"); w, h = im.size
    for hmoit in "LR":
        n = 0
        for k, d in DEB6.items():
            if p > d or (p == d and hmoit == "R"): n = k
        if not n: continue
        crop = im.crop((0, 0, w // 2, h)) if hmoit == "L" else im.crop((w // 2, 0, w, h))
        pg = 2 * p - 2 if hmoit == "L" else 2 * p - 1
        lecon = "LEÇON %d : %s" % (n, T6[n].upper())
        ajoute(crop, "man_6e_%03d%s.jpg" % (p, hmoit), "6e", lecon, src6, pg, lire(OCR / "6e" / ("%03d%s.txt" % (p, hmoit))))
# 4e : une page par fichier ; la leçon vient de l'en-tête de la page (comme dans ajouter_manuels.py)
src4 = "Manuels/Mathématiques/4e/Manuel Pyramide 4e"
cur = 0
for p in range(1, 195):
    t = (OCR / "4e" / ("%03d.txt" % p)).read_text(encoding="utf8", errors="ignore") if (OCR / "4e" / ("%03d.txt" % p)).exists() else ""
    m = re.search(r"Le[cç]on\s*(\d+)", "\n".join([l.strip() for l in t.splitlines() if len(l.strip()) > 2][:8]))
    if m and cur <= int(m.group(1)) <= min(cur + 1, 11): cur = int(m.group(1))
    if not cur: continue
    subprocess.run(["pdftoppm", "-r", "110", "-f", str(p), "-l", str(p), "-png", "-singlefile", str(MAN / "PYRAMIDE_4e_2.pdf"), str(tmp / "q")], check=True)
    ajoute(Image.open(tmp / "q.png").convert("RGB"), "man_4e_%03d.jpg" % p, "4e", "LEÇON %d : %s" % (cur, T4[cur].upper()), src4, p, propre(t))
with open(ICI / "images.jsonl", "w", encoding="utf8") as f:
    for r in images: f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(len(images), "images au total")
