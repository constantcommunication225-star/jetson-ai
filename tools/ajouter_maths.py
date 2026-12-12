# Ajoute au corpus : les fiches de Mathématiques 6e et 4e (JSON produits par build_fiches.py) et les progressions annuelles.
# Usage : python tools/ajouter_maths.py fiches6e.json fiches4e.json progressions.json
import json, sys
from pathlib import Path
ICI = Path(__file__).resolve().parent.parent
f6, f4, pg = (json.load(open(a, encoding="utf8")) for a in sys.argv[1:4])
docs = [json.loads(l) for l in open(ICI / "corpus.jsonl", encoding="utf8")]
garde = [d for d in docs if not (d["matiere"] == "Mathématiques" and d["type"] == "fiche_lecon" and d["niveau"] in ("6e", "4e"))
         and not d["source"].startswith("Progressions/")]
print("anciennes fiches 6e/4e retirées :", len(docs) - len(garde))
def ajoute(rows, niv, src):
    for r in rows:
        base = {"matiere": "Mathématiques", "discipline": "Mathématiques", "niveau": niv, "lecon": r["lecon"], "source": src}
        garde.append(dict(base, type="fiche_lecon", texte=r["texte"]))
        if "Informations générales" in r["lecon"]: continue
        # copie « cours » : l'élève y trouve le résumé, les exercices et leurs corrigés
        t = r["texte"]
        for i in range(0, len(t), 3500):
            garde.append(dict(base, type="cours", lecon=r["lecon"].split(" – ")[0], texte=t[i:i + 3500]))
ajoute(f6, "6e", "Fiches de leçon/Mathématiques/6e/Fiches 6e Maths (version complète)")
ajoute(f4, "4e", "Fiches de leçon/Mathématiques/4e/Fiches 4e Maths (version complète)")
for r in pg:
    garde.append({"matiere": "Mathématiques", "discipline": "Mathématiques", "niveau": r["niveau"], "lecon": r["lecon"], "type": "cours",
                  "source": "Progressions/Mathématiques/Progressions annuelles 2026-2027", "texte": r["texte"]})
for i, d in enumerate(garde): d["id"] = i
with open(ICI / "corpus.jsonl", "w", encoding="utf8") as f:
    for d in garde: f.write(json.dumps(d, ensure_ascii=False) + "\n")
print(len(garde), "extraits au total")
