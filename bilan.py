# -*- coding: utf-8 -*-
"""Jetson AI – ajout A13 : le bilan du dimanche. Aucun appel à l'IA, aucun crédit.
Chaque dimanche à 18 h, l'élève et son parent lié reçoivent un résumé : les séances faites, les progrès, et la matière à travailler la semaine d'après.
Une photo de la semaine est gardée (edt_bilans) : c'est elle qui permet de comparer avec la semaine d'avant."""
import datetime, json
E = MC = MN = MP = CA = None            # posés au branchement
HEURE = 18
# congés officiels 2026-2027 (à compléter chaque année) : pas de reproche pendant les congés
CONGES = [("2026-10-23", "2026-11-01"), ("2026-12-18", "2027-01-03"), ("2027-02-05", "2027-02-14"), ("2027-03-19", "2027-04-04"), ("2027-07-30", "2027-09-12")]
TABLES = "create table if not exists edt_bilans(uid integer, lundi text, data text, cree real, primary key(uid, lundi));"
J1 = datetime.timedelta(days=1)

def lundi_de(d): return d - J1 * d.weekday()
def conges(l):
    """La semaine compte au moins 4 jours de congé, du lundi au vendredi ? (3 si la semaine est coupée en deux)"""
    return sum(any(a <= (l + J1 * k).isoformat() <= b for a, b in CONGES) for k in range(5)) >= 3
def duree(m): return "%d min" % m if m < 60 else "%d h" % (m // 60) + (" %02d" % (m % 60) if m % 60 else "")
def v(x): return ("%.2f" % x).rstrip("0").rstrip(".").replace(".", ",")
def pl(n, mot): return "%d %s%s" % (n, mot, "s" if n > 1 else "")
def pls(n): return "%d séance%s terminée%s" % ((n,) + (("s", "s") if n > 1 else ("", "")))
def photo(uid, l):
    r = E.sql("select data from edt_bilans where uid=? and lundi=?", (uid, l.isoformat())).fetchone()
    try: d = json.loads(r[0]) if r else None
    except Exception: d = None
    return None if d and d.get("vide") else d      # « vide » : l'élève n'utilisait pas encore le programme cette semaine-là
def garder(uid, l, d): E.sql("insert or replace into edt_bilans(uid,lundi,data,cree) values(?,?,?,?)", (uid, l.isoformat(), json.dumps(d, ensure_ascii=False), E.time.time()))

def seances(uid, l, n):
    """Séances prévues dont l'heure est passée, et séances terminées, dans la semaine du lundi l."""
    ts = lambda d, h: datetime.datetime.combine(d, datetime.time(), datetime.timezone.utc).timestamp() + E.minutes(h) * 60
    fin7 = l + J1 * 6; R = MC.liste(uid, l, fin7); JB = {x["date"] for x in R if x["blanc"]}; P = []; maint = n.replace(tzinfo=datetime.timezone.utc).timestamp()
    for i, j, a, b, m, cree in E.sql("select id,jour,debut,fin,matiere,cree from edt_creneaux where uid=? and type='etude'", (uid,)).fetchall():
        d = l + J1 * j
        if d.isoformat() not in JB and ts(d, a) >= (cree or 0): P.append((d, i, a, b, m))
    P += [(datetime.date.fromisoformat(x["date"]), x["id"], x["debut"], x["fin"], x["matiere"]) for x in R]
    F = []
    for j, cr, m, data, deb, fin in E.sql("select jour,creneau,matiere,data,debut,fin from edt_seances where uid=? and jour>=? and jour<=? and fin>0", (uid, l.isoformat(), fin7.isoformat())).fetchall():
        try: x = json.loads(data)
        except Exception: x = {"exos": []}
        F.append({"jour": j, "cr": cr, "m": m, "exos": len(x["exos"]), "min": max(1, min(180, round((fin - (deb or fin)) / 60)))})
    faites = {(x["jour"], x["cr"]) for x in F}; P = [p for p in P if ts(p[0], p[3]) <= maint or (p[0].isoformat(), p[1]) in faites]
    return P, F, faites
def calculer(u, l, n, etat=None):
    uid = u[0]; P, F, faites = seances(uid, l, n); M = {}
    for d, i, a, b, m in P:
        x = M.setdefault(m, {"prevues": 0, "faites": 0, "ratees": 0}); x["prevues"] += 1
        if (d.isoformat(), i) not in faites: x["ratees"] += 1
    for f in F: M.setdefault(f["m"], {"prevues": 0, "faites": 0, "ratees": 0})["faites"] += 1
    if etat is None:                 # où en est l'élève aujourd'hui (leçons finies et moyennes)
        niv, ser = E.niveau_de(u), E.serie_de(u); L = {}
        for (m,) in E.sql("select distinct matiere from (select matiere from edt_faites where uid=? union select matiere from edt_marque where uid=?)", (uid, uid)).fetchall(): L[m] = sorted(MP.etat(uid, niv, m, ser)["faites"])
        a, t = MN.dernier(u); C = MN.calcul(u, a, t) if t else {"matieres": [], "moyenne": None}
        etat = {"lecons": L, "tri": [a, t], "moyenne": C["moyenne"], "moyennes": {x["matiere"]: x["moy"] for x in C["matieres"]}}
    prevues = len(P); hors = sum(1 for f in F if (f["jour"], f["cr"]) not in {(p[0].isoformat(), p[1]) for p in P})
    return {"faites": len(F), "prevues": prevues + hors, "exos": sum(f["exos"] for f in F), "minutes": sum(f["min"] for f in F), "jours": sorted({f["jour"] for f in F}), "matieres": M, **etat}

def progres(d, av, niveau, serie):
    """Seulement ce qui avance vraiment. [(phrase pour l'élève, phrase pour le parent)]"""
    R = []
    if not av: return R
    if d["faites"] > av["faites"]: k = d["faites"] - av["faites"]; R.append(("%s de plus que la semaine d’avant." % pl(k, "séance").capitalize(),) * 2)
    for m, L in sorted(d["lecons"].items()):
        if m not in av["lecons"]: continue           # matière indiquée pour la première fois : ce n'est pas un progrès de la semaine
        N = [x for x in L if x not in av["lecons"][m]]; T = {x["id"]: x["t"] for x in MP.lecons(niveau, m, serie)}
        if N: R.append(("%s : %s finie%s%s." % (m, pl(len(N), "leçon"), "s" if len(N) > 1 else "", " (« %s »)" % T[N[0]] if len(N) == 1 and N[0] in T else ""),) * 2)
    if d["tri"] == av["tri"]:
        for m, x in sorted(d["moyennes"].items(), key=lambda z: -(z[1] - av["moyennes"].get(z[0], z[1]))):
            y = av["moyennes"].get(m)
            if y is not None and x > y: R.append(("%s : ta moyenne monte, de %s à %s." % (m, v(y), v(x)), "%s : sa moyenne monte, de %s à %s." % (m, v(y), v(x))))
        if d["moyenne"] is not None and av["moyenne"] is not None and d["moyenne"] > av["moyenne"]: R.insert(0, ("Ta moyenne générale monte, de %s à %s." % (v(av["moyenne"]), v(d["moyenne"])), "Sa moyenne générale monte, de %s à %s." % (v(av["moyenne"]), v(d["moyenne"]))))
    return R[:5]
def priorite(u, d, l):
    """La matière à travailler la semaine d'après, et pourquoi. Notes basses et composition proche d'abord, puis séances manquées, puis coefficient."""
    K = MN.coefs(u); S = [x for x in E.creneaux(u[0]) if x["type"] == "etude"]; M = [m for m in dict.fromkeys([x["matiere"] for x in S] + MN.faibles(u) + list(d["matieres"])) if m not in MN.HORS_ETUDE and m in E.MATIERES]
    if not M: return None
    suiv = l + J1 * 7; CP = {}
    for (date, m) in E.sql("select date,matiere from edt_agenda where uid=? and fait=0 and type in ('composition','examen') and date>=? and date<=? order by date desc", (u[0], suiv.isoformat(), (suiv + J1 * 13).isoformat())).fetchall():
        if m: CP[m] = date
    dif = MC.choix(u[0]).get("difficiles", []); kmax = max(K.get(m, 1) for m in M); N = []
    for m in M:
        moy = d["moyennes"].get(m); x = d["matieres"].get(m, {}); r = x.get("ratees", 0); p = K.get(m, 1) / kmax
        bas = max(0, 10 - moy) if moy is not None else 0; ecart = max(0, (d["moyenne"] or 0) - 2 - moy) if moy is not None else 0
        pts = {"compo": 4 if m in CP else 0, "note": (2 + bas) * (.5 + p / 2) if bas else (1 + ecart) * (.5 + p / 2) if ecart else 0, "rate": 1.2 * r * (.5 + p / 2), "dur": 1.5 if m in dif and moy is None else 0}
        N.append((sum(pts.values()) + p * .5, m, pts, moy, r))
    N.sort(key=lambda z: (-z[0], M.index(z[1]))); _, m, pts, moy, r = N[0]; h = max(pts, key=lambda k: pts[k])
    if not pts[h]: pq = ("c’est un de tes plus gros coefficients.", "c’est un de ses plus gros coefficients.") if K.get(m, 1) > 1 else ("commence la semaine avec elle.", "il est bon de commencer la semaine avec elle.")
    elif h == "compo": j = E.JOURS[datetime.date.fromisoformat(CP[m]).weekday()].lower() + " " + "/".join(CP[m].split("-")[:0:-1]); pq = ("tu composes %s." % j, "une composition est prévue %s." % j)
    elif h == "note": pq = (("ta moyenne est de %s." % v(moy), "sa moyenne est de %s." % v(moy)) if moy < 10 else ("ta moyenne (%s) est sous ta moyenne générale." % v(moy), "sa moyenne (%s) est sous sa moyenne générale." % v(moy)))
    elif h == "rate": pq = ("%s cette semaine." % ("une séance n’a pas été faite" if r == 1 else "%d séances n’ont pas été faites" % r),) * 2
    else: pq = ("tu as dit que c’est difficile pour toi.", "votre enfant la trouve difficile.")
    Q = sorted((x for x in S if x["matiere"] == m), key=lambda x: (x["jour"], x["debut"])); q = ("%s à %s" % (E.JOURS[Q[0]["jour"]].lower(), Q[0]["debut"].replace(":", "h"))) if Q else ""
    e = MP.etat(u[0], E.niveau_de(u), m, E.serie_de(u))["marques"]; ti = next(iter(e.values()))["titre"] if e else ""
    return {"matiere": m, "pourquoi": pq[0], "pourquoi_parent": pq[1], "quand": q, "lecon": ti}

def actif(uid): return bool(E.sql("select 1 from edt_creneaux where uid=? and type='etude' union all select 1 from edt_seances where uid=? limit 1", (uid, uid)).fetchone())
def fin_de(l): return datetime.datetime.combine(l + J1 * 6, datetime.time(23, 59))
def semaine(u, l):
    """Le bilan complet d'une semaine. Semaine en cours : jusqu'à maintenant. Semaine passée : la photo gardée."""
    n = E.maintenant().replace(tzinfo=None); cours = l == lundi_de(n.date()); d = None if cours else photo(u[0], l)
    if d is None or not d.get("final") and not cours:
        d = calculer(u, l, n if cours else fin_de(l), {k: d[k] for k in ("lecons", "tri", "moyenne", "moyennes")} if d else None); d["priorite"] = priorite(u, d, l)
        if not cours:
            d["final"] = 1
            if d["prevues"] or d["faites"]: garder(u[0], l, d)
    pr = progres(d, photo(u[0], l - J1 * 7), E.niveau_de(u), E.serie_de(u)); f, p = d["faites"], d["prevues"]; c = conges(l) and not CA.fiche(u[0])
    if c and not f: mot = ("C’est les congés : repose-toi. Une petite lecture de temps en temps suffit.", "C’est les congés : le repos compte aussi.")
    elif cours and not (n.weekday() == 6 and n.hour >= HEURE):      # la semaine n'est pas finie
        m0 = "Aucune séance n’était prévue pour le moment." if not p and not f else "Tu es à jour, bravo !" if f >= p else "Tu as déjà commencé. Continue, la semaine n’est pas finie." if f else "Pas encore de séance terminée. Il n’est pas trop tard pour commencer."; mot = (m0, m0)
    elif not p and not f: mot = ("Aucune séance n’était prévue.", "Aucune séance n’était prévue.")
    elif not f: mot = ("Pas de séance terminée cette semaine. La semaine prochaine, vise une seule séance pour repartir, même courte.", "Aucune séance terminée cette semaine. Un petit mot d’encouragement et une première séance faite ensemble peuvent aider à repartir.")
    elif f >= p: mot = ("Bravo, tu as fait toutes tes séances !", "Bravo : toutes les séances prévues sont faites. Vous pouvez féliciter votre enfant.")
    elif f * 3 >= p * 2: mot = ("Très bonne semaine. Continue comme ça.", "Très bonne semaine. Vos félicitations comptent beaucoup.")
    elif f * 3 >= p: mot = ("Tu avances. La semaine prochaine, essaie une séance de plus.", "Votre enfant avance. Encouragez une séance de plus la semaine prochaine.")
    else: mot = ("Tu as commencé, c’est le plus dur. Si ton programme est trop chargé, refais-le avec moins de jours.", "Un début est là. Si le programme est trop chargé, votre enfant peut le refaire avec moins de jours.")
    return {"lundi": l.isoformat(), "dimanche": (l + J1 * 6).isoformat(), "cours": 1 if cours else 0, "conges": 1 if c else 0, "faites": f, "prevues": p, "exos": d["exos"], "temps": duree(d["minutes"]) if d["minutes"] else "", "jours": len(d["jours"]),
            "matieres": sorted(({"matiere": m, "faites": x["faites"], "prevues": max(x["prevues"], x["faites"])} for m, x in d["matieres"].items()), key=lambda x: (-x["faites"], -x["prevues"], x["matiere"])),
            "progres": [x[0] for x in pr], "progres_parent": [x[1] for x in pr], "mot": mot[0], "mot_parent": mot[1], "priorite": d["priorite"], "moyenne": d["moyenne"], "premiere": 0 if photo(u[0], l - J1 * 7) else 1}
def ecran(u, s=""):
    """L'onglet « Mon bilan » : la semaine choisie (par défaut celle en cours) et les dernières semaines."""
    l0 = lundi_de(E.maintenant().date()); W = [r[0] for r in E.sql("select lundi from edt_bilans where uid=? and lundi<? order by lundi desc limit 8", (u[0], l0.isoformat())).fetchall() if photo(u[0], datetime.date.fromisoformat(r[0]))]
    l = datetime.date.fromisoformat(s) if s in W else l0; B = semaine(u, l); H = []
    for w in [l0.isoformat()] + W: d = B if w == l.isoformat() else semaine(u, datetime.date.fromisoformat(w)) if w == l0.isoformat() else photo(u[0], datetime.date.fromisoformat(w)); H.append({"lundi": w, "faites": d["faites"], "prevues": d["prevues"]})
    return {"bilan": B, "semaines": H}
def parent(u):
    """Le dernier bilan envoyé : celui de cette semaine à partir de dimanche 18 h, sinon celui de la semaine passée."""
    n = E.maintenant(); l = lundi_de(n.date())
    if not (n.weekday() == 6 and n.hour >= HEURE): l -= J1 * 7
    if not actif(u[0]) or l != lundi_de(n.date()) and not photo(u[0], l): return None
    B = semaine(u, l); P = [r[0] for r in E.sql("select lundi from edt_bilans where uid=? and lundi<=? order by lundi desc limit 6", (u[0], l.isoformat())).fetchall()]
    H = [(w, d) for w, d in ((w, photo(u[0], datetime.date.fromisoformat(w))) for w in P if w != l.isoformat()) if d]
    return dict(B, semaines=[{"lundi": B["lundi"], "faites": B["faites"], "prevues": B["prevues"]}] + [{"lundi": w, "faites": d["faites"], "prevues": d["prevues"]} for w, d in H])
def refaire(u, jour):
    """Séances faites sans réseau et reçues plus tard : la photo d'une semaine passée est recomptée."""
    l = lundi_de(datetime.date.fromisoformat(jour)); d = photo(u[0], l)
    if d and l != lundi_de(E.maintenant().date()): N = calculer(u, l, fin_de(l), {k: d[k] for k in ("lecons", "tri", "moyenne", "moyennes")}); garder(u[0], l, dict(N, priorite=d["priorite"], final=1))

def envois(n, une_fois, notifier):
    """Appelé toutes les 20 secondes. Dimanche de 18 h à 22 h : photo de la semaine + notifications. Les autres jours : rattrape une photo manquée (serveur endormi)."""
    dim = n.weekday() == 6 and HEURE <= n.hour < 22; l = lundi_de(n.date()) if dim else lundi_de(n.date()) - J1 * 7
    if not dim and n.weekday() == 6: return
    U = E.sql("""select u.* from users u where (u.role='eleve' or exists(select 1 from edt_candidat k where k.uid=u.id)) and coalesce(u.bloque,0)=0 and (exists(select 1 from edt_creneaux c where c.uid=u.id and c.type='etude') or exists(select 1 from edt_seances s where s.uid=u.id))
        and not exists(select 1 from edt_bilans b where b.uid=u.id and b.lundi=?) order by u.id limit 200""", (l.isoformat(),)).fetchall()
    for u in U:
        d = calculer(u, l, n.replace(tzinfo=None) if dim else fin_de(l)); d["priorite"] = priorite(u, d, l); d["final"] = 0 if dim else 1
        if not d["prevues"] and not d["faites"]: d = dict(d, vide=1)
        garder(u[0], l, d)
        if not dim or not (d["prevues"] or d["faites"]) or conges(l) and not CA.fiche(u[0]) and not d["faites"]: continue
        if not une_fois("s|%s|%s" % (l, u[0])): continue
        f, p, m = d["faites"], d["prevues"], d["priorite"]; q = "%s sur %d." % (pls(f), p) if f else "Aucune séance terminée, sur %s." % ("%d prévues" % p if p > 1 else "1 prévue")
        pause = lambda i: E.en_pause(i)
        if not pause(u[0]): notifier([u[0]], "📊 Ton bilan de la semaine", q + (" La semaine prochaine, travaille surtout : %s." % m["matiere"] if m else ""), genre="bilan")
        PA = [r[0] for r in E.sql("select l.parent from liens l where l.enfant=? and l.statut='accepte'", (u[0],)).fetchall() if not pause(r[0])]
        if PA: notifier(PA, "📊 Bilan de la semaine : %s" % E.prenom(u[4], u[3]), q + (" À travailler la semaine prochaine : %s." % m["matiere"] if m else ""), genre="bilan")
