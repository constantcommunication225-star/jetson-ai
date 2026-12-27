# -*- coding: utf-8 -*-
"""Jetson AI – ajout A29 : « Invite un ami ». Aucun appel à l'IA.
L'élève envoie son lien. Son ami s'inscrit et travaille 3 jours différents : les deux reçoivent des crédits.
Contre les faux comptes : le compte doit être neuf, l'inscription faite sur un autre téléphone, et le travail doit être réel."""
import secrets, threading, time
E = None
CADEAU = 5                 # crédits pour chacun des deux
JOURS = 3                  # jours de travail différents demandés à l'ami
QUESTIONS, MINUTES = 3, 15 # un jour compte avec 3 questions posées à Jetson AI, ou une séance d'étude de 15 minutes
DELAI = 30                 # l'ami a 30 jours pour faire ses 3 jours
MAXI = 10                  # amis récompensés par élève et par mois
NEUF = 7                   # un compte peut être relié à une invitation pendant ses 7 premiers jours
ROLES = ("eleve", "visiteur")
LETTRES = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
VER = threading.Lock()
TABLES = """create table if not exists edt_ami_codes(uid integer primary key, code text unique);
create table if not exists edt_amis(ami integer primary key, par integer, t real, statut text default 'encours', paye real default 0, recu integer default 0);
create index if not exists idx_edt_amis on edt_amis(par, statut);"""

def pl(n): return "%d crédit%s" % (n, "s" if n > 1 else "")
def actif():
    R = E.G["reglages_paie"](); return bool(R["actif"]) and not R.get("demo") and CADEAU > 0
def code_de(uid):
    r = E.sql("select code from edt_ami_codes where uid=?", (uid,)).fetchone()
    while not r:
        E.sql("insert or ignore into edt_ami_codes(uid,code) values(?,?)", (uid, "".join(secrets.choice(LETTRES) for _ in range(6)))); r = E.sql("select code from edt_ami_codes where uid=?", (uid,)).fetchone()
    return r[0]
def age(uid): return E.sql("select (julianday('now')-julianday(cree)) from users where id=?", (uid,)).fetchone()[0] or 0
def meme_telephone(a, b): return bool(E.sql("select 1 from edt_appareils x join edt_appareils y on y.h=x.h where x.uid=? and y.uid=?", (a, b)).fetchone())
def jours(uid, t):
    """Nombre de jours différents où l'ami a vraiment travaillé, depuis l'invitation."""
    d = time.strftime("%Y-%m-%d", time.gmtime(t))
    return E.sql("select count(*) from (select jour from usage where uid=? and jour>=? and n>=? union select jour from edt_seances where uid=? and jour>=? and fin-debut>=?)", (uid, d, QUESTIONS, uid, d, MINUTES * 60)).fetchone()[0]
def prenom(uid):
    r = E.sql("select prenoms,nom from users where id=?", (uid,)).fetchone(); return E.prenom(*r) if r else "Ton ami"

def lier(u, c, biscuit=""):
    """Le nouvel élève est relié à celui qui l'a invité."""
    if u[1] not in ROLES or not actif(): return 400, {"error": "Les invitations ne sont pas disponibles."}
    if E.G["trop_de_tentatives"](str(u[0]), "ami", 10, 3600): return 429, {"error": "Trop d’essais. Réessaie dans une heure."}
    code = "".join(x for x in str(c.get("code", "")).upper() if x in LETTRES)[:6]
    r = E.sql("select a.uid from edt_ami_codes a join users u on u.id=a.uid where a.code=? and coalesce(u.bloque,0)=0", (code,)).fetchone()
    if not r: return 404, {"error": "Ce code n’existe pas. Vérifie-le avec ton ami."}
    if r[0] == u[0]: return 400, {"error": "C’est ton propre code. Envoie-le à un ami."}
    if E.sql("select 1 from edt_amis where ami=?", (u[0],)).fetchone(): return 400, {"error": "Tu as déjà été invité par quelqu’un."}
    if age(u[0]) > NEUF: return 400, {"error": "Le code d’un ami se met dans les %d jours après l’inscription." % NEUF}
    if E.sql("select 1 from edt_amis where ami=? and par=?", (r[0], u[0])).fetchone(): return 400, {"error": "C’est toi qui as invité cet ami."}
    if meme_telephone(u[0], r[0]): return 400, {"error": "Ton compte et celui de ton ami sont sur le même téléphone : l’invitation ne compte pas."}
    if E.sql("insert or ignore into edt_amis(ami,par,t) values(?,?,?)", (u[0], r[0], time.time())).rowcount != 1: return 400, {"error": "Tu as déjà été invité par quelqu’un."}
    E.G["notifier"]([r[0]], "👋 %s s’est inscrit avec ton lien" % prenom(u[0]), "Encore %d jours de travail et vous recevez %s chacun. Encourage-le !" % (JOURS, pl(CADEAU)), "/#chat", "info")
    return 200, {"ok": True, "message": "%s t’a invité. Travaille %d jours et vous recevez %s chacun." % (prenom(r[0]), JOURS, pl(CADEAU))}

def verifier(par=None, ami=None):
    """Récompense les invitations terminées. Une seule fois par ami, même si deux vérifications tombent en même temps."""
    if not actif(): return
    q, a = "select ami,par,t from edt_amis where statut='encours'", []
    if par: q += " and par=?"; a.append(par)
    if ami: q += " and ami=?"; a.append(ami)
    for i, p, t in E.sql(q, a).fetchall():
        fait = jours(i, t) >= JOURS
        if not fait:
            if time.time() - t > DELAI * 86400: E.sql("update edt_amis set statut='fini' where ami=? and statut='encours'", (i,))
            continue
        b = {r[0]: r[1] for r in E.sql("select id,coalesce(bloque,0) from users where id in (?,?)", (i, p)).fetchall()}
        if b.get(i) or b.get(p): continue
        if meme_telephone(i, p): E.sql("update edt_amis set statut='meme' where ami=? and statut='encours'", (i,)); continue
        with VER:
            plein = p not in b or E.sql("select count(*) from edt_amis where par=? and recu>0 and paye>?", (p, time.time() - 30 * 86400)).fetchone()[0] >= MAXI
            if E.sql("update edt_amis set statut='paye', paye=?, recu=? where ami=? and statut='encours'", (time.time(), 0 if plein else CADEAU, i)).rowcount != 1: continue
            E.G["credits_ajouter"](i, CADEAU, "invitation d'un ami")
            if not plein: E.G["credits_ajouter"](p, CADEAU, "ami invité")
        E.G["notifier"]([i], "🎁 Tu as gagné %s" % pl(CADEAU), "Bravo pour tes %d jours de travail ! À toi d’inviter un ami." % JOURS, "/#chat", "info")
        if not plein: E.G["notifier"]([p], "🎁 Tu as gagné %s" % pl(CADEAU), "%s a travaillé %d jours. Merci de l’avoir invité !" % (prenom(i), JOURS), "/#chat", "info")

def ecran(u):
    if u[1] not in ROLES: return 403, {"error": "Réservé aux élèves."}
    if not actif(): return 200, {"actif": False}
    verifier(par=u[0]); verifier(ami=u[0]); L = []
    for i, t, s, n in E.sql("select ami,t,statut,recu from edt_amis where par=? order by t desc limit 30", (u[0],)).fetchall():
        L.append({"nom": prenom(i) if i > 0 else "Ami", "jours": min(JOURS, jours(i, t)), "statut": s, "recu": n, "reste": max(0, int(DELAI - (time.time() - t) / 86400))})
    m = E.sql("select par,t,statut from edt_amis where ami=?", (u[0],)).fetchone()
    return 200, {"actif": True, "code": code_de(u[0]), "cadeau": CADEAU, "jours": JOURS, "questions": QUESTIONS, "minutes": MINUTES, "delai": DELAI, "maxi": MAXI, "amis": L, "gagne": E.sql("select coalesce(sum(recu),0) from edt_amis where par=?", (u[0],)).fetchone()[0],
                 "invite": {"nom": prenom(m[0]), "jours": min(JOURS, jours(u[0], m[1])), "statut": m[2]} if m else None, "peut_lier": not m and age(u[0]) <= NEUF}
def supprimer(uid): E.sql("delete from edt_ami_codes where uid=?", (uid,)); E.sql("delete from edt_amis where ami=? and statut!='paye'", (uid,)); E.sql("update edt_amis set ami=-ami where ami=?", (uid,)); E.sql("delete from edt_amis where par=? and statut!='encours'", (uid,))
