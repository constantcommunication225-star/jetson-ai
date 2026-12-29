# -*- coding: utf-8 -*-
"""Jetson AI – ajout A16 : le suivi du parent, chaque soir (3e, 2nde, 1ère et Terminale). Aucun appel à l'IA, aucun crédit.
- L'élève est invité à ajouter son parent : un message avec le code, prêt à envoyer. Le code est celui de l'application (« Mes parents »), rien n'est changé.
- Le soir, le parent lié reçoit un message : ce qui est terminé, ce qui manque. 3e et Terminale : chaque soir d'étude. 2nde et 1ère : seulement s'il manque du travail."""
import datetime
E = MC = BI = None                 # posés au branchement
CLASSES, EXAMEN = ("3e", "2nde", "1ère", "Terminale"), ("3e", "Terminale")      # pour ajouter une classe : compléter ici
TOT, TARD, FIN = 20 * 60 + 30, 22 * 60, 22 * 60 + 40      # jamais avant 20 h 30 ; au plus tard vers 22 h
ATTENTE = 20                       # minutes après la dernière séance
VITE = 10                          # une séance « terminée » en moins de 10 minutes est signalée au parent
QUAND = ("", "tous", "manque", "jamais")
TABLES = "create table if not exists edt_suivi(uid integer primary key, tard real default 0, fois integer default 0, soir text default '');"

def concerne(niveau): return (niveau or "").startswith(CLASSES)
def examen(niveau): return (niveau or "").startswith(EXAMEN)
def conges(d): return any(a <= d.isoformat() <= b for a, b in BI.CONGES)
def reglage(uid):
    r = E.sql("select tard,fois,soir from edt_suivi where uid=?", (uid,)).fetchone(); return r or (0, 0, "")

# ---------------- Côté élève : ajouter son parent ----------------
def etat(u):
    if u[1] != "eleve": return None
    if not concerne(E.niveau_de(u)): return None
    n = E.sql("select count(*) from liens where enfant=? and statut='accepte'", (u[0],)).fetchone()[0]; t, f, _ = reglage(u[0])
    return {"parents": n, "inviter": not n and not E.CA.fiche(u[0]) and f < 3 and E.time.time() - (t or 0) > 7 * 86400, "examen": examen(E.niveau_de(u))}
def plus_tard(u):
    """« Plus tard » : on repropose une semaine après, trois fois au maximum."""
    E.sql("insert into edt_suivi(uid,tard,fois) values(?,?,1) on conflict(uid) do update set tard=excluded.tard, fois=fois+1", (u[0], E.time.time()))
    return 200, {"ok": True}

# ---------------- La journée de l'élève ----------------
def journee(uid, n):
    """Les séances d'étude du jour : fait, vite (terminée trop vite), commence, manque, avenir."""
    d = n.date(); J = d.isoformat(); h = n.hour * 60 + n.minute
    S = {}
    for cr, m, deb, fin in E.sql("select creneau,matiere,debut,fin from edt_seances where uid=? and jour=? order by id", (uid, J)).fetchall():
        S.setdefault(cr or 0, []).append((m, max(1, min(180, round((fin - (deb or fin)) / 60))) if fin else 0, bool(fin)))
    minuit = datetime.datetime.combine(d, datetime.time(), datetime.timezone.utc).timestamp(); R = MC.liste(uid, d, d); L = []
    C = [] if any(x["blanc"] for x in R) else E.sql("select id,debut,fin,matiere,cree from edt_creneaux where uid=? and jour=? and type='etude'", (uid, d.weekday())).fetchall()
    for i, a, b, m, cree in C + [(x["id"], x["debut"], x["fin"], ("Examen blanc : " if x["blanc"] else "") + x["matiere"], 0) for x in R]:
        s = S.pop(i, []); f = [x for x in s if x[2]]
        if not s and minuit + E.minutes(a) * 60 < (cree or 0): continue      # ajoutée après son heure : pas un retard
        mn = max((x[1] for x in f), default=0); prevu = E.minutes(b) - E.minutes(a)
        L.append({"matiere": m, "debut": a, "fin": b, "min": mn, "etat": ("vite" if mn < VITE and prevu >= 30 else "fait") if f else "commence" if s else "manque" if E.minutes(b) <= h else "avenir"})
    for s in S.values():           # travail en plus, pas prévu dans le programme
        for m, mn, f in s:
            if f: L.append({"matiere": m, "debut": "", "fin": "", "min": mn, "etat": "fait" if mn >= VITE else "vite", "plus": 1})
    return sorted(L, key=lambda x: x["debut"] or "99")

# ---------------- Côté parent ----------------
def ce_soir(u):
    n = E.maintenant()
    return {"seances": journee(u[0], n), "conges": conges(n.date())} if concerne(E.niveau_de(u)) else None
def regler(u, c):
    q = c.get("quand")
    if q not in QUAND: return 400, {"error": "Choisis dans la liste."}
    E.sql("insert into edt_suivi(uid,soir) values(?,?) on conflict(uid) do update set soir=excluded.soir", (u[0], q)); return 200, {"ok": True}
def message(nom, L):
    """(titre, texte, il manque du travail ?)"""
    noms = lambda e: [x["matiere"] for x in L if x["etat"] == e]; F = [x for x in L if x["etat"] == "fait"]; V = [x for x in L if x["etat"] == "vite"]; M, C = noms("manque"), noms("commence")
    T = []
    if F: T.append("Terminé : %s." % ", ".join("%s (%s)" % (x["matiere"], BI.duree(x["min"])) for x in F))
    if V: T.append("Terminé très vite : %s. Demandez à voir son cahier." % ", ".join("%s (%s)" % (x["matiere"], BI.duree(x["min"])) for x in V))
    if C: T.append("Commencé, pas encore terminé : %s." % ", ".join(C))
    if M: T.append("Pas encore fait : %s." % ", ".join(M))
    if not (F or V or C): t = "⏳ %s n’a pas encore étudié aujourd’hui" % nom; T.append("Un petit mot d’encouragement peut l’aider.")
    elif M or C or V: t = "📘 %s : le travail d’aujourd’hui" % nom
    else: t = "✅ %s a fait tout son travail aujourd’hui" % nom; T.append("Un petit bravo lui fera plaisir.")
    return t, " ".join(T), bool(M or C or V)
def envois(n, une_fois, notifier):
    """Appelé toutes les 20 secondes. Une fois par soir et par enfant, 20 minutes après sa dernière séance (entre 20 h 30 et 22 h)."""
    h = n.hour * 60 + n.minute; J = n.date().isoformat()
    if not TOT <= h < FIN: return
    repos = conges(n.date())
    U = E.sql("""select u.* from users u where (u.role='eleve' or exists(select 1 from edt_candidat k where k.uid=u.id)) and coalesce(u.bloque,0)=0 and exists(select 1 from liens l where l.enfant=u.id and l.statut='accepte')
        and (exists(select 1 from edt_creneaux c where c.uid=u.id and c.type='etude' and c.jour=?) or exists(select 1 from edt_revisions r where r.uid=u.id and r.date=? and r.non=0) or exists(select 1 from edt_seances s where s.uid=u.id and s.jour=? and s.fin>0))
        and not exists(select 1 from edt_envois e where e.cle='soir|'||u.id||'|'||?) order by u.id limit 200""", (n.weekday(), J, J, J)).fetchall()
    for u in U:
        niv = E.niveau_de(u)
        if repos and not E.CA.fiche(u[0]): continue       # congés : rien pour les élèves ; un candidat libre continue
        if not concerne(niv): une_fois("soir|%s|%s" % (u[0], J)); continue
        L = journee(u[0], n)
        if h < min(TARD, max([E.minutes(x["fin"]) + ATTENTE for x in L if x["fin"] and x["etat"] not in ("fait", "vite")] + [TOT])): continue
        if not une_fois("soir|%s|%s" % (u[0], J)): continue
        L = [x for x in L if x["etat"] != "avenir"]
        if not L: continue
        t, q, manque = message(E.prenom(u[4], u[3]), L); PA = []
        for (p,) in E.sql("select parent from liens where enfant=? and statut='accepte'", (u[0],)).fetchall():
            r = reglage(p)[2] or ("tous" if examen(niv) else "manque")
            if r == "tous" or r == "manque" and manque: PA.append(p)
        if PA: notifier(PA, t, q, genre="bilan")
def retrait(g):
    """Quand l'élève retire son parent, le parent est prévenu : il ne croit pas que tout va bien parce qu'il ne reçoit plus rien."""
    f0 = g["repondre_demande"]
    def f(u, c):
        p = E.ent(c.get("parent")); lie = c.get("action") == "retirer" and E.sql("select 1 from liens where parent=? and enfant=? and statut='accepte'", (p, u[0])).fetchone(); r = f0(u, c)
        if lie and r[0] == 200 and concerne(E.niveau_de(u)): g["notifier"]([p], "%s ne partage plus son travail" % E.prenom(u[4], u[3]), "Vous ne recevrez plus ses messages ni son bilan. Parlez-en ensemble : un nouveau code suffit pour le suivre à nouveau.", genre="bilan")
        return r
    g["repondre_demande"] = f
