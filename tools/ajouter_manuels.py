# Ajoute au corpus le texte lu (OCR) des manuels : Sésamath 6e et Pyramide 4e. Usage : python tools/ajouter_manuels.py dossier_ocr
import json, re, sys
from pathlib import Path
ICI = Path(__file__).resolve().parent.parent
OCR = Path(sys.argv[1])
T6 = {1: "Nombres entiers naturels", 2: "Nombres décimaux relatifs", 3: "Fractions", 4: "Proportionnalité", 5: "Statistique", 6: "Droites et points",
      7: "Segments", 8: "Cercles et disques", 9: "Angles", 10: "Triangles", 11: "Parallélogramme", 12: "Pavés droits et cylindres droits",
      13: "Figures symétriques par rapport à un point"}
DEB6 = {1: 5, 2: 12, 3: 20, 4: 27, 5: 34, 6: 40, 7: 49, 8: 55, 9: 61, 10: 68, 11: 75, 12: 83, 13: 90}  # demi-page de départ (planche, côté R)
T4 = {1: "Nombres décimaux relatifs", 2: "Angles", 3: "Nombres rationnels", 4: "Distances", 5: "Calcul littéral", 6: "Cercles et triangles",
      7: "Équations et inéquations", 8: "Vecteurs", 9: "Symétries et translations", 10: "Statistique", 11: "Perspective cavalière"}
def net(t):
    L = [re.sub(r"[ \t]+", " ", l).strip() for l in t.splitlines()]
    return "\n".join(l for l in L if len(l) > 2 or l.isdigit())
def morceaux(pages, lim=3200):
    cur, deb, out = "", None, []
    for p, t in pages:
        if not t: continue
        if cur and len(cur) + len(t) > lim: out.append((deb, pprec, cur)); cur, deb = "", None
        if deb is None: deb = p
        cur += ("\n" if cur else "") + t; pprec = p
    if cur: out.append((deb, pprec, cur))
    return out
res = []
# 6e : chaque planche p a une page gauche (2p-2) et une page droite (2p-1)
pl = []
for p in range(1, 100):
    for h in "LR":
        f = OCR / "6e" / ("%03d%s.txt" % (p, h))
        if f.exists(): pl.append((p, h, net(f.read_text(encoding="utf8", errors="ignore"))))
def lecon6(p, h):
    k = 0
    for n, d in DEB6.items():
        if p > d or (p == d and h == "R"): k = n
    return k
grp = {}
for p, h, t in pl:
    n = lecon6(p, h)
    grp.setdefault(n, []).append((2 * p - 2 if h == "L" else 2 * p - 1, t))
for n, pages in grp.items():
    titre = ("Leçon %d : %s" % (n, T6[n])) if n else "Présentation du manuel Sésamath 6e"
    for a, b, txt in morceaux(pages):
        res.append({"niveau": "6e", "lecon": titre.upper() if n else titre,
                    "texte": "[Manuel Sésamath 6e, pages %d à %d – texte lu automatiquement : certains chiffres ou tableaux peuvent être mal lus]\n%s" % (a, b, txt),
                    "source": "Manuels/Mathématiques/6e/Manuel Sésamath 6e"})
# 4e
pg, cur = [], 0
for p in range(1, 195):
    f = OCR / "4e" / ("%03d.txt" % p)
    if not f.exists(): continue
    t = net(f.read_text(encoding="utf8", errors="ignore"))
    m = re.search(r"Le[cç]on\s*(\d+)", "\n".join(t.splitlines()[:8]))
    if m and cur <= int(m.group(1)) <= min(cur + 1, 11): cur = int(m.group(1))
    pg.append((cur, p, t))
g4 = {}
for n, p, t in pg: g4.setdefault(n, []).append((p, t))
for n, pages in g4.items():
    titre = ("Leçon %d : %s" % (n, T4[n])) if n else "Présentation du manuel Pyramide 4e"
    for a, b, txt in morceaux(pages):
        res.append({"niveau": "4e", "lecon": titre.upper() if n else titre,
                    "texte": "[Manuel Pyramide 4e, pages %d à %d du fichier – texte lu automatiquement : certains chiffres ou tableaux peuvent être mal lus]\n%s" % (a, b, txt),
                    "source": "Manuels/Mathématiques/4e/Manuel Pyramide 4e"})
docs = [json.loads(l) for l in open(ICI / "corpus.jsonl", encoding="utf8")]
docs = [d for d in docs if not d["source"].startswith("Manuels/Mathématiques/")]
for r in res:
    docs.append({"id": 0, "matiere": "Mathématiques", "discipline": "Mathématiques", "niveau": r["niveau"], "lecon": r["lecon"], "type": "cours", "source": r["source"], "texte": r["texte"]})
for i, d in enumerate(docs): d["id"] = i
with open(ICI / "corpus.jsonl", "w", encoding="utf8") as f:
    for d in docs: f.write(json.dumps(d, ensure_ascii=False) + "\n")
print(len(res), "extraits de manuels ajoutés ;", len(docs), "au total")
