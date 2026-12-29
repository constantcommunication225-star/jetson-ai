"""A50 — Plus de crédits : cadeau d'inscription +15, packs 50/100/200/300/500/1000 crédits, nouveaux packs 3 000 / 5 000 / 10 000 F,
et l'Agent IA (pack Ultime) dès 2 000 F avec une durée qui grandit (30 / 30 / 60 / 90 jours).
Rien n'est modifié dans jetson_server.py : on remplace seulement les réglages par défaut au moment du branchement.
Si l'admin a enregistré SES propres packs ou SES propres cadeaux, ils restent tels quels."""
OLD_PACKS = [{"francs": 500, "credits": 25}, {"francs": 1000, "credits": 55}, {"francs": 2000, "credits": 120}]
NEW_PACKS = [{"francs": 500, "credits": 80}, {"francs": 1000, "credits": 160}, {"francs": 2000, "credits": 320},
             {"francs": 3000, "credits": 480}, {"francs": 5000, "credits": 800}, {"francs": 10000, "credits": 1600}]
OLD_OFFERT = {"eleve": 10, "parent": 10, "visiteur": 10, "enseignant": 25}
NEW_OFFERT = {"eleve": 25, "parent": 25, "visiteur": 25, "enseignant": 40}
SEUIL_ULTIME = 2000
JOURS = [(10000, 90), (5000, 60), (2000, 30)]      # montant payé -> jours d'Agent IA
def jours_pour(montant):
    for m, j in JOURS:
        if montant >= m: return j
    return 0
MSG = "L'Agent IA est disponible à partir du pack de 2 000 F : 30 jours pour 2 000 F ou 3 000 F, 60 jours pour 5 000 F, 90 jours pour 10 000 F.%.0s%.0s"
def installer(g):
    import time
    reglages0, sql = g["reglages_paie"], g["sql"]
    def reglages_paie():
        R = reglages0()
        if R.get("packs") == OLD_PACKS: R["packs"] = [dict(x) for x in NEW_PACKS]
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
        d = etat0(u); d["pack_ultime"] = SEUIL_ULTIME; d["ultime_jours"] = 30; return d
    g["etat_credits"] = etat_credits
def corriger_ecran(code_rep):
    code, d = code_rep
    if isinstance(d, dict) and "ultime_pack" in d: d["ultime_pack"] = SEUIL_ULTIME; d["ultime_jours"] = 30
    return code, d
