# -*- coding: utf-8 -*-
"""Jetson AI – ajout A9 : le mode composition.
Quand l'élève note une composition ou un examen dans son agenda, des séances de révision de 45 minutes s'ajoutent pendant les 14 jours d'avant,
seulement quand il n'a pas cours. Après la composition, il n'y en a plus : le programme de la semaine n'est jamais modifié.
- une seule révision en plus par jour, jamais le jour d'une composition, jamais un jour où l'élève n'étudie pas (ses jours de repos restent libres) ;
- pas plus de 2 révisions de la même matière par semaine ; les gros coefficients et les matières difficiles reviennent plus souvent ;
- l'élève peut en refuser une seule, ou toutes.
Ajout A10 : en Terminale et en 3e, un examen blanc par semaine (2 au plus), une demi-journée sans cours, avec la vraie durée de l'épreuve.
Ce jour-là, il remplace les études prévues. Le sujet est composé par l'« Examen blanc » qui existe déjà dans Jetson AI."""
import datetime, json
E = MN = None   # modules emploi_du_temps et mes_notes (posés au branchement)
JOURS_AVANT, DUREE, PAR_SEMAINE = 14, 45, 2
# Durée des épreuves écrites en minutes, relevée sur les sujets officiels du dossier (BAC 2006 à 2026, BEPC). Maths A : 3 h en A1.
_LETTRES = {"Français": 240, "Philosophie": 240, "Histoire-Géographie": 210}
EPREUVES = {"A": dict(_LETTRES, **{"Mathématiques": 180, "Anglais": 180, "Espagnol": 180, "Allemand": 180}),
            "C": dict(_LETTRES, **{"Mathématiques": 240, "Physique-Chimie": 180, "SVT": 180}),
            "D": dict(_LETTRES, **{"Mathématiques": 240, "Physique-Chimie": 180, "SVT": 240}),
            "3e": {m: 120 for m in ("Français", "Mathématiques", "Physique-Chimie", "SVT", "Histoire-Géographie", "Anglais", "Espagnol", "Allemand", "EDHC")}}
EPREUVES["A1"] = EPREUVES["A"]; EPREUVES["A2"] = dict(EPREUVES["A"], **{"Mathématiques": 120})     # maths A2 : 2 h, d'après le seul sujet du dossier (2007)
def epreuves(u):
    n = E.niveau_de(u); return EPREUVES["3e"] if n == "3e" else EPREUVES.get(E.serie_bac(u), {}) if n == "Terminale" else {}
TABLES = """create table if not exists edt_revisions(id integer primary key autoincrement, uid integer, date text, debut text, fin text, matiere text, non integer default 0, cree real default 0, blanc integer default 0);
create index if not exists idx_edt_r on edt_revisions(date, non, debut);
create index if not exists idx_edt_ru on edt_revisions(uid, date);
create table if not exists edt_choix(uid integer primary key, data text);"""

def choix(uid):
    r = E.sql("select data from edt_choix where uid=?", (uid,)).fetchone()
    try: return json.loads(r[0]) if r else {}
    except Exception: return {}
def garder_choix(uid, **k):
    E.sql("insert or replace into edt_choix(uid,data) values(?,?)", (uid, json.dumps({**choix(uid), **k}, ensure_ascii=False)))
def compositions(uid):
    """[(date, titre, matière ou "" pour toutes les matières)] à venir."""
    return [(datetime.date.fromisoformat(d), t, m) for d, t, m in E.sql("select date,titre,matiere from edt_agenda where uid=? and fait=0 and type in ('composition','examen') and date>=? order by date", (uid, E.maintenant().date().isoformat())).fetchall()]
def visees(C, d): return [c for c in C if d < c[0] <= d + datetime.timedelta(days=JOURS_AVANT)]

def refaire(u):
    """Recalcule les révisions à venir. Appelé quand l'agenda, les cours ou le programme changent. Ce qui est passé, commencé ou refusé ne bouge pas."""
    uid, n = u[0], E.maintenant(); auj = n.date(); J, H = auj.isoformat(), n.strftime("%H:%M")
    E.sql("delete from edt_revisions where uid=? and non=0 and (date>? or (date=? and debut>?)) and not exists(select 1 from edt_seances s where s.uid=edt_revisions.uid and s.jour=edt_revisions.date and s.creneau=-edt_revisions.id)", (uid, J, J, H))
    ch, C, cl = choix(uid), compositions(uid), E.classe_de(uid); S = E.creneaux(uid); ET = [x for x in S if x["type"] == "etude"]
    if ch.get("sans") or not C or not cl or not ET: return
    M = list(dict.fromkeys(x["matiere"] for x in ET)); actifs = {x["jour"] for x in ET}
    if len(actifs) == 7: actifs.discard(6)      # il étudie déjà tous les jours : rien en plus le dimanche
    K = E.COEFS.get(E.serie_bac(u), {}) if E.niveau_de(u).startswith(("2nde", "1ère", "Terminale")) else {}
    temps = lambda m: sum(E.minutes(x["fin"]) - E.minutes(x["debut"]) for x in ET if x["matiere"] == m) / 60
    dif = MN.difficiles(u)
    base = lambda m: (K.get(m, 1) if K else temps(m) or 1) * (1.5 if m in dif else 1)
    pris = {d: m for d, m in E.sql("select date,matiere from edt_revisions where uid=? and date>=?", (uid, (auj - datetime.timedelta(days=JOURS_AVANT)).isoformat())).fetchall()}
    faites = [(datetime.date.fromisoformat(d), m) for d, m in E.sql("select date,matiere from edt_revisions where uid=? and non=0 and date>=?", (uid, (auj - datetime.timedelta(days=JOURS_AVANT)).isoformat())).fetchall()]
    jours_compo = {c[0] for c in C}
    def poids_du(d):
        P = {}
        for date, _, m in visees(C, d):
            for x in ([m] if m else M): P[x] = max(P.get(x, 0), base(x) * (1.5 if m and (date - d).days <= 7 else 1))
        return P
    # examens blancs : la première demi-journée libre assez longue, entre 14 et 8 jours avant, puis entre 7 et 2 jours avant
    EP = epreuves(u); blancs = [(datetime.date.fromisoformat(d), m) for d, m in E.sql("select date,matiere from edt_revisions where uid=? and blanc=1 and date>=?", (uid, (auj - datetime.timedelta(days=JOURS_AVANT)).isoformat())).fetchall()]
    for c in sorted({c[0] for c in C}) if EP else ():
        for loin, pres in ((14, 8), (7, 2)):
            F = [c - datetime.timedelta(days=k) for k in range(loin, pres - 1, -1)]
            if any(y in F for y, _ in blancs): continue
            fait = None
            for d in sorted(F, key=lambda d: (d.weekday() != 5, d)):          # le samedi d'abord
                j = d.weekday()
                if d <= auj or d in jours_compo or d.isoformat() in pris or j not in actifs or any(abs((d - y).days) < 5 for y, _ in blancs): continue
                P = {m: p / (1 + 3 * sum(1 for y, z in blancs if z == m and y > d - datetime.timedelta(days=JOURS_AVANT))) for m, p in poids_du(d).items() if m in EP}
                soir = min([E.minutes(x["debut"]) for x in ET if x["jour"] == j and x["debut"] >= "17:00"] or [19 * 60]); cours = [x for x in E.occupe(cl) + [x for x in S if x["type"] == "cours"] if x["jour"] == j]
                for m in sorted(P, key=lambda m: (-P[m], M.index(m) if m in M else 99)):
                    for a, pref, z in E.moments_libres(cl, j, soir):
                        t = E.caser((a, 8 * 60 if a < 12 * 60 else 14 * 60, z), EP[m], cours)
                        if t is not None: fait = (d, t, m); break
                    if fait: break
                if fait: break
            if fait:
                d, t, m = fait; blancs.append((d, m)); faites.append((d, m)); pris[d.isoformat()] = m
                E.sql("insert into edt_revisions(uid,date,debut,fin,matiere,cree,blanc) values(?,?,?,?,?,?,1)", (uid, d.isoformat(), E.hhmm(t), E.hhmm(t + EP[m]), m, E.time.time()))
    for d in sorted({c[0] - datetime.timedelta(days=k) for c in C for k in range(1, JOURS_AVANT + 1)}):
        j = d.weekday()
        if d < auj or d in jours_compo or d.isoformat() in pris or j not in actifs: continue
        jour = [x for x in ET if x["jour"] == j]; soir = min([E.minutes(x["debut"]) for x in jour if x["debut"] >= "17:00"] or [19 * 60])
        occupe = [x for x in E.occupe(cl) + S if x["jour"] == j] + ([{"debut": "00:00", "fin": H}] if d == auj else [])
        deb = None
        for a, pref, z in E.moments_libres(cl, j, soir):
            for x in jour:                       # après l'étude déjà prévue dans ce moment, avec du repos entre les deux
                if a <= E.minutes(x["debut"]) < z: pref = max(pref, E.minutes(x["fin"]) + 30)
            deb = E.caser((a, pref, z), DUREE, occupe)
            if deb is not None: break
        if deb is None: continue
        P = poids_du(d)
        lundi = d - datetime.timedelta(days=j)
        P = {m: p for m, p in P.items() if sum(1 for x, y in faites if y == m and lundi <= x <= lundi + datetime.timedelta(days=6)) < PAR_SEMAINE}
        if not P: continue
        nb = lambda m: sum(1 for x, y in faites if y == m and x > d - datetime.timedelta(days=JOURS_AVANT))
        m = min(P, key=lambda m: ((nb(m) + .5) / P[m] * (2 if any(x["matiere"] == m for x in jour) else 1), -P[m], M.index(m) if m in M else 99))
        E.sql("insert into edt_revisions(uid,date,debut,fin,matiere,cree) values(?,?,?,?,?,?)", (uid, d.isoformat(), E.hhmm(deb), E.hhmm(deb + DUREE), m, E.time.time())); faites.append((d, m))

def liste(uid, a, b):
    """Révisions entre deux dates ; l'identifiant est négatif pour ne jamais être confondu avec un créneau de la semaine."""
    return [{"id": -r[0], "date": r[1], "jour": datetime.date.fromisoformat(r[1]).weekday(), "debut": r[2], "fin": r[3], "matiere": r[4], "type": "etude", "rev": 1, "blanc": r[5]}
            for r in E.sql("select id,date,debut,fin,matiere,blanc from edt_revisions where uid=? and non=0 and date>=? and date<=? order by date,debut", (uid, a.isoformat(), b.isoformat())).fetchall()]
def jours_blancs(uid, a, b):
    """Jours où un examen blanc remplace les études de la semaine."""
    return {x["date"] for x in liste(uid, a, b) if x["blanc"]}
def etat(uid):
    """Ce que montre l'écran."""
    auj = E.maintenant().date(); C = compositions(uid); C1 = [c for c in C if c[0] > auj]
    if not C1: return {"actif": 0, "revisions": liste(uid, auj, auj)}
    d, t, m = C1[0]; R = liste(uid, auj, d); sans = bool(choix(uid).get("sans"))
    manque = "" if sans or R else "programme" if not any(x["type"] == "etude" for x in E.creneaux(uid)) else "classe" if not E.classe_de(uid) else "place"
    return {"actif": 1 if (d - auj).days <= JOURS_AVANT else 0, "date": d.isoformat(), "titre": t, "matiere": m, "debut": (d - datetime.timedelta(days=JOURS_AVANT)).isoformat(), "sans": sans, "manque": manque, "revisions": R}
