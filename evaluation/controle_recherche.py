# Banque de questions centrées sur le cours + contrôle gratuit de la recherche (sans IA, sans clé, sans coût).
#   python evaluation/controle_recherche.py
# Les questions sont fabriquées à partir des cours eux-mêmes :
#   - « Explique-moi la leçon : TITRE »                      (une par leçon)
#   - « Quels sont les points essentiels de la leçon : TITRE ? »   (une par leçon)
#   - « Qu'est-ce que X ? » / « Que sont X ? »             (définitions trouvées dans le cours ; la suite de la phrase = point attendu)
# Les questions inutiles (mots-clés, phrases coupées, consignes d'exercices) sont écartées.
# Résultats : evaluation/questions_cours.json (50 questions de départ + nouvelles, sans doublon) et evaluation/rapport_recherche.md
import json, random, re, sys, collections
from pathlib import Path
ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent))
import jetson_server as J
random.seed(7)
BAD = re.compile(r"situation|consigne|ta classe|votre classe|exercice|activit|tableau|document|figure|source|http|www|\d{3,}|ÉCOLE NUMÉRIQUE|ECOLE NUMERIQUE|leçon\s*\d|th[eè]me\s*\d|\bpage\b|lis le|observe|compl[eè]te|reproduis|recopie|\bcite\b|donne|relie|coche|[?!]|\bnous\b|\bvous\b|\btu\b|\bton\b|\bta\b|camarade", re.I)
DEF = re.compile(r"^(Le|La|Les|L[’'])\s*([A-Za-zÀ-ÿ’' -]{3,55}?)\s+(est|sont|désigne|désignent|consiste|correspond|représente)\s+(.{25,200})$")
def phrases(t):
    t = re.sub(r"(?<![.:!?])\n(?!\n)", " ", t)          # recolle les lignes coupées
    t = re.sub(r"\s+", " ", t)
    return [s.strip(" -•✓") for s in re.split(r"(?<=[.])\s+", t)]
def definition(s):
    if BAD.search(s) or not (45 <= len(s) <= 230) or s[0] != s[0].upper(): return None
    m = DEF.match(s.rstrip("."))
    if not m: return None
    art, suj, verbe, reste = m.groups()
    suj = suj.strip()
    if len(suj.split()) > 6 or re.search(r"\b(qui|que|dont|où)\b", suj): return None
    if any(len(w) == 1 and w.lower() not in ("a", "à", "y") for w in re.split(r"[ ’']", suj) if w) or suj[:2].lower() == "s " or suj[0].isupper(): return None
    if not re.match(r"(un|une|le|la|les|l[’']|des|du|ce|cette|celui|celle)\b|l[’']", reste.strip(), re.I): return None
    pluriel = verbe in ("sont", "désignent")
    nom = (art if art.endswith(("’", "'")) else art.lower() + " ") + suj
    nom = nom.replace("L’", "l’").replace("L'", "l'")
    q = ("Que sont %s ?" % nom) if pluriel else ("Qu'est-ce que %s ?" % nom)
    reste = re.sub(r"[….\s\d\-]+$", "", reste.strip())
    return q, [reste[:160]]
par = collections.defaultdict(list)
for d in J.DOCS: par[(d["niveau"], d["matiere"])].append(d)
existantes = json.loads((ICI / "questions.json").read_text(encoding="utf8"))
vu = {re.sub(r"\W+", " ", q["question"].lower()).strip() for q in existantes}
bank, rapport = [], []
for (niv, mat), docs in sorted(par.items()):
    Q, lecons = [], collections.OrderedDict()
    for d in docs: lecons.setdefault(d["source"], d)
    for src, d in lecons.items():
        t = (d["lecon"] or "").strip().capitalize()
        if len(t) > 8 and not re.search(r"unit[eé]|^\W*(le[cç]on|cours)\b|_|\d", t, re.I):
            Q.append(("titre", "Explique-moi la leçon : " + t, [], src, d["lecon"]))
            Q.append(("essentiel", "Quels sont les points essentiels de la leçon : " + t + " ?", [], src, d["lecon"]))
    for d in docs:
        for s in phrases(d["texte"]):
            r = definition(s)
            if r: Q.append(("definition", r[0], r[1], d["source"], d["lecon"]))
    # sans doublon, 200 au maximum par matière et niveau
    ok_q, vus = [], set()
    for x in Q:
        k = re.sub(r"\W+", " ", x[1].lower()).strip()
        if k in vus or k in vu: continue
        vus.add(k); ok_q.append(x)
    ok_q = ok_q[:200]
    ok = ok1 = 0; manquees = []
    for typ, q, pts, src, lec in ok_q:
        r = J.chercher(q, niv, mat, 6)
        h = any(x["source"] == src for x in r); ok += h; ok1 += bool(r) and r[0]["source"] == src
        if not h: manquees.append((typ, q[:90], lec))
        bank.append({"niveau": niv, "matiere": mat, "type": typ, "lecon": lec, "question": q, "points_attendus": pts, "source": src})
    rapport.append((niv, mat, len(lecons), len(ok_q), ok, ok1, manquees))
total = sum(r[3] for r in rapport); tot_ok = sum(r[4] for r in rapport); tot_1 = sum(r[5] for r in rapport)
L = ["# Contrôle de la recherche dans les cours", "", "Questions centrées sur le cours, fabriquées à partir des leçons. La bonne leçon doit revenir parmi les 6 extraits trouvés.", "",
     "| Niveau | Matière | Leçons | Questions | Bonne leçon trouvée | En 1er |", "|---|---|---|---|---|---|"]
for niv, mat, nl, nq, ok, ok1, _ in rapport: L.append("| %s | %s | %d | %d | %d %% | %d %% |" % (niv, mat, nl, nq, 100 * ok / max(nq, 1), 100 * ok1 / max(nq, 1)))
L += ["", "**Total : %d questions, bonne leçon trouvée dans %d %% des cas (%d %% en première position).**" % (total, 100 * tot_ok / max(total, 1), 100 * tot_1 / max(total, 1)), "", "## Questions manquées (extraits)"]
for niv, mat, nl, nq, ok, ok1, man in rapport:
    for typ, q, lec in man[:6]: L.append("- %s %s [%s] %s → leçon attendue : %s" % (niv, mat, typ, q, (lec or "")[:60]))
(ICI / "rapport_recherche.md").write_text("\n".join(L), encoding="utf8")
final = [dict(q, n=i + 1, origine="départ") for i, q in enumerate(existantes)]
for q in bank:
    q.pop("source", None); final.append(dict(q, n=len(final) + 1, origine="auto"))
(ICI / "questions_cours.json").write_text(json.dumps(final, ensure_ascii=False, indent=1), encoding="utf8")
print("\n".join(L[:6 + len(rapport) + 3])); print("Fichier questions_cours.json :", len(final), "questions (dont", len(existantes), "de départ)")
