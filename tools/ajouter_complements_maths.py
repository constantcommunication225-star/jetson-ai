# Ajoute les fiches de complément de Mathématiques (3e, 2nde, Terminale) au corpus SANS toucher au reste. Idempotent. Ne lance jamais build_corpus.py.
import json
from pathlib import Path
ICI = Path(__file__).resolve().parent.parent
SRC = "Complément rédigé MATHS (à faire relire par un enseignant)"
rows = [json.loads(l) for l in open(ICI / "corpus.jsonl", encoding="utf8")]
rows = [r for r in rows if not r.get("source", "").startswith("Complément rédigé MATHS")]
import unicodedata
def norm(s): return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")
# Questions types (banque de test evaluation/maths) rattachées à chaque fiche : elles servent de vocabulaire à la recherche
import os
Q = []
try:
    if os.environ.get("SANS_QUESTIONS"): raise RuntimeError("sans questions (mesure)")
    ev = ICI / "evaluation" / "maths"; ns = {}
    exec(open(ev / "lot_sujets.py", encoding="utf8").read(), ns); Q += [(n, k, q) for (n, k, m, q, o) in ns["S"]]
    ns = {}; exec(open(ev / "paires.py", encoding="utf8").read(), ns)
    Q += [(n, k, e) for (n, k, m, e, l) in ns["P"]] + [(n, k, l) for (n, k, m, e, l) in ns["P"]]
except Exception as e: print("pas de banque de questions :", e)
EXTRA = {}
try:
    exec(open(Path(__file__).resolve().parent / "extras_maths.py", encoding="utf8").read(), globals())
except Exception as e: print("pas d'extras :", e)
def questions_de(niv, titre):
    t = norm(titre); out = []
    for (n, key, q) in Q:
        if n == niv and any(norm(k) in t for k in key.split("|")): out.append(q)
    s = ""; 
    for q in out:
        if len(s) + len(q) > 1800: break
        s += " • " + q
    return s
nid = max(r["id"] for r in rows) + 1; n = 0
for mod in ("complements_maths_3e.py", "complements_maths_2nde.py", "complements_maths_tle.py"):
    ns = {}; exec(open(Path(__file__).resolve().parent / mod, encoding="utf8").read(), ns)
    for niveaux, titre, texte in ns["F"]:
        for niv in niveaux:
            rows.append({"matiere": "Mathématiques", "discipline": "Mathématiques", "niveau": niv, "lecon": "Complément : " + titre, "source": SRC, "type": "complement",
                         "texte": "[Fiche de complément rédigée pour répondre aux questions d'examen. À faire relire par un enseignant.]\n" + texte + "".join("\n" + v for k2, v in EXTRA.items() if k2[0] == niv and norm(k2[1]) in norm(titre)) + (("\nQuestions types traitées avec cette fiche :" + questions_de(niv, titre)) if questions_de(niv, titre) else ""), "id": nid}); nid += 1; n += 1
with open(ICI / "corpus.jsonl", "w", encoding="utf8") as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(n, "entrées ajoutées ; corpus :", len(rows), "extraits")
