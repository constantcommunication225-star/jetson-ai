# -*- coding: utf-8 -*-
"""Jetson AI – ajouts A1 et A2 : emploi du temps de l'élève, agenda, rappels d'étude, exercices de maison (A1) et marque-page des leçons (A2).

Ce module n'écrit dans AUCUN fichier existant. Il se branche sur jetson_server.py par une seule ligne (voir BRANCHEMENT.txt).
Il crée ses propres tables (toutes commencent par « edt_ ») dans la même base, donc elles sont sauvegardées avec le reste.
Il n'appelle jamais l'IA : les exercices viennent de exercices_maison.json et de exercices_calcul.py. Aucun crédit n'est utilisé."""
import datetime, functools, itertools, json, re, sys, threading, time, urllib.parse
from pathlib import Path
import exercices_calcul, marque_page as MP, mode_composition as MC, mes_notes as MN, hors_connexion as HC, bilan as BI, objectif as OB, suivi_parent as SU, cahier_classe as CC, candidat_libre as CA, recharge_enfant as RE, protection_donnees as PD, agent_acces as AA, invite_ami as IA, pack_ecole as EC, annuaire_ecoles as AN, packs_regroupes as PK, relance_eleves as RL, credits_plus as CP

ICI = Path(__file__).resolve().parent
G = {}                      # les fonctions de jetson_server.py (sql, notifier, H…)
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
RE_H = re.compile(r"([01][0-9]|2[0-3]):[0-5][0-9]")
RE_D = re.compile(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}")
TYPES = {"devoir": "Devoir", "composition": "Composition", "examen": "Examen", "autre": "À faire"}
MATIERES = ["Mathématiques", "Français", "Physique-Chimie", "SVT", "Histoire-Géographie", "Anglais", "Espagnol", "Allemand", "Philosophie", "EDHC", "Informatique-TIC", "Arts plastiques", "Musique", "EPS"]
# matières les plus importantes selon la série (elles ont plus de temps et reviennent plus souvent)
IMPORTANTES = {"A": ["Philosophie", "Français", "Anglais"],
               "C": ["Mathématiques", "Physique-Chimie"], "D": ["SVT", "Mathématiques", "Physique-Chimie"]}
IMPORTANTES["A1"] = IMPORTANTES["A2"] = IMPORTANTES["A"]
DUREES = (30, 45, 60, 80, 90)
# coefficients par série : le temps d'étude de la semaine les suit. Pour ajouter une série ou une matière : compléter ici, rien d'autre à changer.
COEFS = {"A": {"Philosophie": 5, "Français": 4, "Anglais": 4, "Histoire-Géographie": 3, "Espagnol": 3, "Allemand": 3, "Mathématiques": 2},   # espagnol OU allemand
         "C": {"Mathématiques": 5, "Physique-Chimie": 5, "Français": 3, "SVT": 2, "Histoire-Géographie": 2, "Philosophie": 2, "Anglais": 1},
         "D": {"SVT": 4, "Mathématiques": 4, "Physique-Chimie": 4, "Français": 3, "Histoire-Géographie": 2, "Philosophie": 2, "Anglais": 1}}
COEFS["A2"] = COEFS["A"]                                   # « A » seul : élève qui n'a pas dit A1 ou A2
COEFS["A1"] = dict(COEFS["A"], **{"Mathématiques": 3})     # sujets officiels du BAC : maths coefficient 3 en A1
# A49 : coefficients de chaque classe, tableau officiel de la circulaire n° 275/MENA/CAB/DPFC du 14 août 2024 (lu sur dpfc-ci.net, totaux de chaque colonne vérifiés).
# LV2 facultative en 1ère et Terminale C / D : pas cochée d'office (coefficient 1 si l'élève l'ajoute). Pour changer un coefficient plus tard : corriger ici seulement.
_LV2 = lambda k: {"Espagnol": k, "Allemand": k}
_COL = {"Mathématiques": 3, "Anglais": 2, "Histoire-Géographie": 2, "Physique-Chimie": 2, "SVT": 2, "EDHC": 1}
_1A = dict({"Français": 4, "Anglais": 4, "Philosophie": 3, "Histoire-Géographie": 3, "Mathématiques": 2, "Physique-Chimie": 1, "SVT": 1}, **_LV2(3))
_TA = dict({"Philosophie": 5, "Français": 4, "Anglais": 4, "Histoire-Géographie": 3, "Mathématiques": 2, "SVT": 2}, **_LV2(3))
GRILLES = {
    "6e": {"CO": dict({"Français": 3}, **_COL)}, "5e": {"CO": dict({"Français": 3}, **_COL)},
    "4e": {"CO": dict({"Français": 4}, **_COL, **_LV2(1))}, "3e": {"CO": dict({"Français": 4}, **_COL, **_LV2(1))},
    "2nde": {"A": dict({"Français": 4, "Anglais": 3, "Mathématiques": 3, "Histoire-Géographie": 3, "Physique-Chimie": 2, "SVT": 2}, **_LV2(3)),
             "C": dict({"Mathématiques": 5, "Physique-Chimie": 4, "Français": 3, "Anglais": 3, "Histoire-Géographie": 2, "SVT": 2}, **_LV2(1))},
    "1ère": {"A": _1A, "A2": _1A, "A1": dict(_1A, **{"Mathématiques": 3}),
             "C": {"Mathématiques": 5, "Physique-Chimie": 5, "Français": 3, "SVT": 2, "Histoire-Géographie": 2, "Philosophie": 2, "Anglais": 2},
             "D": {"SVT": 4, "Mathématiques": 4, "Physique-Chimie": 4, "Français": 3, "Histoire-Géographie": 2, "Philosophie": 2, "Anglais": 2}},
    "Terminale": {"A": _TA, "A2": _TA, "A1": dict(_TA, **{"Mathématiques": 4}),
                  "C": {"Mathématiques": 5, "Physique-Chimie": 5, "Français": 3, "SVT": 2, "Histoire-Géographie": 2, "Philosophie": 2, "Anglais": 1},
                  "D": {"SVT": 4, "Mathématiques": 4, "Physique-Chimie": 4, "Français": 3, "Histoire-Géographie": 2, "Philosophie": 2, "Anglais": 1}}}
def cle_serie(niv, serie):
    """La colonne du tableau pour cette classe et cette série ("" si on ne sait pas encore)."""
    T = GRILLES.get(niv, {}); s = "CO" if "CO" in T else "A" if niv == "2nde" and (serie or "")[:1] == "A" else serie or ""
    return s if s in T else ""
def grille(niv, serie=""): return GRILLES.get(niv, {}).get(cle_serie(niv, serie), {})
def importantes_de(niv, serie):
    return ["Français", "Mathématiques"] if serie == "CO" else ["Français", "Anglais", "Mathématiques"] if (niv, serie) == ("2nde", "A") else ["Français", "Anglais", "Philosophie"] if niv == "1ère" and serie[:1] == "A" else ["Philosophie", "Français", "Anglais", "Mathématiques"] if (niv, serie) == ("Terminale", "A1") else IMPORTANTES.get(serie, [])
RELANCE_MIN = 30            # un seul rappel si la séance n'est pas commencée
FENETRE_MIN = 10            # si le serveur dormait, le rappel part encore pendant 10 minutes
MAX_CRENEAUX, MAX_AGENDA = 60, 150
TABLES = """create table if not exists edt_creneaux(id integer primary key autoincrement, uid integer, jour integer, debut text, fin text, type text, matiere text, cree real default 0);
create index if not exists idx_edt_c on edt_creneaux(uid);
create index if not exists idx_edt_h on edt_creneaux(jour, type, debut);
create table if not exists edt_agenda(id integer primary key autoincrement, uid integer, date text, heure text, type text, titre text, matiere text, fait integer default 0);
create index if not exists idx_edt_a on edt_agenda(date, fait);
create index if not exists idx_edt_au on edt_agenda(uid);
create table if not exists edt_seances(id integer primary key autoincrement, uid integer, jour text, creneau integer, matiere text, data text, debut real, fin real default 0);
create index if not exists idx_edt_s on edt_seances(uid, jour);
create table if not exists edt_envois(cle text primary key, t real);
create table if not exists edt_reglages(uid integer primary key, pause integer default 0);
create table if not exists edt_classe(uid integer primary key, data text);"""

BANQUE = []

def sql(q, a=()): return G["sql"](q, a)
def maintenant(): return datetime.datetime.utcnow()   # heure de Côte d'Ivoire = heure UTC
def minutes(h): return int(h[:2]) * 60 + int(h[3:5])
def hhmm(m): return "%02d:%02d" % (m // 60, m % 60)
def ent(x):
    try: return int(x)
    except Exception: return 0
def txt(x, n): return re.sub(r"\s+", " ", str(x or "")).strip()[:n]
def niveau_de(u): return u[6] or ""
def serie_de(u): return ((u[17] if len(u) > 17 else "") or "").strip().upper()
def serie_bac(u):
    """A1, A2, C ou D : ce que l'élève a choisi dans son programme, sinon la série de son profil."""
    s = MC.choix(u[0]).get("serie")
    return (s if s != "CO" else "") or serie_de(u)       # A48 : « CO » (collège) n'est pas une série du BAC
def prenom(p, nom): return ((p or nom or "").strip().split(" ") or [""])[0][:30]
def date_ok(d):
    if not RE_D.fullmatch(d): return False
    try: datetime.date.fromisoformat(d); return True
    except ValueError: return False
def matieres_de(u): return matieres_niveau(niveau_de(u))
def matieres_niveau(niv):
    M = [m for m in MATIERES if (m != "Philosophie" or re.match(r"1ère|Terminale", niv)) and (m not in ("Espagnol", "Allemand") or niv not in ("6e", "5e")) and (m != "EDHC" or niv in ("6e", "5e", "4e", "3e"))]
    return M

# ---------------- Créneaux (la semaine) ----------------
def creneaux(uid):
    return [{"id": r[0], "jour": r[1], "debut": r[2], "fin": r[3], "type": r[4], "matiere": r[5]} for r in sql("select id,jour,debut,fin,type,matiere from edt_creneaux where uid=? order by jour,debut", (uid,)).fetchall()]
def verifier_creneau(u, c, existants, ignorer=0):
    j, a, b, t, m = ent(c.get("jour", -1)), txt(c.get("debut"), 5), txt(c.get("fin"), 5), txt(c.get("type"), 10), txt(c.get("matiere"), 40)
    if not 0 <= j <= 6 or c.get("jour") in (None, ""): return None, "Choisis un jour."
    if not RE_H.fullmatch(a) or not RE_H.fullmatch(b): return None, "Donne une heure de début et une heure de fin."
    if minutes(b) - minutes(a) < 15: return None, "L’heure de fin doit venir au moins 15 minutes après l’heure de début."
    if t not in ("cours", "etude"): return None, "Choisis « Cours » ou « Étude à la maison »."
    if m not in MATIERES: return None, "Choisis une matière."
    for x in existants:
        if x.get("id") != ignorer and x["jour"] == j and a < x["fin"] and x["debut"] < b:
            return None, "Ce créneau chevauche %s, %s de %s à %s." % (x["matiere"], JOURS[j], x["debut"], x["fin"])
    return {"jour": j, "debut": a, "fin": b, "type": t, "matiere": m}, ""
def enregistrer_creneau(u, c):
    ex = creneaux(u[0]); i = ent(c.get("id"))
    if i and not any(x["id"] == i for x in ex): return 404, {"error": "Créneau introuvable."}
    if not i and len(ex) >= MAX_CRENEAUX: return 400, {"error": "Ton emploi du temps est plein (%d créneaux)." % MAX_CRENEAUX}
    n, err = verifier_creneau(u, c, ex, i)
    if err: return 400, {"error": err}
    v = (n["jour"], n["debut"], n["fin"], n["type"], n["matiere"])
    if i: sql("update edt_creneaux set jour=?,debut=?,fin=?,type=?,matiere=? where id=? and uid=?", v + (i, u[0]))
    else: sql("insert into edt_creneaux(jour,debut,fin,type,matiere,uid,cree) values(?,?,?,?,?,?,?)", v + (u[0], time.time()))
    return 200, {"ok": True}

# ---------------- Quand l'élève a cours, quand il est libre ----------------
def classe_propre(c):
    """Demi-journées de cours : {"jours": 7 x [matin, après-midi], "matin": [début, fin], "soir": [début, fin], "part": cours à part (EPS…), "libre": étudier dans la journée quand il n'y a pas cours}.
    Renvoie (données vérifiées, erreur)."""
    if not isinstance(c, dict) or not isinstance(c.get("jours"), list) or len(c["jours"]) != 7: return None, "Dis-moi quand tu as cours."
    o = {"jours": [[1 if x else 0 for x in (list(d) + [0, 0])[:2]] if isinstance(d, list) else [0, 0] for d in c["jours"]], "part": [], "libre": 1 if c.get("libre") else 0}
    for k, nom, a0, b0 in (("matin", "matin", 5 * 60, 14 * 60), ("soir", "après-midi", 12 * 60, 20 * 60)):
        h = c.get(k) if isinstance(c.get(k), list) else []; h = [txt(x, 5) for x in h[:2]]
        if len(h) != 2 or not all(RE_H.fullmatch(x) for x in h) or not a0 <= minutes(h[0]) < minutes(h[1]) <= b0: return None, "Vérifie les heures de tes cours (%s)." % nom
        o[k] = h
    if o["soir"][0] < o["matin"][1]: return None, "Les cours de l’après-midi doivent commencer après ceux du matin."
    for x in (c.get("part") if isinstance(c.get("part"), list) else [])[:7]:
        if not isinstance(x, dict) or x.get("jour") in (None, ""): continue
        j, a, b, m = ent(x["jour"]), txt(x.get("debut"), 5), txt(x.get("fin"), 5), txt(x.get("matiere"), 40)
        if not 0 <= j <= 6 or m not in MATIERES or not RE_H.fullmatch(a) or not RE_H.fullmatch(b) or minutes(b) - minutes(a) < 15: return None, "Vérifie l’heure de ton cours à part (%s)." % (m or "EPS")
        o["part"].append({"jour": j, "debut": a, "fin": b, "matiere": m})
    return o, ""
def classe_de(uid):
    r = sql("select data from edt_classe where uid=?", (uid,)).fetchone()
    try: return json.loads(r[0]) if r else None
    except Exception: return None
def occupe(cl):
    """Les heures de classe, sous la même forme que les créneaux."""
    return [{"jour": j, "debut": cl[k][0], "fin": cl[k][1]} for j in range(7) for i, k in enumerate(("matin", "soir")) if cl["jours"][j][i]] + [{x: p[x] for x in ("jour", "debut", "fin")} for p in cl["part"]]
def moments_libres(cl, j, h):
    """Demi-journées sans cours : (au plus tôt, heure préférée, au plus tard). h = heure où commence l'étude du soir."""
    if h < 17 * 60: return []        # l'élève a lui-même choisi d'étudier dans la journée
    fin_matin = minutes(cl["matin"][1]) if cl["jours"][j][0] else 12 * 60; L = []
    if not cl["jours"][j][0]: L.append((7 * 60 + 30, 9 * 60, 12 * 60 + 30))
    if not cl["jours"][j][1]: L.append((max(13 * 60, fin_matin + 60), max(15 * 60, fin_matin + 60), min(18 * 60, h - 30)))
    return L
def caser(moment, d, pris):
    """Meilleure heure de début pour d minutes, avec 30 minutes de marge avant et après chaque cours ; None si rien ne convient."""
    a, pref, z = moment
    for t in sorted(range(a - a % 15, z - d + 1, 15), key=lambda t: (abs(t - pref), t)):
        if t >= a and not any(t < minutes(x["fin"]) + 30 and minutes(x["debut"]) - 30 < t + d for x in pris): return t

@functools.lru_cache(maxsize=512)
def partager(coefs, places, duree):
    """Répartit « places » séances entre des matières pour que le temps de la semaine suive exactement (ou presque) les coefficients.
    coefs = (4, 2, 1…) ; renvoie [(nombre de séances, minutes par séance)…]. Les durées restent à 15 minutes près de celle demandée."""
    n, mieux = len(coefs), None; mini, maxi = max(30, duree - 15), min(90, duree + 15)
    for b in itertools.combinations(range(1, places), n - 1):
        N = [y - x for x, y in zip((0,) + b, b + (places,))]
        for k in range(8, 61):
            D = [min(maxi, max(mini, 5 * round(k * c / x / 5))) for c, x in zip(coefs, N)]
            T = [x * d for x, d in zip(N, D)]; e = sum(abs(t - k * c) for t, c in zip(T, coefs)) + 3 * sum(abs(T[i] - T[j]) for i in range(n) for j in range(i) if coefs[i] == coefs[j])
            note = (e, abs(sum(T) - places * duree))
            if mieux is None or note < mieux[0]: mieux = (note, list(zip(N, D)))
    return mieux[1]
@functools.lru_cache(maxsize=512)
def partager_tout(cB, pB, dB, cA, pA, dA):
    """Comme partager, mais avec la même « valeur d'un coefficient » k (en minutes) pour les matières importantes (B) et les autres (A) :
    une matière de coefficient plus fort n'a jamais moins de temps qu'une matière de coefficient plus faible."""
    def options(coefs, places, mini, maxi, k):
        for b in itertools.combinations(range(1, places), len(coefs) - 1):
            N = [y - x for x, y in zip((0,) + b, b + (places,))]
            D = [min(maxi, max(mini, 5 * round(k * c / x / 5))) for c, x in zip(coefs, N)]
            T = [x * d for x, d in zip(N, D)]
            yield sum(abs(t - k * c) for t, c in zip(T, coefs)) + 3 * sum(abs(x - y) for x, a in zip(T, coefs) for y, z in zip(T, coefs) if a == z) / 2, T, list(zip(N, D))
    mieux, C, voulu = None, cB + cA, pB * dB + pA * dA
    for k in range(8, 61):
        X = sorted(options(cB, pB, 40, dB, k), key=lambda o: o[0])[:6]; Y = sorted(options(cA, pA, 30, min(90, dA + 15), k), key=lambda o: o[0])[:6]
        for x in X:
            for y in Y:
                T = x[1] + y[1]; envers = sum(max(0, T[j] - T[i]) for i in range(len(C)) for j in range(len(C)) if C[i] > C[j])
                note = (envers, (x[0] + y[0]) / k + 4 * abs(sum(T) - voulu) / voulu)
                if mieux is None or note < mieux[0]: mieux = (note, x[2] + y[2])
    return mieux[1]
def partager_classe(coefs, places, jours, moyenne):
    """A49 : toutes les classes. Chaque matière a au moins une séance ; les séances en plus vont là où il reste le plus de temps à faire. Le temps de la semaine suit les coefficients."""
    k = places * moyenne / sum(coefs); N = [1] * len(coefs)
    for _ in range(places - len(coefs)):
        i = max((i for i in range(len(coefs)) if N[i] < jours), key=lambda i: (coefs[i] / N[i], coefs[i]), default=None)
        if i is None: break
        N[i] += 1
    return [(n, min(90, max(30, 5 * round(k * c / n / 5)))) for c, n in zip(coefs, N)]
def proposer(u, c):
    """Fabrique un programme d'étude équilibré, sans IA. Chaque soir : une matière importante pour la série d'abord, puis une autre matière (ou l'inverse, au choix),
    avec une durée différente pour chacune et une pause entre les deux (courte, ou grande pause avec une heure de reprise).
    Le nombre de séances de chaque matière suit son coefficient (série de l'élève) ; les matières difficiles reviennent plus souvent, jamais deux fois le même soir. Les cours déjà notés sont respectés.
    Quand l'élève n'a pas cours (matin ou après-midi), la première séance passe dans la journée et le soir est plus léger : le temps de la semaine, donc les coefficients, ne change pas."""
    niv = str(c.get("niveau") or ""); niv = niv if niv in GRILLES and not CA.fiche(u[0]) else niveau_de(u)      # la classe choisie dans le formulaire, sinon celle du compte
    c = dict(c, serie=cle_serie(niv, txt(c.get("serie"), 2)) or ("" if niv in GRILLES else txt(c.get("serie"), 2)))
    if not c.get("importantes") and c["serie"]: c["importantes"] = importantes_de(niv, c["serie"])
    c["matieres"] = [m for m in (c.get("matieres") or [])[:20] if m in matieres_niveau(niv)]
    cl, err = classe_propre(c["classe"]) if c.get("classe") else (None, "")
    if err: return 400, {"error": err}
    jours = sorted({ent(j) for j in (c.get("jours") or [])[:7] if str(j).isdigit() and 0 <= ent(j) <= 6})
    par, h, reprise = ent(c.get("par_soir")), txt(c.get("heure"), 5), txt(c.get("reprise"), 5)
    dimp, daut = ent(c.get("duree_imp") or c.get("duree")), ent(c.get("duree_autre") or c.get("duree")); pause = ent(c.get("pause") or 10)
    M = [m for m in dict.fromkeys(str(x) for x in (c.get("matieres") or [])[:20]) if m in MATIERES]
    P = [m for m in M if m in (c.get("difficiles") or [])]
    I = [str(x) for x in (c.get("importantes") or [])[:20]]; imp = {m for m in M if m in I}; rang = lambda m: I.index(m) if m in imp else M.index(m)   # à égalité : l'ordre d'importance
    genre = lambda m: m in imp
    if not jours: return 400, {"error": "Choisis au moins un jour."}
    if not M: return 400, {"error": "Choisis au moins une matière."}
    if not RE_H.fullmatch(h): return 400, {"error": "Donne l’heure de début."}
    if dimp not in DUREES or daut not in DUREES or par not in (1, 2, 3) or pause not in (10, 15, 20, 30): return 400, {"error": "Choisis les durées, la pause et le nombre de matières."}
    if reprise and not RE_H.fullmatch(reprise): return 400, {"error": "Donne l’heure de reprise après la grande pause."}
    duree = lambda m: dimp if genre(m) else daut
    cours = [x for x in creneaux(u[0]) if x["type"] == "cours"] + (occupe(cl) if cl else []); FIN_SOIR = 23 * 60 + 30
    K = grille(niv, c["serie"]); poids = {m: (K.get(m, 1) if K else (2 if m in imp else 1)) * ((1.01 if K else 1.5) if m in P else 1) for m in M}; nb = {m: 0 for m in M}; dernier = {m: -9 for m in M}; L, conflits = [], []
    if reprise and par > 1 and minutes(reprise) < minutes(h) + max(duree(m) for m in M): return 400, {"error": "L’heure de reprise doit venir après la première matière."}
    quota = {}      # matières à petit coefficient : nombre de séances et durée calculés d'après les coefficients
    if K and imp and par > 1:
        A = [m for m in M if m not in imp]; places = len(jours) * sum((k % 2 == 0) == (c.get("dabord") == "autre") for k in range(par))
        if A and len(A) <= places <= 7 and len(A) <= 7: quota = {m: [q, d] for m, (q, d) in zip(A, partager(tuple(K.get(m, 1) for m in A), places, daut))}
    if K and imp and par > 1 and len({K.get(m, 1) for m in imp}) > 1:   # coefficients proches les uns des autres (série A) : on calcule toutes les matières ensemble
        B = [m for m in M if m in imp]; A = [m for m in M if m not in imp]; pA = len(jours) * sum((k % 2 == 0) == (c.get("dabord") == "autre") for k in range(par)); pB = len(jours) * par - pA
        if A and len(A) <= pA <= 7 and len(B) <= pB <= 7:
            R = partager_tout(tuple(K.get(m, 1) for m in B), pB, dimp, tuple(K.get(m, 1) for m in A), pA, daut)
            quota = {m: [q, d] for m, (q, d) in zip(B + A, R)}
    exact = bool(K) and len(M) <= len(jours) * par
    if exact: quota = {m: [n, d] for m, (n, d) in zip(M, partager_classe([K.get(m, 1) for m in M], len(jours) * par, len(jours), (dimp + daut) / 2 if imp else daut))}
    duree0 = duree; duree = lambda m: quota[m][1] if m in quota else duree0(m)
    if P and len(P) < len(M):      # matières difficiles : 10 à 15 minutes de plus par séance, 5 de moins pour les autres. Le total de la semaine reste presque le même.
        duree1 = duree; duree = lambda m: max(duree1(m), min(90, duree1(m) + (10 if m in imp else 15))) if m in P else max(min(30, duree1(m)), duree1(m) - 5)
    for n, j in enumerate(jours):
        t = minutes(h); soir = 0; libres = moments_libres(cl, j, t) if cl and cl["libre"] else []
        for k in range(par):
            dispo = [m for m in M if not any(x["jour"] == j and x["matiere"] == m for x in L)]
            if not dispo: break
            veut = ((k % 2 == 0) != (c.get("dabord") == "autre")) if par > 1 and imp else None      # on alterne les deux genres
            m = min(dispo, key=lambda m: (exact and nb[m] >= quota[m][0], veut is not None and genre(m) != veut, ((nb[m] + .5) / quota[m][0] if m in quota else (2 * nb[m] + 1) / poids[m]), nb[m] > 0, dernier[m] == j - 1, -poids[m], rang(m)))
            d = duree(m)
            place = None
            while libres and place is None: place = caser(libres.pop(0), d, [x for x in cours + L if x["jour"] == j])
            if place is not None:
                nb[m] += 1; dernier[m] = j
                L.append({"jour": j, "debut": hhmm(place), "fin": hhmm(place + d), "type": "etude", "matiere": m}); continue
            for _ in range(8):  # saute les cours déjà notés
                g = [x for x in cours if x["jour"] == j and hhmm(t) < x["fin"] and x["debut"] < hhmm(t + d)]
                if not g: break
                t = max(minutes(x["fin"]) for x in g) + 15
            if t + d > FIN_SOIR: conflits.append(JOURS[j]); break
            nb[m] += 1; dernier[m] = j
            L.append({"jour": j, "debut": hhmm(t), "fin": hhmm(t + d), "type": "etude", "matiere": m}); t += d + pause
            if reprise and soir == 0: t = max(t, minutes(reprise))
            soir += 1
    if not L: return 400, {"error": "Ce programme finirait trop tard. Commence plus tôt, ou choisis une durée plus courte."}
    tps = {m: sum(minutes(x["fin"]) - minutes(x["debut"]) for x in L if x["matiere"] == m) for m in M}
    inegal = [m for m in M if K and m in K and any(K[m] == K.get(o) and (m in P) == (o in P) and tps[o] > tps[m] + 15 for o in M)]
    return 200, {"classe": cl, "choix": {"serie": txt(c.get("serie"), 2), "difficiles": P, "rep": {"jours": jours, "par_soir": par, "heure": h, "reprise": reprise, "duree_imp": dimp, "duree_autre": daut, "pause": pause, "dabord": "autre" if c.get("dabord") == "autre" else "imp", "niveau": niv if niv != niveau_de(u) else "", "serie": txt(c.get("serie"), 2), "matieres": M, "importantes": [m for m in I if m in imp]}}, "creneaux": L, "inegal": inegal, "oubli": [m for m in M if not nb[m]], "conflits": [x for x in JOURS if x in conflits]}
def appliquer(u, c):
    """Remplace le programme d'étude (les cours ne sont pas touchés)."""
    L = c.get("creneaux")
    if not isinstance(L, list) or not L or len(L) > 21: return 400, {"error": "Programme vide."}
    ex = [x for x in creneaux(u[0]) if x["type"] == "cours"]; N = []
    for x in L:
        if not isinstance(x, dict): return 400, {"error": "Programme invalide."}
        n, err = verifier_creneau(u, dict(x, type="etude"), ex + N)
        if err: return 400, {"error": err}
        N.append(n)
    if len(ex) + len(N) > MAX_CRENEAUX: return 400, {"error": "Ton emploi du temps est plein."}
    cl, err = classe_propre(c["classe"]) if c.get("classe") else (None, "")
    if err: return 400, {"error": err}
    ch = c.get("choix")
    if isinstance(ch, dict): 
        dif = [m for m in (ch.get("difficiles") or [])[:20] if m in MATIERES]; auto = bool(c.get("notes")); vieux = MC.choix(u[0]).get("difficiles", [])
        autre = isinstance(ch.get("rep"), dict) and ch["rep"].get("niveau"); se = txt(ch.get("serie"), 2)
        MC.garder_choix(u[0], serie=MC.choix(u[0]).get("serie", "") if autre else "" if se == "CO" else se, difficiles=vieux if auto else dif, applique=dif, **({"rep": ch["rep"]} if isinstance(ch.get("rep"), dict) and len(json.dumps(ch["rep"])) < 3000 else {}))
    if cl: sql("insert or replace into edt_classe(uid,data) values(?,?)", (u[0], json.dumps(cl, ensure_ascii=False)))
    sql("delete from edt_creneaux where uid=? and type='etude'", (u[0],))
    for n in N: sql("insert into edt_creneaux(uid,jour,debut,fin,type,matiere,cree) values(?,?,?,?,?,?,?)", (u[0], n["jour"], n["debut"], n["fin"], "etude", n["matiere"], time.time()))
    return 200, {"ok": True}

# ---------------- Agenda ----------------
def agenda(uid):
    d0 = (maintenant().date() - datetime.timedelta(days=14)).isoformat()
    return [{"id": r[0], "date": r[1], "heure": r[2], "type": r[3], "titre": r[4], "matiere": r[5], "fait": bool(r[6])} for r in sql("select id,date,heure,type,titre,matiere,fait from edt_agenda where uid=? and date>=? order by date,heure limit 150", (uid, d0)).fetchall()]
def enregistrer_agenda(u, c):
    d, h, t, ti, m = txt(c.get("date"), 10), txt(c.get("heure"), 5), txt(c.get("type"), 12), txt(c.get("titre"), 100), txt(c.get("matiere"), 40)
    if len(ti) < 2: return 400, {"error": "Écris ce qu’il y a à faire."}
    if not date_ok(d): return 400, {"error": "Choisis une date."}
    if d < maintenant().date().isoformat(): return 400, {"error": "Cette date est déjà passée."}
    if h and not RE_H.fullmatch(h): return 400, {"error": "Heure invalide."}
    if t not in TYPES: t = "autre"
    if m not in MATIERES: m = ""
    if sql("select count(*) from edt_agenda where uid=?", (u[0],)).fetchone()[0] >= MAX_AGENDA:
        sql("delete from edt_agenda where uid=? and date<?", (u[0], maintenant().date().isoformat()))
        if sql("select count(*) from edt_agenda where uid=?", (u[0],)).fetchone()[0] >= MAX_AGENDA: return 400, {"error": "Ton agenda est plein. Supprime d’abord des lignes."}
    sql("insert into edt_agenda(uid,date,heure,type,titre,matiere) values(?,?,?,?,?,?)", (u[0], d, h, t, ti, m))
    return 200, {"ok": True}

# ---------------- Exercices de la séance (le choix se fait dans marque_page.py) ----------------
def vus_de(uid, mat):
    V = []
    for (d,) in sql("select data from edt_seances where uid=? and matiere=? order by id desc limit 60", (uid, mat)).fetchall()[::-1]:
        try: V += [e["ref"] for e in json.loads(d)["exos"]]
        except Exception: pass
    return list(dict.fromkeys(V[::-1]))[::-1]
def seance_json(r):
    """r = id, jour, creneau, matiere, data, fin. Le corrigé n'est envoyé qu'une fois la séance terminée."""
    d = json.loads(r[4]); fini = bool(r[5])
    return {"id": r[0], "jour": r[1], "creneau": r[2], "matiere": r[3], "fini": fini, "guide": d.get("guide"), "marque": d.get("marque"), "blanc": d.get("blanc"), **({"cand": d["cand"]} if d.get("cand") else {}),
            "exos": [{"lecon": e["lecon"], "genre": e.get("genre", ""), "d": e["d"], "q": e["q"], **({"r": e["r"]} if fini else {})} for e in d["exos"]]}
CH = "id,jour,creneau,matiere,data,fin"
def commencer(u, c):
    auj = maintenant().date().isoformat(); cr = ent(c.get("creneau")); m = txt(c.get("matiere"), 40)
    if cr < 0:          # révision du mode composition
        x = sql("select matiere,date,blanc,debut,fin from edt_revisions where id=? and uid=? and non=0", (-cr, u[0])).fetchone()
        if not x: return 404, {"error": "Cette révision n’est plus dans ton programme."}
        if x[1] != auj: return 400, {"error": "Cette révision n’est pas prévue aujourd’hui."}
        m = x[0]
    elif cr:
        x = sql("select matiere,jour from edt_creneaux where id=? and uid=? and type='etude'", (cr, u[0])).fetchone()
        if not x: return 404, {"error": "Cette séance n’est plus dans ton emploi du temps."}
        if x[1] != maintenant().weekday(): return 400, {"error": "Cette séance n’est pas prévue aujourd’hui."}
        m = x[0]
    elif m not in MATIERES: return 400, {"error": "Choisis une matière."}
    r = sql("select %s from edt_seances where uid=? and jour=? and creneau=? and matiere=? and (creneau!=0 or fin=0) order by id desc" % CH, (u[0], auj, cr, m)).fetchone()
    if not r and cr < 0 and x[2]:       # examen blanc : rien n'est composé ici, l'élève ouvre l'« Examen blanc » de Jetson AI
        n, d = maintenant(), minutes(x[4]) - minutes(x[3]); f = n + datetime.timedelta(minutes=d)
        i = sql("insert into edt_seances(uid,jour,creneau,matiere,data,debut) values(?,?,?,?,?,?)", (u[0], auj, cr, m, json.dumps({"exos": [], "blanc": {"examen": "BEPC" if niveau_de(u) == "3e" else "BAC série " + serie_bac(u), "duree": d, "debut": n.strftime("%H:%M"), "fin": f.strftime("%H:%M")}}, ensure_ascii=False), time.time())).lastrowid
        r = sql("select %s from edt_seances where id=?" % CH, (i,)).fetchone()
    libre = CA.fiche(u[0])
    if not r and c.get("voir") and not libre: return 200, {"matiere": m, "nouveau": True, **MP.montrer(u[0], niveau_de(u), m, serie_de(u))}   # l'élève dit d'abord où il en est
    if not r:
        n = sql("select count(*) from edt_seances where uid=? and jour=?", (u[0], auj)).fetchone()[0]
        if n >= 15: return 429, {"error": "Tu as déjà fait beaucoup de séances aujourd’hui. Repose-toi et reviens demain."}
        f, cand = CA.pour_seance(u, m) if libre else (txt(c.get("fil"), 30), None)
        d = MP.fabriquer(u[0], niveau_de(u), m, serie_de(u), f, BANQUE, vus_de(u[0], m), "%s|%s|%s|%s" % (u[0], auj, m, n), cr < 0)
        if cand: d["cand"] = cand
        i = sql("insert into edt_seances(uid,jour,creneau,matiere,data,debut) values(?,?,?,?,?,?)", (u[0], auj, cr, m, json.dumps(d, ensure_ascii=False), time.time())).lastrowid
        r = sql("select %s from edt_seances where id=?" % CH, (i,)).fetchone()
    return 200, {"seance": seance_json(r)}
def terminer(u, c):
    i = ent(c.get("id"))
    if not sql("select 1 from edt_seances where id=? and uid=?", (i, u[0])).fetchone(): return 404, {"error": "Séance introuvable."}
    sql("update edt_seances set fin=? where id=? and uid=? and fin=0", (time.time(), i, u[0]))
    return 200, {"seance": seance_json(sql("select %s from edt_seances where id=?" % CH, (i,)).fetchone())}

def pas_encore_vu(u, c):
    r = sql("select %s from edt_seances where id=? and uid=?" % CH, (ent(c.get("id")), u[0])).fetchone(); i = ent(c.get("i", -1))
    if not r or r[5]: return 404, {"error": "Séance introuvable ou déjà terminée."}
    d = json.loads(r[4])
    if not 0 <= i < len(d["exos"]): return 400, {"error": "Exercice introuvable."}
    d = MP.pas_vu(u[0], niveau_de(u), r[3], serie_de(u), BANQUE, vus_de(u[0], r[3]), d, i, "%s|%s" % (r[0], time.time()))
    sql("update edt_seances set data=? where id=?", (json.dumps(d, ensure_ascii=False), r[0]))
    return 200, {"seance": seance_json(sql("select %s from edt_seances where id=?" % CH, (r[0],)).fetchone())}

# ---------------- Ce que voit l'élève / le parent ----------------
def semaine(uid):
    """Séances prévues jusqu'à maintenant et séances faites, depuis lundi."""
    n = maintenant(); minuit = n.replace(hour=0, minute=0, second=0, microsecond=0) - datetime.timedelta(days=n.weekday()); lundi = minuit.date().isoformat()
    C = sql("select jour,debut,fin,cree from edt_creneaux where uid=? and type='etude'", (uid,)).fetchall(); prevu = 0
    for j, deb, fin, cree in C:   # une séance ne compte « en retard » que si elle était déjà notée avant son heure, et si son heure est finie
        d = minuit + datetime.timedelta(days=j)
        if d + datetime.timedelta(minutes=minutes(fin)) <= n and (d + datetime.timedelta(minutes=minutes(deb))).replace(tzinfo=datetime.timezone.utc).timestamp() >= (cree or 0): prevu += 1
    faites = sql("select count(*) from edt_seances where uid=? and jour>=? and fin>0", (uid, lundi)).fetchone()[0]
    R = MC.liste(uid, minuit.date(), minuit.date() + datetime.timedelta(days=6)); JB = {x["jour"] for x in R if x["blanc"]}
    if JB:      # un examen blanc remplace les études du jour
        prevu -= sum(1 for j, deb, fin, cree in C if j in JB and minuit + datetime.timedelta(days=j, minutes=minutes(fin)) <= n and (minuit + datetime.timedelta(days=j, minutes=minutes(deb))).replace(tzinfo=datetime.timezone.utc).timestamp() >= (cree or 0))
        C = [x for x in C if x[0] not in JB]
    prevu += sum((x["date"], x["fin"]) <= (n.date().isoformat(), n.strftime("%H:%M")) for x in R)
    return {"faites": faites, "prevues": len(C) + len(R), "echues": prevu}
def due(uid):
    """La séance du moment : prévue aujourd'hui, déjà commencée à l'horloge, pas finie depuis plus de 2 h, et pas encore terminée par l'élève."""
    n = maintenant(); h = n.hour * 60 + n.minute; auj = n.date().isoformat()
    fini = {r[0] for r in sql("select creneau from edt_seances where uid=? and jour=? and fin>0", (uid, auj)).fetchall()}
    R = MC.liste(uid, n.date(), n.date())
    L = [x for x in sorted((R if any(x["blanc"] for x in R) else creneaux(uid) + R), key=lambda x: x["debut"]) if x["type"] == "etude" and x["jour"] == n.weekday() and x["id"] not in fini and minutes(x["debut"]) <= h <= minutes(x["fin"]) + 120]
    return L[-1] if L else None
def en_pause(uid):
    r = sql("select pause from edt_reglages where uid=?", (uid,)).fetchone(); return bool(r and r[0])
def tableau(u):
    CA.entretien(u)
    n = maintenant(); auj = n.date().isoformat()
    try: dv = [{"titre": d["titre"], "classe": d["classe"], "date": d["limite"]} for d in G["devoirs_de"](u)["devoirs"] if d.get("limite") and d["limite"] >= auj]
    except Exception: dv = []
    fini = [r[0] for r in sql("select creneau from edt_seances where uid=? and jour=? and fin>0", (u[0], auj)).fetchall()]
    return {"conges": [] if CA.fiche(u[0]) else BI.CONGES, "niveau": niveau_de(u), "serie": serie_bac(u), "faibles": MN.faibles(u), "notees": sorted(MN.notees(u)), "difficiles": MC.choix(u[0]).get("difficiles", []), "grilles": {n: {"coefs": T, "imp": {s: importantes_de(n, s) for s in T}, "mat": matieres_niveau(n)} for n, T in GRILLES.items()}, "creneaux": creneaux(u[0]), "classe": classe_de(u[0]), "mode": MC.etat(u[0]), "epreuves": MC.epreuves(u), "objectif": OB.etat(u), "suivi": SU.etat(u), "candidat": CA.etat(u), "pause_min": (MC.choix(u[0]).get("rep") or {}).get("pause") or 15, "agenda": agenda(u[0]), "devoirs": dv, "matieres": matieres_de(u), "aujourdhui": auj, "jour": n.weekday(), "heure": n.strftime("%H:%M"), "finis": fini, "due": due(u[0]), "semaine": semaine(u[0]), "pause": en_pause(u[0]), "marques": MP.resume(u[0], niveau_de(u), serie_de(u))}
def enfants(u):
    auj = maintenant().date().isoformat(); L = []
    for i, nom, pre, niv, ser in sql("select e.id,e.nom,e.prenoms,e.etudes,e.serie from liens l join users e on e.id=l.enfant where l.parent=? and l.statut='accepte' order by l.cree", (u[0],)).fetchall():
        L.append({"id": i, "nom": prenom(pre, nom), "soir": SU.ce_soir(sql("select * from users where id=?", (i,)).fetchone()), "semaine": semaine(i), "creneaux": [x for x in creneaux(i) if x["type"] == "etude"], "marques": MP.resume(i, niv or "", (ser or "").strip().upper()), "mode": MC.etat(i), "notes": MN.parent(sql("select * from users where id=?", (i,)).fetchone()), "objectif": OB.parent(sql("select * from users where id=?", (i,)).fetchone()), "cahier": CC.parent(i), "bilan": BI.parent(sql("select * from users where id=?", (i,)).fetchone()),
                  "agenda": [a for a in agenda(i) if a["date"] >= auj and not a["fait"]][:8]})
    return {"enfants": L, "pause": en_pause(u[0]), "soir": SU.reglage(u[0])[2]}

# ---------------- Rappels ----------------
def une_fois(cle):
    return sql("insert or ignore into edt_envois(cle,t) values(?,?)", (cle, time.time())).rowcount > 0
def rappels(n=None):
    n = n or maintenant(); h = n.hour * 60 + n.minute; auj = n.date(); J = auj.isoformat(); notifier = G["notifier"]
    base = "select c.id,c.uid,c.matiere,c.debut,u.prenoms,u.nom from edt_creneaux c join users u on u.id=c.uid left join edt_reglages g on g.uid=c.uid where c.jour=? and c.type='etude' and not exists(select 1 from edt_revisions b where b.uid=c.uid and b.date=? and b.blanc=1 and b.non=0) and c.debut>? and c.debut<=? and coalesce(g.pause,0)=0 and coalesce(u.bloque,0)=0"
    revs = "select -c.id,c.uid,case when c.blanc=1 then 'examen blanc de '||c.matiere else c.matiere end,c.debut,u.prenoms,u.nom from edt_revisions c join users u on u.id=c.uid left join edt_reglages g on g.uid=c.uid where c.date=? and c.non=0 and c.debut>? and c.debut<=? and coalesce(g.pause,0)=0 and coalesce(u.bloque,0)=0"
    prevues = lambda a, b: sql(base, (n.weekday(), J, a, b)).fetchall() + sql(revs, (J, a, b)).fetchall()
    borne = lambda m: hhmm(m) if m >= 0 else ""
    for i, uid, mat, deb, pre, nom in prevues(borne(h - FENETRE_MIN), hhmm(h)):
        if une_fois("e|%s|%s" % (i, J)) and not sql("select 1 from edt_seances where uid=? and jour=? and creneau=?", (uid, J, i)).fetchone():
            notifier([uid], "📚 C'est l'heure d'étudier, %s !" % prenom(pre, nom), ("Maintenant : %s. Installe-toi au calme, avec tes feuilles et ta montre." if mat.startswith("examen blanc") else "Révision avant ta composition : %s. Tes exercices t'attendent dans Jetson AI." if i < 0 else "Maintenant : %s. Ton travail de maison t'attend dans Jetson AI.") % mat, genre="etude")
    if h >= RELANCE_MIN:
        for i, uid, mat, deb, pre, nom in prevues(borne(h - RELANCE_MIN - FENETRE_MIN), hhmm(h - RELANCE_MIN)):
            if sql("select 1 from edt_seances where uid=? and jour=? and creneau=?", (uid, J, i)).fetchone(): continue
            if une_fois("r|%s|%s" % (i, J)): notifier([uid], "%s, tu n'as pas encore commencé" % prenom(pre, nom), ("Ton %s t'attend. Tu peux encore commencer maintenant." if mat.startswith("examen blanc") else "%s : même 15 minutes, c'est déjà bien. Tu peux commencer maintenant.") % mat, genre="etude")
    if 18 * 60 <= h < 21 * 60:   # la veille à 18 h (et une semaine avant pour une composition ou un examen)
        for dans, quand, types in ((1, "demain", tuple(TYPES)), (7, "dans une semaine", ("composition", "examen"))):
            d = (auj + datetime.timedelta(days=dans)).isoformat()
            for i, uid, he, t, ti in sql("select a.id,a.uid,a.heure,a.type,a.titre from edt_agenda a left join edt_reglages g on g.uid=a.uid where a.date=? and a.fait=0 and coalesce(g.pause,0)=0 and a.type in (%s)" % ",".join("?" * len(types)), (d,) + types).fetchall():
                if une_fois("a%d|%s" % (dans, i)): notifier([uid], "🗓️ %s %s" % (TYPES[t], quand), ti + ((" à " + he.replace(":", "h")) if he else "") + (". Prépare tes affaires ce soir." if dans == 1 else ". Commence à réviser dès maintenant."), genre="agenda")
        for i, uid, mat, deb, fin in sql("select r.id,r.uid,r.matiere,r.debut,r.fin from edt_revisions r left join edt_reglages g on g.uid=r.uid where r.date=? and r.blanc=1 and r.non=0 and coalesce(g.pause,0)=0", ((auj + datetime.timedelta(days=1)).isoformat(),)).fetchall():
            if une_fois("b|%s" % i): notifier([uid], "📝 Demain : examen blanc de %s" % mat, "De %s à %s, comme le jour de l'épreuve. Couche-toi tôt." % (deb.replace(":", "h"), fin.replace(":", "h")), genre="agenda")
        MN.relances(n, une_fois, notifier)
        d1, d2 = (auj + datetime.timedelta(days=1)).isoformat(), (auj + datetime.timedelta(days=MC.JOURS_AVANT + 1)).isoformat()
        for i, uid, ti in sql("select a.id,a.uid,a.titre from edt_agenda a left join edt_reglages g on g.uid=a.uid where a.date=? and a.fait=0 and coalesce(g.pause,0)=0 and a.type in ('composition','examen') and exists(select 1 from edt_revisions r where r.uid=a.uid and r.non=0 and r.date>=? and r.date<a.date) group by a.uid", (d2, d1)).fetchall():
            if une_fois("m|%s" % i): notifier([uid], "🎯 Mode composition : c'est parti demain", "%s : dans deux semaines. Des révisions s'ajoutent quand tu n'as pas cours." % ti, genre="agenda")
def boucle():
    tour = 0
    while True:
        time.sleep(20)
        try:
            rappels(); BI.envois(maintenant(), une_fois, G["notifier"]); OB.sonner(G["push_seul"]); OB.jalons(maintenant(), une_fois, G["notifier"]); SU.envois(maintenant(), une_fois, G["notifier"]); CA.rappels(maintenant(), une_fois, G["notifier"]); RE.suivre(maintenant(), une_fois, G["notifier"]); (tour % 15 or IA.verifier()); (tour % 3 or EC.envois(maintenant(), une_fois, G["notifier"])); tour += 1
            if tour % 4000 == 1: sql("delete from edt_envois where t<?", (time.time() - 40 * 86400,))
        except Exception:
            import traceback; traceback.print_exc()

# ---------------- Adresses (/api/edt…) ----------------
def get(h, p):
    if p == "/emploi-du-temps.js":
        return HC.fichier_js(h, ICI / "emploi-du-temps.js")
    if p == "/cahier-classe.js": return HC.fichier_js(h, ICI / "cahier-classe.js")
    if p == "/candidat-libre.js": return HC.fichier_js(h, ICI / "candidat-libre.js")
    if p == "/recharge-enfant.js": return HC.fichier_js(h, ICI / "recharge-enfant.js")
    if p == "/invite-ami.js": return HC.fichier_js(h, ICI / "invite-ami.js")       # A29
    if p == "/pack-ecole.js": return HC.fichier_js(h, ICI / "pack-ecole.js")       # A30
    if p == "/mon-espace.js": return HC.fichier_js(h, ICI / "mon-espace.js")       # A31
    if p == "/inscription-roles.js": return HC.fichier_js(h, ICI / "inscription-roles.js")       # A43/A44
    if p == "/annuaire-ecoles.js": return HC.fichier_js(h, ICI / "annuaire-ecoles.js")       # A32
    if p == "/admin-ecoles": return h.envoyer(200, AN.PAGE.encode("utf8"), "text/html; charset=utf-8")       # A32
    if p == "/admin-relance": return h.envoyer(200, RL.PAGE.encode("utf8"), "text/html; charset=utf-8")       # A46
    if p == "/admin-packs": return h.envoyer(200, PK.PAGE.encode("utf8"), "text/html; charset=utf-8")       # A36
    if p == "/agent-acces.js": return HC.fichier_js(h, ICI / "agent-acces.js")
    if p == "/admin-agent": return h.envoyer(200, AA.PAGE.encode("utf8"), "text/html; charset=utf-8")       # A24
    if p == "/admin-donnees": return h.envoyer(200, PD.PAGE.encode("utf8"), "text/html; charset=utf-8")       # A22
    u = h.session()
    if not u: return h.envoyer(401, {"error": "Session expirée : reconnecte-toi."})
    if p == "/api/edt/enfants":
        return h.envoyer(200, enfants(u)) if u[1] == "parent" else h.envoyer(403, {"error": "Réservé aux parents."})
    if p == "/api/edt/ami": return h.envoyer(*IA.ecran(u))       # A29
    if p == "/api/edt/ecole": return h.envoyer(*EC.ecran(u))       # A30 : pack école
    if p == "/api/edt/recharge":     # A23
        return h.envoyer(*RE.ecran(u)) if u[1] == "parent" else h.envoyer(403, {"error": "Réservé aux parents."})
    if p == "/api/edt/cahier":       # A17 : le cahier de l'enseignant
        if u[1] != "enseignant": return h.envoyer(403, {"error": "Réservé aux enseignants."})
        Q = urllib.parse.parse_qs(urllib.parse.urlparse(h.path).query); code, rep = CC.ecran(u, ent(Q.get("cid", ["0"])[0]), ent(Q.get("t", ["0"])[0]))
        return HC.leger(h, rep) if code == 200 else h.envoyer(code, rep)
    if CA.permis(u) and p == "/api/edt/candidat": return h.envoyer(200, CA.accueil(u))      # A18
    if u[1] != "eleve" and not CA.fiche(u[0]): return h.envoyer(403, {"error": "Réservé aux élèves."})
    if p == "/api/edt/parcours": return HC.leger(h, CA.parcours(u)) if CA.fiche(u[0]) else h.envoyer(404, {"error": "introuvable"})
    if p == "/api/edt": return h.envoyer(200, tableau(u))
    q = lambda k: urllib.parse.parse_qs(urllib.parse.urlparse(h.path).query).get(k, [""])[0][:60]
    if p == "/api/edt/hors": return HC.leger(h, HC.sac(u, q("h")))
    if p == "/api/edt/lecon":
        code, rep = HC.lecon(u, q("id")); return HC.leger(h, rep) if code == 200 else h.envoyer(code, rep)
    if p == "/api/edt/bilan": return h.envoyer(200, BI.ecran(u, q("s")))
    if p == "/api/edt/notes": return h.envoyer(200, dict(MN.ecran(u, ent(urllib.parse.parse_qs(urllib.parse.urlparse(h.path).query).get("t", ["0"])[0])), absences=CC.absences(u[0])))
    if p == "/api/edt/maintenant": return h.envoyer(200, {"due": due(u[0]), "inviter": bool((SU.etat(u) or {}).get("inviter"))})
    if p == "/api/edt/lecons":
        m = urllib.parse.parse_qs(urllib.parse.urlparse(h.path).query).get("m", [""])[0]
        return h.envoyer(200, MP.montrer(u[0], niveau_de(u), m, serie_de(u))) if m in MATIERES else h.envoyer(400, {"error": "Choisis une matière."})
    h.envoyer(404, {"error": "introuvable"})
def numero_aide():
    """Le numéro WhatsApp du bouton « Besoin d'aide » : le numéro MTN des réglages de paiement (le même que dans l'administration), sinon le numéro de départ."""
    n = ""
    try: n = next((x.get("numero", "") for x in G["reglages_paie"]()["operateurs"] if x.get("id") == "mtn"), "")
    except Exception: pass
    n = "".join(c for c in str(n) if c.isdigit())
    if len(n) == 13 and n.startswith("225"): n = n[3:]
    return n if len(n) == 10 else "0556082847"
def post(h, p):
    try:
        t = int(h.headers.get("Content-Length", 0))
        if not 0 <= t <= 60000: h.close_connection = True; return h.envoyer(413, {"error": "Message trop long."})
        c = json.loads(h.rfile.read(t).decode("utf8"))
        if not isinstance(c, dict): raise ValueError
    except Exception: return h.envoyer(400, {"error": "Requête invalide."})
    o = h.headers.get("Origin")   # même protection que le serveur : une page d'un autre site ne peut pas agir au nom de l'élève
    if o and urllib.parse.urlparse(o).netloc.lower() not in {(h.headers.get("Host") or "").lower(), (h.headers.get("X-Forwarded-Host") or "").lower()}: return h.envoyer(403, {"error": "Requête refusée."})
    if p == "/api/edt/aide": return h.envoyer(200, {"tel": numero_aide()})       # A42 : bouton « Besoin d'aide » (WhatsApp)
    if p == "/api/edt/annuaire-liste": return h.envoyer(*AN.liste(c, h.ip()))       # A37 : formulaire d'inscription
    if p == "/api/edt/acces": return h.envoyer(*AA.parler(h, c))       # A24 : la personne n'est pas encore connectée
    if p == "/api/admin/agent": return h.envoyer(*AA.admin(c, h.ip()))
    if p == "/api/admin/ecoles": return h.envoyer(*AN.admin(c, h.ip()))       # A32
    if p == "/api/admin/relance": return h.envoyer(*RL.admin(c, h.ip()))       # A46
    if p == "/api/admin/packs": return h.envoyer(*PK.admin(c, h.ip()))       # A36
    if p == "/api/admin/donnees": return h.envoyer(*PD.admin(c, h.ip()))       # A22
    u = h.session()
    if not u: return h.envoyer(401, {"error": "Session expirée : reconnecte-toi."})
    if p == "/api/edt/ami-lier": return h.envoyer(*IA.lier(u, c))       # A29
    if p == "/api/edt/ecole-agir": return h.envoyer(*EC.agir(u, c, h.ip()))       # A30
    if p == "/api/edt/annuaire": return h.envoyer(*AN.parler(u, c))       # A32
    if p == "/api/edt/appareil": return AA.appareil(h, u)       # A24
    if p in ("/api/edt/recharge-payer", "/api/edt/recharge-donner"):       # A23
        if u[1] != "parent": return h.envoyer(403, {"error": "Réservé aux parents."})
        if G["trop_de_tentatives"](str(u[0]), "edt-recharge", 20, 60): return h.envoyer(429, {"error": "Vous allez trop vite. Attendez une minute."})
        return h.envoyer(*(RE.payer(u, c, h.ip()) if p.endswith("payer") else RE.donner(u, c)))
    if u[1] == "parent" and p == "/api/edt/pause":      # le parent peut arrêter de recevoir le bilan
        sql("insert or replace into edt_reglages(uid,pause) values(?,?)", (u[0], 1 if c.get("actif") else 0)); return h.envoyer(200, {"ok": True})
    if u[1] == "parent" and p == "/api/edt/soir": return h.envoyer(*SU.regler(u, c))
    if p.startswith("/api/edt/cahier/"):       # A17
        if u[1] != "enseignant": return h.envoyer(403, {"error": "Réservé aux enseignants."})
        if G["trop_de_tentatives"](str(u[0]), "edt-cahier", 60, 60): return h.envoyer(429, {"error": "Vous allez trop vite. Attendez quelques secondes."})
        f = CC.OPS.get(p[len("/api/edt/cahier/"):]); return h.envoyer(*(f(u, c) if f else (404, {"error": "introuvable"})))
    if CA.permis(u) and p == "/api/edt/candidat": return h.envoyer(*CA.creer(u, c))      # A18
    if u[1] != "eleve" and not CA.fiche(u[0]): return h.envoyer(403, {"error": "Réservé aux élèves."})
    if G["trop_de_tentatives"](str(u[0]), "edt", 60, 60): return h.envoyer(429, {"error": "Tu vas trop vite. Attends quelques secondes."})
    op, i = p[len("/api/edt/"):], ent(c.get("id")); code, rep = 200, {"ok": True}
    if op == "creneau": code, rep = enregistrer_creneau(u, c)
    elif op == "creneau-supprimer": sql("delete from edt_creneaux where id=? and uid=?", (i, u[0]))
    elif op == "proposer": code, rep = proposer(u, c)
    elif op == "appliquer": code, rep = appliquer(u, c)
    elif op == "agenda": code, rep = enregistrer_agenda(u, c)
    elif op == "agenda-fait": sql("update edt_agenda set fait=? where id=? and uid=?", (1 if c.get("fait") else 0, i, u[0]))
    elif op == "agenda-supprimer": sql("delete from edt_agenda where id=? and uid=?", (i, u[0]))
    elif op == "commencer": code, rep = commencer(u, c)
    elif op == "pas-vu": code, rep = pas_encore_vu(u, c)
    elif op == "marque":
        m = txt(c.get("matiere"), 40)
        f = lambda: MP.enregistrer(u[0], niveau_de(u), m, serie_de(u), c)
        premiere = not sql("select 1 from edt_marque where uid=? and matiere=? and fil=?", (u[0], m, txt(c.get("fil"), 30))).fetchone()
        code, rep = (OB.sans_credit(u, f) if premiere else f()) if m in MATIERES else (400, {"error": "Choisis une matière."})
    elif op == "revisions": MC.garder_choix(u[0], sans=1 if c.get("sans") else 0)
    elif op == "revision-non": sql("update edt_revisions set non=1 where id=? and uid=?", (-i, u[0]))
    elif op == "objectif": code, rep = OB.regler(u, c)
    elif op == "lecon-finie": code, rep = OB.lecon_finie(u, c)
    elif op == "candidat-regler" and CA.fiche(u[0]): code, rep = CA.regler(u, c)
    elif op == "candidat-arret" and CA.fiche(u[0]): code, rep = CA.arreter(u)
    elif op == "candidat-lecon" and CA.fiche(u[0]): code, rep = CA.lecon(u, c)
    elif op == "parent-tard": code, rep = SU.plus_tard(u)
    elif op == "chrono": code, rep = OB.chrono(u, c)
    elif op == "sync": code, rep = HC.synchroniser(u, c)
    elif op == "note": code, rep = MN.noter(u, c)
    elif op == "note-supprimer": sql("delete from edt_notes where id=? and uid=? and eid=0", (i, u[0]))
    elif op == "notes-regler": code, rep = MN.regler(u, c)
    elif op == "notes-adapter": code, rep = MN.adapter(u)
    elif op == "terminer": code, rep = terminer(u, c)
    elif op == "pause": sql("insert or replace into edt_reglages(uid,pause) values(?,?)", (u[0], 1 if c.get("actif") else 0))
    else: code, rep = 404, {"error": "introuvable"}
    if code == 200 and op in ("creneau", "creneau-supprimer", "appliquer", "agenda", "agenda-fait", "agenda-supprimer", "revisions", "note", "note-supprimer", "notes-regler"): MC.refaire(u)
    h.envoyer(code, rep)

def brancher(g, minuteur=True):
    """Appelé une seule fois par jetson_server.py, juste avant le démarrage."""
    global G, BANQUE
    PD.G = g
    if minuteur: PD.au_demarrage()       # A22 : disque effacé = la dernière copie est remise avant tout le reste
    g["site_ouvert"] = lambda: True       # A45 : le site est ouvert à tous (plus de page « Bientôt disponible » ni de code d'accès) pour que les gens puissent visiter
    HH = g["H"]; envoyer_ia0 = HH.envoyer
    def envoyer_ia(self, code, data=None, *a, **k):      # A45 : tant que la clé de l'IA n'est pas là, message gentil au lieu d'un message technique
        if code == 503 and isinstance(data, dict) and str(data.get("error", "")).startswith("La clé API n'est pas configurée"):
            data = {"error": "🔧 L'assistant IA de Jetson AI n'est pas encore activé. Il sera disponible très bientôt. En attendant, tu peux visiter l'application et regarder les cours."}
        return envoyer_ia0(self, code, data, *a, **k)
    HH.envoyer = envoyer_ia
    G = g; MP.sql = g["sql"]; MC.E = MN.E = HC.E = BI.E = OB.E = SU.E = CC.E = CA.E = RE.E = AA.E = IA.E = EC.E = AN.E = PK.E = RL.E = sys.modules[__name__]; MN.MC = MC; MC.MN = HC.MN = BI.MN = MN; HC.MC = BI.MC = MC; HC.MP = BI.MP = MP; HC.BI = OB.BI = BI; OB.MC = MC; OB.MN = MN; OB.MP = MP; SU.MC = MC; SU.BI = BI; CC.MN = MN; CC.MC = MC; CA.MC = MC; CA.MN = MN; CA.MP = MP; CA.OB = OB; OB.CA = BI.CA = HC.CA = CA; MP.libre = CA.fiche; g["SW"] = HC.SW_AVANT + g["SW"]
    BANQUE = json.loads((ICI / "exercices_maison.json").read_text(encoding="utf8"))
    with g["VERROU"]: g["DB"].executescript(TABLES + MP.TABLES + MC.TABLES + MN.TABLES + HC.TABLES + BI.TABLES + OB.TABLES + SU.TABLES + CC.TABLES + CA.TABLES + RE.TABLES + AA.TABLES + IA.TABLES + EC.TABLES + AN.TABLES + PK.TABLES + RL.TABLES); g["DB"].commit()
    if not any(r[1] == "blanc" for r in sql("pragma table_info(edt_revisions)").fetchall()): sql("alter table edt_revisions add column blanc integer default 0")   # A9 déjà installé
    if not any(r[1] == "eid" for r in sql("pragma table_info(edt_notes)").fetchall()): sql("alter table edt_notes add column eid integer default 0")   # A17 : note envoyée par le professeur
    sql("create index if not exists idx_edt_n_eid on edt_notes(eid)")
    CA.meme_acces(g); MP.relier(g, OB)       # A19
    refaire0 = MC.refaire
    def refaire(u): CA.refaire(u, refaire0)       # A18 : examens blancs du candidat libre (rien pour les élèves)
    MC.refaire = refaire
    H = g["H"]; get0, post0, suppr0 = H._get, H._post, g["supprimer_compte"]
    def a_moi(p): return p in ("/emploi-du-temps.js", "/cahier-classe.js", "/candidat-libre.js", "/recharge-enfant.js", "/admin-donnees", "/api/admin/donnees", "/agent-acces.js", "/invite-ami.js", "/pack-ecole.js", "/mon-espace.js", "/annuaire-ecoles.js", "/inscription-roles.js", "/admin-ecoles", "/admin-agent", "/api/admin/agent", "/api/admin/ecoles", "/admin-packs", "/api/admin/packs", "/admin-relance", "/api/admin/relance") or p == "/api/edt" or p.startswith("/api/edt/")
    def libre(self, p):   # le HTTPS forcé et le code d'accès visiteur restent gérés par le serveur
        return not (g["TRUST_PROXY"] and self.headers.get("X-Forwarded-Proto") == "http") and (p in ("/admin-donnees", "/admin-agent", "/admin-ecoles", "/admin-packs", "/admin-relance") or g["site_ouvert"]() or self._passe_la_barriere(p))
    def _get(self):
        p = self.path.split("?")[0]
        return get(self, p) if a_moi(p) and libre(self, p) else get0(self)
    def _post(self):
        p = self.path.split("?")[0]
        return post(self, p) if (p.startswith("/api/edt/") or p in ("/api/admin/donnees", "/api/admin/agent", "/api/admin/ecoles", "/api/admin/packs", "/api/admin/relance")) and libre(self, p) else post0(self) if p != "/api/classe/supprimer" else (post0(self), CC.nettoyer())[0]
    def supprimer_compte(uid):   # un compte supprimé ne laisse rien ici non plus
        for t in ("edt_creneaux", "edt_agenda", "edt_seances", "edt_reglages", "edt_classe", "edt_revisions", "edt_choix", "edt_notes", "edt_notes_reg", "edt_hors", "edt_bilans", "edt_objectif", "edt_chrono", "edt_suivi", "edt_marque", "edt_faites", "edt_pasvu", "edt_eval_notes", "edt_absences", "edt_candidat"):
            try: sql("delete from %s where uid=?" % t, (uid,))
            except Exception: pass
        try: IA.supprimer(uid)
        except Exception: pass
        try: AN.supprimer(uid)
        except Exception: pass
        try: EC.supprimer(uid)
        except Exception: pass
        try: AA.supprimer(uid)
        except Exception: pass
        try: sql("delete from edt_dons where parent=?", (uid,)); sql("update edt_dons set enfant=0 where enfant=?", (uid,))
        except Exception: pass
        r = suppr0(uid)
        try: CC.nettoyer()
        except Exception: pass
        return r
    SU.retrait(g); CP.installer(g); ecran0 = RE.ecran; RE.ecran = lambda u: CP.corriger_ecran(ecran0(u)); RE.brancher(g); EC.brancher(g); AN.brancher(g); AN.imposer(g); PD.lien_admin(g); AA.lien_admin(g); AN.lien_admin(g)
    H._get, H._post, g["supprimer_compte"] = _get, _post, supprimer_compte
    if minuteur: threading.Thread(target=boucle, daemon=True).start(); threading.Thread(target=PD.veiller, daemon=True).start(); PD.a_l_arret()
    print("Jetson AI : emploi du temps branché (%d exercices de maison + %d exercices de calcul automatiques, suivi de %d leçons)." % (len(BANQUE), len(exercices_calcul.CALCUL), sum(len(L) for M in MP.LECONS.values() for L in M.values())))
