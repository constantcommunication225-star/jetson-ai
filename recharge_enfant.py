# -*- coding: utf-8 -*-
"""Jetson AI – ajout A23 : le parent paie pour son enfant. Aucun appel à l'IA.
- Le parent (ou le proche d'un candidat libre) choisit l'enfant, le pack, paie comme d'habitude et colle l'ID : les crédits vont sur le compte de l'ENFANT. Le paiement de l'application n'est pas changé (mêmes packs, mêmes numéros, même validation par SMS ou par l'administratrice).
- S'il a déjà payé sur son propre compte, il peut donner ces crédits. Les crédits offerts à l'inscription ne se donnent pas : sinon on créerait de faux parents pour avoir des crédits gratuits.
- Le parent est prévenu quand l'enfant n'a presque plus de crédits (une fois par semaine au maximum)."""
import threading
E = None
SEUIL = 3                          # « presque plus » : 3 crédits ou moins
VER = threading.Lock()
TABLES = "create table if not exists edt_dons(id integer primary key autoincrement, parent integer, enfant integer, pid integer default 0, credits integer, t real, dit integer default 0);\ncreate index if not exists idx_edt_dons on edt_dons(enfant, dit);"

def lien(u, i): return E.sql("select u.* from liens l join users u on u.id=l.enfant where l.parent=? and l.enfant=? and l.statut='accepte'", (u[0], E.ent(i))).fetchone()
def pl(n): return "%d crédit%s" % (n, "s" if n > 1 else "")
def donnables(uid):
    """Seulement les crédits que ce parent a payés pour lui-même et pas encore donnés, dans la limite de ce qu'il lui reste."""
    p = E.sql("select coalesce(sum(credits),0) from paiements where uid=? and statut='valide'", (uid,)).fetchone()[0]; d = E.sql("select coalesce(sum(credits),0) from edt_dons where parent=? and pid=0", (uid,)).fetchone()[0]
    return max(0, min(p - d, E.G["solde_credits"](uid)))
def ecran(u):
    g = E.G; g["traiter_attentes"](); R = g["reglages_paie"](); L = []
    for i, n, p in E.sql("select u.id,u.nom,u.prenoms from liens l join users u on u.id=l.enfant where l.parent=? and l.statut='accepte' order by u.prenoms", (u[0],)).fetchall():
        L.append({"id": i, "nom": E.prenom(p, n), "solde": g["solde_credits"](i), "ultime": g["ultime_jusqua"](i) if R["actif"] and not R.get("demo") else 0})
    H = [{"nom": E.prenom(p, n), "francs": m, "credits": c, "statut": s or "valide", "t": t, "txid": g["id_public"](x) if s == "attente" else "", "operateur": o or ""} for p, n, m, c, s, t, x, o in E.sql("select u.prenoms,u.nom,p.montant,d.credits,p.statut,d.t,p.txid,p.operateur from edt_dons d join users u on u.id=d.enfant left join paiements p on p.id=d.pid where d.parent=? order by d.id desc limit 8", (u[0],)).fetchall()]
    return 200, {"actif": bool(R["actif"]) and not R.get("demo"), "enfants": L, "packs": R["packs"], "ultime_pack": max(x["francs"] for x in R["packs"]), "ultime_jours": g["UL_JOURS"], "operateurs": [{k: x.get(k, "") for k in ("id", "nom", "numero", "titulaire", "lien")} for x in R["operateurs"] if x["numero"] or x.get("lien")], "donnables": donnables(u[0]) if R["actif"] else 0, "historique": H, "seuil": SEUIL}
def payer(u, c, ip):
    e = lien(u, c.get("enfant"))
    if not e: return 404, {"error": "Choisissez votre enfant."}
    if E.G["trop_de_tentatives"](str(u[0]), "pay", 12, 3600): return 429, {"error": "Trop d’essais. Réessayez dans une heure."}
    der = E.sql("select coalesce(max(id),0) from paiements").fetchone()[0]
    with VER:                      # le don est noté avant la validation : le bon message part même si le paiement est confirmé tout de suite
        E.EN_COURS = (u[0], e[0])
        try: code, rep = E.G["payer_credits"](e, c, ip)
        finally: E.EN_COURS = None
        p = E.sql("select id,credits,statut from paiements where uid=? and id>? order by id desc limit 1", (e[0], der)).fetchone()
        if p and not E.sql("select 1 from edt_dons where pid=?", (p[0],)).fetchone(): E.sql("insert into edt_dons(parent,enfant,pid,credits,t,dit) values(?,?,?,?,?,?)", (u[0], e[0], p[0], p[1], E.time.time(), 1 if p[2] == "valide" else 0))
    n = E.prenom(e[4], e[3])
    if code != 200: return code, rep
    return 200, {"statut": rep["statut"], "message": "Paiement confirmé : %s reçoit ses crédits." % n if rep["statut"] == "valide" else "Paiement enregistré pour %s. La vérification prend environ 5 minutes : vous recevez un message dès que les crédits sont sur son compte." % n}
def donner(u, c):
    e = lien(u, c.get("enfant")); n = E.ent(c.get("n"))
    if not e: return 404, {"error": "Choisissez votre enfant."}
    with VER:
        d = donnables(u[0])
        if not 1 <= n <= d: return 400, {"error": "Vous pouvez donner entre 1 et %s." % pl(d) if d else "Vous n’avez pas de crédits payés à donner."}
        if E.sql("update credits set solde=solde-? where uid=? and solde>=?", (n, u[0], n)).rowcount != 1: return 400, {"error": "Vous n’avez plus assez de crédits."}
        s = E.sql("select solde from credits where uid=?", (u[0],)).fetchone()[0]; pr, pe = E.prenom(e[4], e[3]), E.prenom(u[4], u[3])
        E.sql("insert into credit_ops(uid,t,delta,motif,solde) values(?,?,?,?,?)", (u[0], E.time.time(), -n, "donnés à %s" % pr[:40], s)); E.sql("insert into edt_dons(parent,enfant,pid,credits,t,dit) values(?,?,0,?,?,1)", (u[0], e[0], n, E.time.time()))
        E.G["credits_ajouter"](e[0], n, "donnés par %s" % pe[:40])
    E.G["notifier"]([e[0]], "🎁 %s t’a envoyé %s" % (pe, pl(n)), "Bon travail !", "/#chat", "info"); return 200, {"ok": True, "message": "%s a reçu %s." % (pr, pl(n))}
def brancher(g):
    """Quand un paiement fait par un parent est validé, l'application écrit « Ton paiement… » à l'enfant : on écrit plutôt qui l'a offert, et on prévient le parent."""
    n0 = g["notifier"]
    def notifier(ids, titre, texte="", *a, **k):
        if titre == "Crédits ajoutés" and len(ids) == 1:
            try:
                q = E.sql("select d.id,d.parent,d.credits from edt_dons d join paiements p on p.id=d.pid where d.enfant=? and d.dit=0 and p.statut='valide' order by d.id limit 1", (ids[0],)).fetchone(); ec = getattr(E, "EN_COURS", None)
                if not q and ec and ec[1] == ids[0]: q = (0, ec[0], 0)
                if q:
                    if q[0]: E.sql("update edt_dons set dit=1 where id=?", (q[0],))
                    P, e = (E.sql("select prenoms,nom from users where id=?", (i,)).fetchone() for i in (q[1], ids[0])); m = E.re.search(r"\+(\d+)", texte); x = pl(int(m[1])) if m else "des crédits"
                    n0([q[1]], "✅ %s a reçu %s" % (E.prenom(*e), x), "Votre paiement est validé. Merci !", genre="bilan"); titre, texte = "🎁 %s t’a offert %s" % (E.prenom(*P), x), "Tu peux continuer à travailler avec Jetson AI."
            except Exception: import traceback; traceback.print_exc()
        return n0(ids, titre, texte, *a, **k)
    g["notifier"] = notifier
def suivre(n, une_fois, notifier):
    """Paiement introuvable : le parent est prévenu. Bientôt plus de crédits : le parent est prévenu, le jour, une fois par semaine."""
    for i, par, pr, nom, m in E.sql("select d.id,d.parent,u.prenoms,u.nom,p.montant from edt_dons d join paiements p on p.id=d.pid join users u on u.id=d.enfant where d.dit=0 and p.statut='refuse'").fetchall():
        E.sql("update edt_dons set dit=1 where id=?", (i,)); notifier([par], "Paiement non trouvé pour %s" % E.prenom(pr, nom), "Votre paiement de %d F n’a pas été retrouvé. Vérifiez l’ID dans le SMS de confirmation, puis recommencez." % m, genre="bilan")
    if not 8 <= n.hour < 20: return
    R = E.G["reglages_paie"]()
    if not R["actif"] or R.get("demo") or not any(x["numero"] or x.get("lien") for x in R["operateurs"]): return
    for i, pr, nom, s in E.sql("select u.id,u.prenoms,u.nom,c.solde from credits c join users u on u.id=c.uid where c.solde<=? and coalesce(u.bloque,0)=0 and exists(select 1 from liens l where l.enfant=u.id and l.statut='accepte')", (SEUIL,)).fetchall():
        if not une_fois("cred|%s|%s" % (i, "%d-%02d" % n.isocalendar()[:2])): continue
        P = [r[0] for r in E.sql("select parent from liens where enfant=? and statut='accepte'", (i,)).fetchall()]; pr = E.prenom(pr, nom)
        notifier(P, "🪙 %s n’a %s" % (pr, "plus de crédits" if not s else "plus que " + pl(s)), "Sans crédits, il n’y a plus d’explications ni de corrections. Vous pouvez recharger son compte depuis le vôtre : « Recharger mon enfant ».", genre="bilan")
