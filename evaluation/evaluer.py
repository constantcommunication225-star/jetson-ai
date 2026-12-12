# Test de qualité de Jetson AI.
#   python evaluation/evaluer.py recherche   -> gratuit : vérifie que la bonne leçon est retrouvée (sans IA)
#   python evaluation/evaluer.py complet     -> utilise ta clé OpenAI : pose les 50 questions puis note les réponses
import json, sys, time, urllib.request
from pathlib import Path
ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent))
import jetson_server as J

QS = json.loads((ICI / "questions.json").read_text(encoding="utf8"))
mode = sys.argv[1] if len(sys.argv) > 1 else "recherche"

def trouve(q):
    r = J.chercher(q["question"], q["niveau"], "Histoire-Géographie", 6)
    return any(d["lecon"] == q["lecon"] and d["niveau"] == q["niveau"] for d in r)

if mode == "recherche":
    ok = [trouve(q) for q in QS]
    print("Recherche : la bonne leçon est retrouvée pour %d questions sur %d (%.0f %%)." % (sum(ok), len(QS), 100 * sum(ok) / len(QS)))
    for q, o in zip(QS, ok):
        if not o: print("  Manquée :", q["n"], q["niveau"], q["question"][:70])
    sys.exit()

if not J.CLE: sys.exit("Aucune clé API (cle-openai.txt ou variable OPENAI_API_KEY).")
rapport, total = [], 0.0
for q in QS:
    code, rep = J.repondre({"messages": [{"role": "user", "content": q["question"]}], "matiere": "Histoire-Géographie", "mode": "comprendre"}, None, q["niveau"])
    texte = rep.get("reply", "")
    if code != 200:
        print("Erreur à la question", q["n"], rep.get("error")); sys.exit()
    juge = [{"role": "system", "content": "Tu es un correcteur strict. Réponds uniquement par un JSON : {\"presents\": [true/false pour chaque point attendu, dans l'ordre]}."},
            {"role": "user", "content": "Question : %s\nPoints attendus (issus du cours) : %s\nRéponse à évaluer :\n%s\nPour chaque point attendu, dis s'il est présent (même reformulé) dans la réponse." % (q["question"], json.dumps(q["points_attendus"], ensure_ascii=False), texte)}]
    try:
        v = json.loads(J.appeler_ia(juge).strip().strip("`").replace("json", "", 1))["presents"]
    except Exception:
        v = [False] * len(q["points_attendus"])
    score = sum(1 for x in v if x) / len(q["points_attendus"]); total += score
    rapport.append({"n": q["n"], "niveau": q["niveau"], "question": q["question"], "score": round(score, 2), "reponse": texte})
    print("%2d/%d  %.0f %%  %s" % (q["n"], len(QS), 100 * score, q["question"][:60]))
moyenne = 100 * total / len(QS)
(ICI / "rapport.json").write_text(json.dumps({"score_moyen": round(moyenne, 1), "details": rapport}, ensure_ascii=False, indent=1), encoding="utf8")
print("\nSCORE MOYEN : %.0f %%   (détails dans evaluation/rapport.json)" % moyenne)
