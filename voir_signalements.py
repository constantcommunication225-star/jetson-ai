# Affiche les erreurs signalées par les élèves (pour qu'un enseignant les relise). Lance :  python voir_signalements.py
import sqlite3, os
from pathlib import Path
ici = Path(__file__).resolve().parent
db = Path(os.environ.get("DATA_DIR", str(ici / "data"))) / "jetson.db"
if not db.exists(): raise SystemExit("Aucune base trouvée : lance d'abord Jetson AI une fois.")
lignes = sqlite3.connect(str(db)).execute("select id, cree, niveau, matiere, mode, question, reponse from signalements order by id desc").fetchall()
print("%d signalement(s)\n" % len(lignes))
for i, cree, niv, mat, mode, q, r in lignes:
    print("#%d  %s  %s  %s  (mode %s)\nQuestion : %s\nRéponse de l'IA :\n%s\n%s" % (i, cree, niv, mat, mode, q.strip()[:300], r.strip()[:1200], "-" * 60))
