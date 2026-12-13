# Ajoute les fiches de complément Histoire-Géographie au corpus SANS toucher au reste. Idempotent. Ne lance jamais build_corpus.py.
import json, sys
from pathlib import Path
ICI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
ns = {}; exec(open(Path(__file__).resolve().parent / "complements_hg.py", encoding="utf8").read(), ns); F = ns["F"]
SRC = "Complément rédigé HG (à faire relire par un enseignant)"
rows = [json.loads(l) for l in open(ICI / "corpus.jsonl", encoding="utf8")]
rows = [r for r in rows if not r.get("source", "").startswith("Complément rédigé HG")]
nid = max(r["id"] for r in rows) + 1; n = 0
for niveaux, disc, titre, texte in F:
    for niv in niveaux:
        rows.append({"matiere": "Histoire-Géographie", "discipline": disc, "niveau": niv, "lecon": "Complément : " + titre, "source": SRC, "type": "complement",
                     "texte": "[Fiche de complément rédigée pour répondre aux questions d'examen. À faire relire par un enseignant.]\n" + texte, "id": nid}); nid += 1; n += 1
with open(ICI / "corpus.jsonl", "w", encoding="utf8") as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(n, "entrées de complément ajoutées ; corpus :", len(rows), "extraits")
