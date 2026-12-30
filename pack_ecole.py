# -*- coding: utf-8 -*-
"""Jetson AI – ajout A30 : le « pack école ». Aucun appel à l'IA.
Un directeur, une église, une association ou un enseignant paie UNE fois pour toute une classe : les crédits vont dans la réserve de la classe.
Les élèves rejoignent avec un code. Chaque jour, un élève qui n'a presque plus de crédits est remis à flot par la réserve, dans la limite d'un plafond par mois.
Celui qui paie voit les prénoms, les jours de travail et le nombre de questions (jamais le contenu) et reçoit un bilan chaque mois."""
import secrets, threading, time
E = None
RESPONSABLES = ("parent", "enseignant", "visiteur")      # ceux qui peuvent créer une classe et payer
ELEVES = ("eleve", "visiteur")                            # ceux qui peuvent la rejoindre
SEUIL, PALIER = 3, 6          # un élève qui a moins de 3 crédits est remis à flot avec 6 crédits au maximum, une fois par jour
PLAFONDS = (20, 40, 80)       # plafond par élève et par mois, au choix de celui qui paie
PLAFOND = 40
MAX_CLASSES, MAX_ELEVES = 5, 100
ACTIF_JOURS = 14              # un élève qui n'a rien fait depuis 14 jours ne reçoit rien (la réserve reste pour ceux qui travaillent)
LETTRES = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
VER = threading.Lock()
EN_COURS = None
TABLES = """create table if not exists edt_ecoles(id integer primary key autoincrement, resp integer, nom text, code text unique, reserve integer default 0, plafond integer default 40, t real);
create index if not exists idx_edt_ecoles on edt_ecoles(resp);
create table if not exists edt_ecole_eleves(uid integer primary key, ecole integer, t real, recu_mois integer default 0, mois text default '', jour text default '');
create index if not exists idx_edt_ecole_eleves on edt_ecole_eleves(ecole);
create table if not exists edt_ecole_ops(id integer primary key autoincrement, ecole integer, t real, delta integer, uid integer default 0);
create index if not exists idx_edt_ecole_ops on edt_ecole_ops(ecole, t);
create table if not exists edt_ecole_paie(pid integer primary key, ecole integer, resp integer, mis integer default 0);"""

def pl(n): return "%d crédit%s" % (n, "s" if n > 1 else "")
def actif():
    R = E.G["reglages_paie"](); return bool(R["actif"]) and not R.get("demo")
def prenom(uid):
    r = E.sql("select prenoms,nom from users where id=?", (uid,)).fetchone(); return E.prenom(*r) if r else "Élève"
def nouveau_code():
    while True:
        c = "".join(secrets.choice(LETTRES) for _ in range(6))
        if not E.sql("select 1 from edt_ecoles where code=?", (c,)).fetchone(): return c
def classe_de(uid, ecole):
    return E.sql("select id,nom,code,reserve,plafond from edt_ecoles where id=? and resp=?", (E.ent(ecole), uid)).fetchone()
def mois_de(t):
    g = time.gmtime(t); return "%04d-%02d" % (g.tm_year, g.tm_mon)
def debut_mois(m):    # « 2027-03 » -> (début, fin) en secondes
    a, b = int(m[:4]), int(m[5:7]); n = (a + (b == 12), 1 if b == 12 else b + 1)
    import calendar; return calendar.timegm((a, b, 1, 0, 0, 0)), calendar.timegm((n[0], n[1], 1, 0, 0, 0))
def travail(uid, m):
    """(jours de travail, questions) d'un élève pendant le mois m : on ne regarde jamais ce qu'il a demandé."""
    r = E.sql("select count(*),coalesce(sum(n),0) from usage where uid=? and jour like ? and n>0", (uid, m + "%")).fetchone(); return r[0], r[1]

def versement(ecole, n, uid=0):
    E.sql("update edt_ecoles set reserve=reserve+? where id=?", (n, ecole)); E.sql("insert into edt_ecole_ops(ecole,t,delta,uid) values(?,?,?,?)", (ecole, time.time(), n, uid))

def transferer():
    """Les paiements validés (même confirmés à la main par l'administratrice) passent du compte du payeur vers la réserve de la classe, une seule fois."""
    for pid, ec, rp, cr in E.sql("select e.pid,e.ecole,e.resp,p.credits from edt_ecole_paie e join paiements p on p.id=e.pid where e.mis=0 and p.statut='valide'").fetchall():
        with VER:
            if E.sql("update edt_ecole_paie set mis=1 where pid=? and mis=0", (pid,)).rowcount != 1: continue
            if not E.sql("select 1 from edt_ecoles where id=?", (ec,)).fetchone(): continue
            s = E.sql("select solde from credits where uid=?", (rp,)).fetchone(); n = min(cr, s[0] if s else 0)
            if n <= 0: continue
            E.G["credits_ajouter"](rp, -n, "pack école"); versement(ec, n, rp)

def payer(u, c, ip):
    if not actif(): return 400, {"error": "Les crédits ne sont pas encore activés."}
    k = classe_de(u[0], c.get("ecole"))
    if not k: return 404, {"error": "Choisissez votre classe."}
    der = E.sql("select coalesce(max(id),0) from paiements").fetchone()[0]
    global EN_COURS
    with VER:
        EN_COURS = (u[0], k[0])
        try: code, rep = E.G["payer_credits"](u, c, ip)
        finally: EN_COURS = None
        p = E.sql("select id from paiements where uid=? and id>? order by id desc limit 1", (u[0], der)).fetchone()
        if p: E.sql("insert or ignore into edt_ecole_paie(pid,ecole,resp) values(?,?,?)", (p[0], k[0], u[0]))
    if code != 200: return code, rep
    transferer()
    return 200, {"statut": rep["statut"], "message": "Paiement confirmé : les crédits sont dans la réserve de « %s »." % k[1] if rep["statut"] == "valide" else "Paiement enregistré. La vérification prend environ 5 minutes : les crédits arrivent dans la réserve de « %s » et vous recevez un message." % k[1]}

def repartir(ecole=None, nouveau=0):
    """Remet à flot les élèves qui n'ont presque plus de crédits. nouveau = élève qui vient d'arriver : lui seul, tout de suite."""
    now = time.time(); auj = time.strftime("%Y-%m-%d", time.gmtime(now)); m = mois_de(now); lim = time.strftime("%Y-%m-%d", time.gmtime(now - ACTIF_JOURS * 86400))
    q, a = "select id,nom,plafond from edt_ecoles where reserve>0", []
    if ecole: q += " and id=?"; a.append(ecole)
    for ec, nom, plaf in E.sql(q, a).fetchall():
        for uid, rm, mo, jr, t in E.sql("select uid,recu_mois,mois,jour,t from edt_ecole_eleves where ecole=? order by recu_mois, uid", (ec,)).fetchall():
            if nouveau and uid != nouveau: continue
            if mo != m: rm = 0
            if jr == auj or rm >= plaf: continue
            b = E.sql("select coalesce(bloque,0) from users where id=?", (uid,)).fetchone()
            if not b or b[0]: continue
            if not nouveau and now - t > ACTIF_JOURS * 86400 and not (E.sql("select max(jour) from usage where uid=?", (uid,)).fetchone()[0] or "") >= lim: continue
            if E.G["solde_credits"](uid) >= SEUIL: continue
            with VER:      # on relit tout ici : deux vérifications en même temps ne donnent pas deux fois
                x = E.sql("select recu_mois,mois,jour from edt_ecole_eleves where uid=? and ecole=?", (uid, ec)).fetchone()
                if not x: continue
                rm = x[0] if x[1] == m else 0
                if x[2] == auj or rm >= plaf or E.G["solde_credits"](uid) >= SEUIL: continue
                r = E.sql("select reserve from edt_ecoles where id=?", (ec,)).fetchone(); g = min(PALIER, plaf - rm, r[0] if r else 0)
                if g < 1 or E.sql("update edt_ecoles set reserve=reserve-? where id=? and reserve>=?", (g, ec, g)).rowcount != 1: continue
                E.sql("update edt_ecole_eleves set recu_mois=?, mois=?, jour=? where uid=?", (rm + g, m, auj, uid)); E.sql("insert into edt_ecole_ops(ecole,t,delta,uid) values(?,?,?,?)", (ec, now, -g, uid))
                E.G["credits_ajouter"](uid, g, "classe « %s »" % nom[:40])
            E.G["notifier"]([uid], "🏫 Ta classe t’a ajouté %s" % pl(g), "« %s » t’aide à continuer de travailler avec Jetson AI." % nom, "/#chat", "info")

def rejoindre(u, c):
    if u[1] not in ELEVES or not actif(): return 400, {"error": "Les classes ne sont pas disponibles."}
    if E.G["trop_de_tentatives"](str(u[0]), "ecole", 10, 3600): return 429, {"error": "Trop d’essais. Réessaie dans une heure."}
    code = "".join(x for x in str(c.get("code", "")).upper() if x in LETTRES)[:6]
    k = E.sql("select e.id,e.nom,e.resp from edt_ecoles e join users r on r.id=e.resp where e.code=? and coalesce(r.bloque,0)=0", (code,)).fetchone()
    if not k: return 404, {"error": "Ce code n’existe pas. Vérifie-le avec la personne qui l’a donné."}
    if k[2] == u[0]: return 400, {"error": "C’est le code de ta propre classe."}
    m = E.sql("select ecole from edt_ecole_eleves where uid=?", (u[0],)).fetchone()
    if m: return 400, {"error": "Tu es déjà dans cette classe." if m[0] == k[0] else "Tu es déjà dans une classe. Quitte-la d’abord."}
    with VER:
        if E.sql("select count(*) from edt_ecole_eleves where ecole=?", (k[0],)).fetchone()[0] >= MAX_ELEVES: return 400, {"error": "Cette classe est complète."}
        E.sql("insert or ignore into edt_ecole_eleves(uid,ecole,t) values(?,?,?)", (u[0], k[0], time.time()))
    E.G["notifier"]([k[2]], "🏫 %s a rejoint « %s »" % (prenom(u[0]), k[1]), "Il fait maintenant partie de votre classe.", "/#chat", "info")
    repartir(k[0], u[0])
    return 200, {"ok": True, "message": "Tu fais partie de « %s ». Ta classe t’ajoute des crédits quand il t’en reste peu. Celui qui la gère voit ton prénom, tes jours de travail et ton nombre de questions, jamais ce que tu demandes." % k[1]}

def agir(u, c, ip=""):
    a = str(c.get("a", ""))
    if a == "payer": return payer(u, c, ip)
    if a == "rejoindre": return rejoindre(u, c)
    if a == "quitter":
        E.sql("delete from edt_ecole_eleves where uid=?", (u[0],)); return 200, {"ok": True, "message": "Tu as quitté ta classe."}
    if u[1] not in RESPONSABLES: return 403, {"error": "Réservé aux personnes qui gèrent une classe."}
    if a == "creer":
        nom = " ".join(str(c.get("nom", "")).split())[:60]
        if len(nom) < 3: return 400, {"error": "Donnez un nom à la classe (par exemple « 3e A, Collège Les Palmiers »)."}
        if E.sql("select count(*) from edt_ecoles where resp=?", (u[0],)).fetchone()[0] >= MAX_CLASSES: return 400, {"error": "Vous avez déjà %d classes." % MAX_CLASSES}
        E.sql("insert into edt_ecoles(resp,nom,code,plafond,t) values(?,?,?,?,?)", (u[0], nom, nouveau_code(), PLAFOND, time.time())); return 200, {"ok": True, "message": "La classe « %s » est créée. Donnez le code aux élèves, puis ajoutez des crédits." % nom}
    k = classe_de(u[0], c.get("ecole"))
    if not k: return 404, {"error": "Choisissez votre classe."}
    if a == "code":
        E.sql("update edt_ecoles set code=? where id=?", (nouveau_code(), k[0])); return 200, {"ok": True, "message": "Nouveau code créé. L’ancien ne marche plus (les élèves déjà dans la classe y restent)."}
    if a == "plafond":
        n = E.ent(c.get("n"))
        if n not in PLAFONDS: return 400, {"error": "Choix invalide."}
        E.sql("update edt_ecoles set plafond=? where id=?", (n, k[0])); return 200, {"ok": True, "message": "Chaque élève recevra au plus %s par mois." % pl(n)}
    if a == "retirer":
        uid = E.ent(c.get("uid"))
        if E.sql("delete from edt_ecole_eleves where uid=? and ecole=?", (uid, k[0])).rowcount != 1: return 404, {"error": "Cet élève n’est plus dans la classe."}
        E.G["notifier"]([uid], "Tu n’es plus dans la classe « %s »" % k[1], "Tes crédits restent à toi.", "/#chat", "info"); return 200, {"ok": True, "message": "Élève retiré. Ses crédits restent les siens."}
    return 400, {"error": "Action inconnue."}

def bilan_classe(k, m):
    d, f = debut_mois(m); L = []; q = tj = 0
    for uid, rm, mo in E.sql("select uid,recu_mois,mois from edt_ecole_eleves where ecole=?", (k[0],)).fetchall():
        j, n = travail(uid, m); q += n; tj += 1 if j else 0
        L.append({"uid": uid, "nom": prenom(uid), "jours": j, "questions": n, "recu": rm if mo == m else 0})
    L.sort(key=lambda x: (-x["jours"], x["nom"]))
    ap = E.sql("select coalesce(sum(delta),0) from edt_ecole_ops where ecole=? and delta>0 and t>=? and t<?", (k[0], d, f)).fetchone()[0]; di = -E.sql("select coalesce(sum(delta),0) from edt_ecole_ops where ecole=? and delta<0 and t>=? and t<?", (k[0], d, f)).fetchone()[0]
    return {"mois": m, "libelle": "%s %s" % (MOIS[int(m[5:7]) - 1], m[:4]), "eleves": L, "ont_travaille": tj, "questions": q, "apports": ap, "distribues": di}

def ecran(u):
    if not actif(): return 200, {"actif": False}
    transferer(); now = time.time(); m = mois_de(now); R = E.G["reglages_paie"]()
    r = {"actif": True, "peut_gerer": u[1] in RESPONSABLES, "peut_rejoindre": u[1] in ELEVES, "seuil": SEUIL, "palier": PALIER, "plafonds": list(PLAFONDS), "max_classes": MAX_CLASSES,
         "packs": R["packs"], "operateurs": [{k: x.get(k, "") for k in ("id", "nom", "numero", "titulaire", "lien")} for x in R["operateurs"] if x["numero"] or x.get("lien")], "classes": [], "membre": None}
    q = E.sql("select e.id,e.nom,e.plafond,x.recu_mois,x.mois from edt_ecole_eleves x join edt_ecoles e on e.id=x.ecole where x.uid=?", (u[0],)).fetchone()
    if q: r["membre"] = {"nom": q[1], "recu": q[3] if q[4] == m else 0, "plafond": q[2], "solde": E.G["solde_credits"](u[0])}
    if r["peut_gerer"]:
        for k in E.sql("select id,nom,code,reserve,plafond from edt_ecoles where resp=? order by id", (u[0],)).fetchall():
            b = bilan_classe(k, m); att = E.sql("select count(*) from edt_ecole_paie e join paiements p on p.id=e.pid where e.ecole=? and e.mis=0 and p.statut='attente'", (k[0],)).fetchone()[0]
            r["classes"].append({"id": k[0], "nom": k[1], "code": k[2], "reserve": k[3], "plafond": k[4], "attente": att, "bilan": b})
    return 200, r

def envois(n, une_fois, notifier):
    """Bilan le 1er de chaque mois pour celui qui paie ; alerte, une fois par semaine, quand la réserve est presque vide."""
    transferer(); repartir()
    if not 8 <= n.hour < 20: return
    prec = (n - __import__("datetime").timedelta(days=1)).strftime("%Y-%m") if n.day == 1 else ""
    for i, resp, nom, res in E.sql("select e.id,e.resp,e.nom,e.reserve from edt_ecoles e join users u on u.id=e.resp where coalesce(u.bloque,0)=0").fetchall():
        nb = E.sql("select count(*) from edt_ecole_eleves where ecole=?", (i,)).fetchone()[0]
        if prec and nb and une_fois("ecb|%s|%s" % (i, prec)):
            b = bilan_classe((i, nom), prec)
            notifier([resp], "🏫 Bilan de %s : %s" % (b["libelle"], nom), "%d élève%s sur %d ont travaillé, %d questions posées. La classe a distribué %s. Il reste %s dans la réserve." % (b["ont_travaille"], "s" if b["ont_travaille"] > 1 else "", nb, b["questions"], pl(b["distribues"]), pl(res)), "/#chat", "bilan")
        if nb and res <= max(6, nb) and une_fois("ecr|%s|%s" % (i, "%d-%02d" % n.isocalendar()[:2])):
            notifier([resp], "🏫 La réserve de « %s » est presque vide" % nom, "Il reste %s pour %d élève%s. Ajoutez des crédits depuis « Pack école »." % (pl(res), nb, "s" if nb > 1 else ""), "/#chat", "bilan")

def brancher(g):
    """Quand un paiement de pack école est validé, le message dit où vont les crédits (au lieu de « crédits ajoutés sur ton compte »)."""
    n0 = g["notifier"]
    def notifier(ids, titre, texte="", *a, **k):
        if titre == "Crédits ajoutés" and len(ids) == 1:
            try:
                q = EN_COURS if EN_COURS and EN_COURS[0] == ids[0] else None
                if q: nom = E.sql("select nom from edt_ecoles where id=?", (q[1],)).fetchone()
                else: nom = E.sql("select c.nom from edt_ecole_paie e join paiements p on p.id=e.pid join edt_ecoles c on c.id=e.ecole where e.resp=? and e.mis=0 and p.statut='valide' order by e.pid limit 1", (ids[0],)).fetchone()
                if nom: titre, texte = "✅ Pack école validé", "Les crédits sont dans la réserve de « %s »." % nom[0]
            except Exception: import traceback; traceback.print_exc()
        return n0(ids, titre, texte, *a, **k)
    g["notifier"] = notifier

def supprimer(uid):
    E.sql("delete from edt_ecole_eleves where uid=?", (uid,))
    for (i,) in E.sql("select id from edt_ecoles where resp=?", (uid,)).fetchall():
        E.sql("delete from edt_ecole_eleves where ecole=?", (i,)); E.sql("delete from edt_ecole_ops where ecole=?", (i,))
    E.sql("delete from edt_ecoles where resp=?", (uid,)); E.sql("delete from edt_ecole_paie where resp=?", (uid,))
