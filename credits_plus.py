"""A50 — Plus de crédits : cadeau d'inscription +15, packs 50/100/200/300/500/1000 crédits, nouveaux packs 3 000 / 5 000 / 10 000 F,
et l'Agent IA (pack Ultime) dès 2 000 F avec une durée qui grandit (30 / 30 / 60 / 90 jours).
Rien n'est modifié dans jetson_server.py : on remplace seulement les réglages par défaut au moment du branchement.
Si l'admin a enregistré SES propres packs ou SES propres cadeaux, ils restent tels quels."""
OLD_PACKS = [{"francs": 500, "credits": 25}, {"francs": 1000, "credits": 55}, {"francs": 2000, "credits": 120}]
NEW_PACKS = [{"francs": 500, "credits": 80}, {"francs": 1000, "credits": 160}, {"francs": 2000, "credits": 320},
             {"francs": 3000, "credits": 480}, {"francs": 4000, "credits": 640}, {"francs": 5000, "credits": 800}, {"francs": 10000, "credits": 1600}]
# V70 : les noms des packs. Pour changer un nom : le changer ici seulement (élève, parent, pack école et administration suivent).
NOMS = {500: ("🌱", "Découverte"), 1000: ("📘", "Essentiel"), 2000: ("🏆", "Ultime"), 3000: ("⭐", "Excellence"), 4000: ("💎", "Élite"), 5000: ("🥇", "Champion"), 10000: ("👑", "Major")}
COUPE = [x for x in NEW_PACKS if x["francs"] in (500, 1000, 2000, 3000, 5000)]      # enregistré depuis l'ancienne page d'administration, qui n'avait que 5 lignes
OLD_OFFERT = {"eleve": 10, "parent": 10, "visiteur": 10, "enseignant": 25}
NEW_OFFERT = {"eleve": 25, "parent": 25, "visiteur": 25, "enseignant": 40}
SEUIL_ULTIME = 2000
JOURS = [(10000, 90), (5000, 60), (2000, 30)]      # montant payé -> jours d'Agent IA
def jours_pour(montant):
    for m, j in JOURS:
        if montant >= m: return j
    return 0
CHRONO = 300      # V71 : secondes du chrono montré après un paiement (5 minutes), le temps que l'administratrice confirme
def chrono(d):
    """Ajoute l'heure du serveur, la durée du chrono et le numéro WhatsApp à prévenir."""
    import time, emploi_du_temps as E
    d["maintenant"], d["delai"], d["aide"] = time.time(), CHRONO, E.numero_aide(); return d
MSG = "L'Agent IA est disponible à partir du pack Ultime (2 000 F) : 30 jours avec Ultime, Excellence ou Élite, 60 jours avec Champion, 90 jours avec Major.%.0s%.0s"
def habiller(packs):
    """Chaque pack avec son nom, son dessin et ses jours d'Agent IA."""
    return [dict(francs=x["francs"], credits=x["credits"], ico=NOMS.get(x["francs"], ("", ""))[0], nom=NOMS.get(x["francs"], ("", ""))[1], jours=jours_pour(x["francs"])) for x in packs]
def installer(g):
    import time
    reglages0, sql = g["reglages_paie"], g["sql"]
    def reglages_paie():
        R = reglages0()
        brut = [{"francs": x["francs"], "credits": x["credits"]} for x in R.get("packs") or []]
        R["packs"] = habiller(NEW_PACKS if brut in (OLD_PACKS, COUPE) else brut)
        if R.get("offert") == OLD_OFFERT: R["offert"] = dict(NEW_OFFERT)
        return R
    g["reglages_paie"] = reglages_paie
    def ultime_jusqua(uid):
        try:
            fin = 0; r = sql("select jusqua from ultime where uid=?", (uid,)).fetchone()
            if r: fin = max(fin, r[0] or 0)
            for t, m in sql("select t, montant from paiements where uid=? and statut='valide' and montant>=?", (uid, SEUIL_ULTIME)).fetchall():
                fin = max(fin, t + jours_pour(m) * 86400)
            return fin if fin > time.time() else 0
        except Exception: return 0
    g["ultime_jusqua"] = ultime_jusqua
    g["MSG_ULTIME"] = MSG
    etat0 = g["etat_credits"]
    def etat_credits(u):
        d = etat0(u); d["pack_ultime"] = SEUIL_ULTIME; d["ultime_jours"] = 30; return chrono(d)
    g["etat_credits"] = etat_credits
def corriger_ecran(code_rep):
    code, d = code_rep
    if isinstance(d, dict) and "ultime_pack" in d: d["ultime_pack"] = SEUIL_ULTIME; d["ultime_jours"] = 30; chrono(d)
    return code, d
