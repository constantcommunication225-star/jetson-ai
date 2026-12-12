# Contrôle gratuit (sans IA) : les questions de Mathématiques 6e et 4e retrouvent-elles la bonne leçon ?   python evaluation/controle_maths.py
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import jetson_server as J
QS = [("6e", "Comment construire un parallélogramme avec les diagonales ?", "PARALLÉLOGRAMME"),
      ("6e", "Quelle est la formule de l'aire d'un parallélogramme ?", "PARALLÉLOGRAMME"),
      ("6e", "Comment construire le symétrique d'un point par rapport à un point ?", "SYMÉTRIQUES"),
      ("6e", "Comment calculer une fréquence en statistique ?", "STATISTIQUE"),
      ("6e", "Comment reconnaître un tableau de proportionnalité ?", "PROPORTIONNALITÉ"),
      ("6e", "Comment tracer la bissectrice d'un angle ?", "ANGLES"),
      ("6e", "Quelle est la somme des angles d'un triangle ?", "TRIANGLES"),
      ("6e", "Comment additionner deux fractions de même dénominateur ?", "FRACTIONS"),
      ("6e", "Quel est le volume d'un pavé droit ?", "PAVÉS"),
      ("4e", "Comment calculer la somme de deux vecteurs ?", "VECTEURS"),
      ("4e", "Comment résoudre une équation du premier degré ?", "ÉQUATIONS"),
      ("4e", "Comment développer et réduire une expression littérale ?", "CALCUL LITTÉRAL"),
      ("4e", "Comment construire une perspective cavalière ?", "PERSPECTIVE"),
      ("4e", "Comment calculer la moyenne d'une série statistique ?", "STATISTIQUE"),
      ("4e", "Comment construire l'image d'un point par une translation ?", "TRANSLATIONS"),
      ("4e", "Comment comparer deux nombres rationnels ?", "RATIONNELS")]
ok = 0
for niv, q, mot in QS:
    r = J.chercher(q, niv, "Mathématiques", 6)
    bon = any(mot in d["lecon"].upper() and d["niveau"] == niv for d in r)
    ok += bon
    if not bon: print("  Manquée :", niv, q, "->", [d["lecon"][:40] for d in r[:3]])
print("Mathématiques : bonne leçon retrouvée pour %d questions sur %d." % (ok, len(QS)))
