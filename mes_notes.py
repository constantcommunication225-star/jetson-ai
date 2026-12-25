# -*- coding: utf-8 -*-
"""Jetson AI – ajout A11 : mes notes et ma moyenne. Aucun appel à l'IA, aucun crédit.
Règles de calcul :
- moyenne d'une matière = total des points obtenus / total des barèmes x 20 (une note sur 10 compte donc moitié moins qu'une note sur 20) ;
  une composition peut compter double ou triple, selon l'école (réglage de l'élève) ;
- moyenne du trimestre = somme (moyenne x coefficient) / somme des coefficients, avec seulement les matières qui ont une note ;
- moyenne de l'année = (1er trimestre + 2 x 2e trimestre + 2 x 3e trimestre) / 5 ; s'il manque un trimestre, on divise par les coefficients présents.
Les coefficients proposés sont modifiables par l'élève : c'est son bulletin qui a raison."""
import datetime, json, math
E = MC = None            # modules emploi_du_temps et mode_composition (posés au branchement)
TYPES = {"interro": "Interrogation", "devoir": "Devoir", "compo": "Composition"}
POIDS_TRI = {1: 1, 2: 2, 3: 2}
# dates officielles : dernier jour du 1er et du 2e trimestre. Pour une nouvelle année scolaire : ajouter une ligne (sinon, dates habituelles).
TRIMESTRES = {2026: ("2026-12-06", "2027-03-14")}
COLLEGE = {"Français": 3, "Mathématiques": 3, "Anglais": 2, "Physique-Chimie": 2, "SVT": 2, "Histoire-Géographie": 2, "Espagnol": 1, "Allemand": 1, "EDHC": 1, "EPS": 1, "Musique": 1, "Arts plastiques": 1, "Conduite": 1}
HORS_ETUDE = ("Conduite", "EPS", "Musique", "Arts plastiques")
MAX_NOTES = 400
TABLES = """create table if not exists edt_notes(id integer primary key autoincrement, uid integer, annee integer, tri integer, matiere text, type text, note real, sur real, date text, cree real);
create index if not exists idx_edt_n on edt_notes(uid, annee, tri);
create table if not exists edt_notes_reg(uid integer primary key, data text);"""

def arrondi(x): return math.floor(x * 100 + 0.5 + 1e-9) / 100
def annee_de(d): return d.year if d.month >= 9 else d.year - 1
def trimestre_de(d):
    a = annee_de(d); f1, f2 = TRIMESTRES.get(a, ("%d-12-06" % a, "%d-03-14" % (a + 1))); s = d.isoformat()
    return 1 if s <= f1 else 2 if s <= f2 else 3
def nombre(x):
    """12,5 ou 12.5 ; None si ce n'est pas un nombre."""
    try: v = float(str(x).strip().replace(",", "."))
    except Exception: return None
    return v if math.isfinite(v) else None
def reglages(uid):
    r = E.sql("select data from edt_notes_reg where uid=?", (uid,)).fetchone()
    try: d = json.loads(r[0]) if r else {}
    except Exception: d = {}
    return {"coefs": d.get("coefs") or {}, "objectif": d.get("objectif") or 0, "compo": d.get("compo") or 1, "bulletins": d.get("bulletins") or {}}
def garder(uid, R): E.sql("insert or replace into edt_notes_reg(uid,data) values(?,?)", (uid, json.dumps(R, ensure_ascii=False)))
def matieres(u): return E.matieres_de(u) + ["Conduite"]
def coefs(u, R=None):
    """Coefficients proposés pour la classe et la série, corrigés par l'élève."""
    n = E.niveau_de(u); K = {m: 1 for m in matieres(u)}
    if n in ("6e", "5e", "4e", "3e"): K.update({m: k for m, k in COLLEGE.items() if m in K})
    else: K.update({m: k for m, k in E.COEFS.get(E.serie_bac(u), {}).items() if m in K})
    K.update({m: k for m, k in (R or reglages(u[0]))["coefs"].items() if m in K}); return K

def calcul(u, annee, tri, R=None):
    """Matières du trimestre (S = points ramenés sur 20 et pondérés, W = poids) et moyenne générale."""
    R = R or reglages(u[0]); K = coefs(u, R); L = {}
    for i, m, t, n, s, d, e in E.sql("select id,matiere,type,note,sur,date,eid from edt_notes where uid=? and annee=? and tri=? order by date,id", (u[0], annee, tri)).fetchall():
        w = s / 20 * (R["compo"] if t == "compo" else 1); x = L.setdefault(m, {"matiere": m, "k": K.get(m, 1), "S": 0, "W": 0, "notes": []})
        x["S"] += n / s * 20 * w; x["W"] += w; x["notes"].append({"id": i, "type": t, "note": n, "sur": s, "date": d, **({"prof": 1} if e else {})})
    for x in L.values(): x["moy"] = arrondi(x["S"] / x["W"])
    T = sorted(L.values(), key=lambda x: (-x["k"], x["matiere"])); k = sum(x["k"] for x in T); p = sum(x["k"] * x["moy"] for x in T)
    return {"matieres": T, "coefs": k, "points": arrondi(p), "moyenne": arrondi(p / k) if k else None}
def moyenne_annee(V):
    """V = {trimestre: moyenne ou None}."""
    V = {t: v for t, v in V.items() if v is not None}; k = sum(POIDS_TRI[t] for t in V)
    return arrondi(sum(POIDS_TRI[t] * v for t, v in V.items()) / k) if k else None

def plan(C, G, compo):
    """Notes à viser à la prochaine composition (sur 20) pour atteindre l'objectif G : chaque matière avance de la même part e du chemin qui la sépare de 20.
    On demande donc plus de progrès là où l'élève est bas (c'est là qu'il est le plus facile de gagner des points), et moins là où il est déjà fort.
    Si même 20 partout ne suffit pas, renvoie la meilleure moyenne possible."""
    T = [x for x in C["matieres"] if x["matiere"] != "Conduite"]; fixe = [x for x in C["matieres"] if x["matiere"] == "Conduite"]; k = C["coefs"]
    if not T or not G: return None
    note = lambda x, e: x["moy"] + e * (20 - x["moy"]) if e >= 0 else x["moy"] * (1 + e)
    gen = lambda f: (sum(x["k"] * (x["S"] + f(x) * compo) / (x["W"] + compo) for x in T) + sum(x["k"] * x["moy"] for x in fixe)) / k
    maxi = gen(lambda x: 20); P = {"objectif": G, "maxi": arrondi(maxi), "atteint": C["moyenne"] >= G}
    # gain de moyenne générale si la prochaine composition est 3 points au-dessus de la moyenne actuelle de la matière
    P["gains"] = sorted(({"matiere": x["matiere"], "gain": arrondi(x["k"] * (min(20, x["moy"] + 3) - x["moy"]) * compo / (x["W"] + compo) / k)} for x in T if x["matiere"] not in HORS_ETUDE), key=lambda g: -g["gain"])[:3]
    if arrondi(maxi) < G: P["possible"] = 0; return P
    a, b = -1.0, 1.0
    for _ in range(60):
        e = (a + b) / 2
        if gen(lambda x: note(x, e)) < G: a = e
        else: b = e
    demi = lambda v: min(20, math.ceil(v * 2 - 1e-6) / 2); P["possible"] = 1; P["effort"] = arrondi(b)
    P["viser"] = [{"matiere": x["matiere"], "moy": x["moy"], "note": demi(note(x, b))} for x in T]
    # une seule matière : la note qu'il faudrait si tout le reste ne bouge pas
    P["seule"] = []
    for x in T:
        autres = sum(y["k"] * y["moy"] for y in C["matieres"] if y is not x); v = ((G * k - autres) / x["k"] * (x["W"] + compo) - x["S"]) / compo
        if x["moy"] < v <= 20: P["seule"].append({"matiere": x["matiere"], "note": demi(v)})
    P["seule"].sort(key=lambda s: s["note"]); return P

def dernier(u):
    """Dernier trimestre de cette année où l'élève a des notes."""
    a = annee_de(E.maintenant().date()); r = E.sql("select max(tri) from edt_notes where uid=? and annee=?", (u[0], a)).fetchone(); return a, r[0]
def faibles(u):
    """Matières à travailler davantage d'après les notes : moins de 10, ou 2 points sous la moyenne générale. 3 au plus, les plus importantes d'abord."""
    a, t = dernier(u)
    if not t: return []
    C = calcul(u, a, t); L = [x for x in C["matieres"] if x["matiere"] not in HORS_ETUDE and (x["moy"] < 10 or x["moy"] <= C["moyenne"] - 2)]
    return [x["matiere"] for x in sorted(L, key=lambda x: (-(max(10, C["moyenne"]) - x["moy"]) * x["k"], x["matiere"]))[:3]]
def notees(u):
    a, t = dernier(u); return {r[0] for r in E.sql("select distinct matiere from edt_notes where uid=? and annee=? and tri=?", (u[0], a, t)).fetchall()} if t else set()
def difficiles(u):
    """Quand une matière a des notes, ce sont les notes qui décident ; sinon, c'est ce que l'élève a dit."""
    N = notees(u); return faibles(u) + [m for m in MC.choix(u[0]).get("difficiles", []) if m not in N]

def ecran(u, tri=0):
    auj = E.maintenant().date(); a, cours = annee_de(auj), trimestre_de(auj); t = tri if tri in (1, 2, 3) else cours; R = reglages(u[0])
    CC = {x: calcul(u, a, x, R) for x in (1, 2, 3)}; B = R["bulletins"].get(str(a), {}); V = {x: B.get(str(x), CC[x]["moyenne"]) for x in (1, 2, 3)}
    C = CC[t]; av = {x["matiere"]: x["moy"] for x in CC[t - 1]["matieres"]} if t > 1 else {}
    for x in C["matieres"]: x["avant"] = av.get(x["matiere"])
    an = moyenne_annee(V); G = R["objectif"]; reste = [x for x in (1, 2, 3) if V[x] is None and x >= cours]; faut = None
    if G and reste and len(reste) < 3:       # moyenne à avoir aux trimestres qui restent pour l'objectif de l'année
        fait = {x: V[x] for x in V if V[x] is not None}; kr = sum(POIDS_TRI[x] for x in reste)
        faut = arrondi((G * (sum(POIDS_TRI[x] for x in fait) + kr) - sum(POIDS_TRI[x] * v for x, v in fait.items())) / kr)
    ch = MC.choix(u[0]); f = faibles(u); rep = ch.get("rep") or {}
    return {"annee": a, "tri": t, "cours": cours, "calcul": C, "tris": V, "saisis": [int(x) for x in B], "annuelle": an, "reste": reste, "faut": faut, "objectif": G, "compo": R["compo"], "plan": plan(C, G, R["compo"]),
            "matieres": matieres(u), "coefs": coefs(u, R), "changes": list(R["coefs"]), "faibles": f, "serie": E.serie_bac(u),
            "adapter": 1 if f and rep and set(difficiles(u)) & set(rep.get("matieres", []) + f) != set(ch.get("applique", ch.get("difficiles", []))) else 0, "programme": 1 if rep else 0}

def noter(u, c):
    i, m, t, n, s, d = E.ent(c.get("id")), E.txt(c.get("matiere"), 40), E.txt(c.get("type"), 10), nombre(c.get("note")), nombre(c.get("sur")), E.txt(c.get("date"), 10); auj = E.maintenant().date()
    if m not in matieres(u): return 400, {"error": "Choisis une matière."}
    if t not in TYPES: t = "devoir"
    if s is None or not 5 <= s <= 100: return 400, {"error": "La note est sur combien ? Par exemple 10 ou 20."}
    if n is None: return 400, {"error": "Écris ta note avec des chiffres, par exemple 12,5."}
    if not 0 <= n <= s: return 400, {"error": "Ta note doit être entre 0 et %g." % s}
    d = d or auj.isoformat()
    if not E.date_ok(d) or d > auj.isoformat(): return 400, {"error": "Choisis une date qui n’est pas dans le futur."}
    dd = datetime.date.fromisoformat(d); a = annee_de(dd)
    if a != annee_de(auj): return 400, {"error": "Cette date n’est pas dans l’année scolaire en cours."}
    tri = E.ent(c.get("tri")); tri = tri if tri in (1, 2, 3) else trimestre_de(dd); v = (a, tri, m, t, round(n, 2), round(s, 2), d)
    if i:
        x = E.sql("select eid from edt_notes where id=? and uid=?", (i, u[0])).fetchone()
        if not x: return 404, {"error": "Note introuvable."}
        if x[0]: return 403, {"error": "Cette note vient de ton professeur. S’il y a une erreur, parle-lui."}
        E.sql("update edt_notes set annee=?,tri=?,matiere=?,type=?,note=?,sur=?,date=? where id=? and uid=?", v + (i, u[0]))
    else:
        if E.sql("select count(*) from edt_notes where uid=? and annee=?", (u[0], a)).fetchone()[0] >= MAX_NOTES: return 400, {"error": "Tu as déjà noté beaucoup de notes cette année."}
        E.sql("insert into edt_notes(annee,tri,matiere,type,note,sur,date,uid,cree) values(?,?,?,?,?,?,?,?,?)", v + (u[0], E.time.time()))
    return 200, {"ok": True, "tri": tri}
def regler(u, c):
    R = reglages(u[0]); K0 = coefs(u, dict(R, coefs={}))
    if "objectif" in c:
        g = nombre(c["objectif"])
        if g is None or not 5 <= g <= 20: return 400, {"error": "Choisis un objectif entre 5 et 20."}
        R["objectif"] = round(g, 2)
    if "compo" in c: R["compo"] = E.ent(c["compo"]) if E.ent(c["compo"]) in (1, 2, 3) else 1
    if E.txt(c.get("serie"), 2) in E.COEFS: MC.garder_choix(u[0], serie=E.txt(c["serie"], 2)); K0 = coefs(u, dict(R, coefs={}))
    if isinstance(c.get("coefs"), dict):
        N = {}
        for m, k in c["coefs"].items():
            k = nombre(k)
            if m not in K0: continue
            if k is None or not 0.5 <= k <= 10: return 400, {"error": "Le coefficient de %s doit être entre 1 et 10." % m}
            if k != K0[m]: N[m] = int(k) if k == int(k) else k
        R["coefs"] = N
    if "bulletin" in c:       # moyenne lue sur le bulletin : elle passe avant le calcul ; vide = on l'enlève
        t = E.ent(c.get("tri")); a = str(annee_de(E.maintenant().date())); B = R["bulletins"].setdefault(a, {})
        if t not in (1, 2, 3): return 400, {"error": "Choisis un trimestre."}
        if not str(c["bulletin"]).strip(): B.pop(str(t), None)
        else:
            g = nombre(c["bulletin"])
            if g is None or not 0 <= g <= 20: return 400, {"error": "La moyenne doit être entre 0 et 20."}
            B[str(t)] = round(g, 2)
    garder(u[0], R); return 200, {"ok": True}
def adapter(u):
    """Refait le programme avec les mêmes réponses, en donnant plus de temps aux matières où les notes sont basses. L'élève voit le résultat avant de le garder."""
    rep = MC.choix(u[0]).get("rep")
    if not rep: return 400, {"error": "Crée d’abord ton programme."}
    D = difficiles(u); c = dict(rep, difficiles=D, matieres=rep["matieres"] + [m for m in D if m not in rep["matieres"] and m not in ("Espagnol", "Allemand")])
    cl = E.classe_de(u[0]); return E.proposer(u, dict(c, classe=cl) if cl else c)
def parent(u):
    """Ce que voit le parent lié : les moyennes, pas chaque note."""
    a, t = dernier(u); R = reglages(u[0]); B = R["bulletins"].get(str(a), {})
    if not t and not B: return None
    V = {x: B.get(str(x), calcul(u, a, x, R)["moyenne"]) for x in (1, 2, 3)}; C = calcul(u, a, t, R) if t else {"matieres": []}
    return {"tri": t, "tris": V, "annuelle": moyenne_annee(V), "objectif": R["objectif"], "matieres": [{"matiere": x["matiere"], "moy": x["moy"], "k": x["k"]} for x in C["matieres"]]}
def relances(n, une_fois, notifier):
    """Une semaine après une composition, à 18 h : « as-tu reçu tes notes ? », seulement si l'élève n'en a pas ajouté depuis."""
    d = (n.date() - datetime.timedelta(days=7)).isoformat()
    for i, uid, ti in E.sql("select min(a.id),a.uid,a.titre from edt_agenda a left join edt_reglages g on g.uid=a.uid where a.date=? and a.type in ('composition','examen') and coalesce(g.pause,0)=0 and not exists(select 1 from edt_notes x where x.uid=a.uid and x.type='compo' and x.date>=a.date) group by a.uid", (d,)).fetchall():
        if une_fois("n|%s" % i): notifier([uid], "📊 As-tu reçu tes notes ?", "%s : ajoute tes notes dans Jetson AI pour voir ta moyenne." % ti, genre="notes")
