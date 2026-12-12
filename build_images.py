# Récupère les images des cours (cartes, schémas, courbes, photos) et prépare leur index : images/ + images.jsonl
# Même organisation que build_corpus.py : cours/<Matière>/<niveau>/... ; nécessite : pip install pypdf pillow
import json, re, sys, io, hashlib, collections, logging
logging.disable(logging.CRITICAL)
from pathlib import Path
try:
    from pypdf import PdfReader
    from PIL import Image
except ImportError:
    sys.exit("Il manque pypdf ou pillow. Tape d'abord dans le terminal :  pip install pypdf pillow")
ICI = Path(__file__).resolve().parent
RACINE = Path(sys.argv[1]) if len(sys.argv) > 1 else ICI / "cours"
OUT = ICI / "images"
MIN_COTE, MIN_AIRE, MAX_RATIO, MAX_PX = 110, 24000, 6.0, 1100

def niveau_de(parts):
    import unicodedata
    for p in parts:
        f = "".join(c for c in unicodedata.normalize("NFD", p.lower()) if unicodedata.category(c) != "Mn").strip()
        for pat, n in ((r"^6(e|eme)?$", "6e"), (r"^5(e|eme)?$", "5e"), (r"^4(e|eme)?$", "4e"), (r"^3(e|eme)?$", "3e"), (r"^2(nde|de)?$", "2nde"), (r"^1(ere|re)?$", "1ère"), (r"^(tle|terminale)$", "Terminale")):
            if re.match(pat, f): return n
    return ""

def propre(t):
    return re.sub(r"\s+", " ", (t or "").replace(" ", " ")).strip()

def legende(texte):
    for l in texte.splitlines():
        l = propre(l)
        if re.match(r"^(document|doc\.?|figure|fig\.?|carte|sch[ée]ma|croquis|courbe|graphique|tableau|photo|image|illustration)\s*[n°]*\s*\d*\s*[:\-–.]?", l, re.I) and 6 < len(l) < 160:
            return l
    return ""

def main():
    OUT.mkdir(exist_ok=True)
    fichiers = sorted(p for p in RACINE.rglob("*.pdf") if p.is_file())
    vus_hash, compte_hash, brut = {}, collections.Counter(), []
    for p in fichiers:
        parts = p.relative_to(RACINE).parts
        try: r = PdfReader(str(p))
        except Exception: continue
        for no, pg in enumerate(r.pages, 1):
            try: texte = pg.extract_text() or ""
            except Exception: texte = ""
            try: ims = list(pg.images)
            except Exception: continue
            for k, im in enumerate(ims):
                try:
                    img = Image.open(io.BytesIO(im.data)); img.load()
                except Exception: continue
                w, h = img.size
                if min(w, h) < MIN_COTE or w * h < MIN_AIRE or max(w, h) / min(w, h) > MAX_RATIO: continue
                g = img.convert("L").resize((16, 16)); px = list(g.getdata()); m = sum(px) / 256
                if max(px) - min(px) < 12: continue  # image vide / unie
                hh = hashlib.md5(bytes(int(v > m) for v in px) + bytes([w // 50, h // 50])).hexdigest()
                compte_hash[hh] += 1
                brut.append((hh, p, parts, no, k, img, texte))
    sortie, deja, n = [], set(), 0
    for hh, p, parts, no, k, img, texte in brut:
        if compte_hash[hh] >= 4 or hh in deja: continue  # logos, bandeaux et décors répétés
        deja.add(hh)
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGBA"); fond = Image.new("RGB", img.size, "white"); fond.paste(img, mask=img.split()[-1]); img = fond
        else: img = img.convert("RGB")
        if max(img.size) > MAX_PX: img.thumbnail((MAX_PX, MAX_PX))
        n += 1; nom = "%05d.jpg" % n
        img.save(OUT / nom, "JPEG", quality=82, optimize=True)
        lines = [propre(l) for l in texte.splitlines() if len(propre(l)) > 3]
        sortie.append({"id": n, "fichier": nom, "matiere": parts[0], "niveau": niveau_de(parts[:-1]), "source": "/".join(parts), "page": no,
                       "legende": legende(texte), "contexte": " ".join(lines)[:700], "w": img.size[0], "h": img.size[1]})
    with open(ICI / "images.jsonl", "w", encoding="utf8") as f:
        for r in sortie: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("%d fichiers lus, %d images gardées (logos et doublons écartés : %d)." % (len(fichiers), len(sortie), len(brut) - len(sortie)))

if __name__ == "__main__":
    main()
