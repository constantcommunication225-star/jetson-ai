# -*- coding: utf-8 -*-
"""Jetson AI – ajouts A14 (chrono d'étude, côté serveur) et A15 (mon objectif BAC ou BEPC). Aucun appel à l'IA, aucun crédit.
A15 : les jours qui restent, les leçons finies et celles qui restent, et combien en finir par semaine pour être prêt à temps.
- « À temps » = toutes les leçons finies 3 semaines avant les épreuves écrites (ces 3 semaines servent à réviser), et avant la fin des cours.
- Les semaines de congés ne comptent pas.
- Une leçon n'est « finie » que si l'élève (ou son professeur) l'a dit. Jetson AI n'avance jamais à sa place.
A14 : le chrono tourne dans le téléphone. Le serveur envoie seulement une notification si le téléphone est en veille au moment de sonner."""
import datetime, json, math
E = MC = MN = MP = BI = CA = None       # posés au branchement
# À compléter chaque année (premier jour des épreuves écrites, dernier jour de cours, rentrée). Dates de la DECO et du ministère.
EXAMENS = {2026: {"BAC": "2027-06-14", "BEPC": "2027-07-05"}}
ANNEE = {2026: ("2026-09-14", "2027-06-11")}
REVISER = 21                        # jours gardés pour réviser
# La liste des leçons de ces matières n'est pas complète dans Jetson AI : l'élève donne lui-même le nombre. À enlever d'ici quand les cours seront ajoutés dans programme_lecons.json.
INCOMPLET = {"3e": ("Physique-Chimie", "Allemand"), "Terminale": ("Physique-Chimie", "SVT", "Philosophie", "Anglais", "Espagnol", "Allemand")}
JALONS = (100, 50, 30)
MAXI = 8                            # au-delà de 8 leçons par semaine, on ne promet pas de tout finir
TABLES = """create table if not exists edt_objectif(uid integer primary key, data text);
create table if not exists edt_chrono(uid integer primary key, prochain real, data text);"""
J1 = datetime.timedelta(days=1)
def jour(s): return datetime.date.fromisoformat(s)
def reglage(uid):
    r = E.sql("select data from edt_objectif where uid=?", (uid,)).fetchone()
    try: return json.loads(r[0]) if r else {}
    except Exception: return {}
def garder(uid, d): E.sql("insert or replace into edt_objectif(uid,data) values(?,?)", (uid, json.dumps(d, ensure_ascii=False)))
def examen(u): return {"3e": "BEPC", "Terminale": "BAC"}.get(E.niveau_de(u), "")
def ouvres(a, b, libre=False):
    """Jours de classe (du lundi au vendredi, hors congés) de a inclus à b inclus."""
    n = 0
    while a <= b:
        s = a.isoformat()
        if a.weekday() < 5 and (libre or not any(x <= s <= y for x, y in BI.CONGES)): n += 1
        a += J1
    return n
def cadre(u, auj):
    F = CA.fiche(u[0])
    if F:                               # A18 : candidat libre, sans rentrée ni congés, avec sa propre session
        a = F["session"] - 1; d, off = CA.date_de(F); R = reglage(u[0]); return a, F["examen"], R, d if off else "", d, jour(F["debut"]), jour(d) - J1 * REVISER
    a = MN.annee_de(auj); X = examen(u); R = reglage(u[0]); off = EXAMENS.get(a, {}).get(X, ""); d = R.get("date") if R.get("an") == a else ""
    deb, fin = ANNEE.get(a, ("%d-09-14" % a, "%d-06-11" % (a + 1))); d = d or off
    return a, X, R, off, d, jour(deb), (min(jour(d) - J1 * REVISER, jour(fin)) if d else None)
def matieres(u):
    """Matières de l'épreuve écrite ; une 2e langue seulement si l'élève l'étudie."""
    vues = {x["matiere"] for x in E.creneaux(u[0])} | MN.notees(u) | ({r[0] for r in E.sql("select matiere from edt_marque where uid=?", (u[0],)).fetchall()} if not CA.fiche(u[0]) else set())
    return [m for m in E.matieres_de(u) if m in MC.epreuves(u) and (m not in ("Espagnol", "Allemand") or m in vues)]
def etat(u):
    """None si la classe n'a pas d'examen. Utilisé par l'écran, le parent et le téléphone sans connexion."""
    X = examen(u)
    if not X: return None
    auj = E.maintenant().date(); a, X, R, off, d, deb, cible = cadre(u, auj); n = E.niveau_de(u); s = E.serie_de(u) or E.serie_bac(u)[:1]
    libre = CA.fiche(u[0]); O = {"examen": X, "date": d, "officielle": 1 if d and d == off else 0, "an": a + 1}
    if n == "Terminale" and not s: return dict(O, manque="serie")
    if not d: return dict(O, manque="date")
    O["jours"] = (jour(d) - auj).days
    if O["jours"] < 0: return dict(O, manque="passe")
    K = MN.coefs(u); L = []; cp = R.get("compte", {}) if R.get("an") == a else {}
    for m in matieres(u):
        if m in INCOMPLET[n] or m not in MP.LECONS.get(n, {}):
            c = cp.get(m); L.append({"matiere": m, "k": K.get(m, 1), "saisi": 1, "finies": c[0] if c else 0, "total": c[1] if c else 0, "suite": []}); continue
        e = MP.etat(u[0], n, m, s); suite = []
        for f in e["fils"]:                  # la leçon en cours d'abord, puis les suivantes dans l'ordre
            T = [x for x in e["L"] if x["f"] == f and x["id"] not in e["faites"]]; q = e["marques"].get(f); T.sort(key=lambda x: 0 if q and q["lecon"] == x["id"] else 1); suite.append([{"id": x["id"], "t": x["t"], "f": f} for x in T])
        S = [x[i] for i in range(max(map(len, suite), default=0)) for x in suite if i < len(x)]      # une leçon de chaque cahier, tour à tour
        L.append({"matiere": m, "k": K.get(m, 1), "saisi": 0, "finies": len(e["faites"]), "total": len(e["L"]), "suite": S})
    C = [x for x in L if x["total"]]; tot, fin = sum(x["total"] for x in C), sum(x["finies"] for x in C); O.update(total=tot, finies=fin, reste=tot - fin)
    passe, vient = ouvres(deb, auj, libre), ouvres(max(auj, deb), cible, libre) if cible >= auj else 0; part = min(1, passe / max(1, ouvres(deb, cible, libre))); dep = min(tot, libre.get("connues", 0)) if libre else 0
    O["cible"] = cible.isoformat(); O["semaines"] = round(vient / 5, 1); O["attendu"] = min(tot, dep + math.floor((tot - dep) * part)); O["commence"] = 1 if fin else 0
    for x in C: x["retard"] = max(0, math.floor(x["total"] * part) - x["finies"])
    rythme = (tot - fin) / max(1, vient / 5); O["rythme"] = math.ceil(rythme - 1e-9) if tot > fin else 0; O["trop"] = 1 if O["rythme"] > MAXI or not vient and tot > fin else 0
    # objectif de la semaine : fixé une fois, le premier jour où l'élève ouvre Jetson AI dans la semaine
    lun = BI.lundi_de(auj).isoformat(); W = R.get("sem") or {}
    if W.get("lundi") != lun or W.get("total") != tot or fin < W.get("depart", 0):
        depart = fin if W.get("lundi") != lun or fin < W.get("depart", 0) else W["depart"]; W = {"lundi": lun, "depart": depart, "but": math.ceil((tot - depart) / max(1, vient / 5) - 1e-9), "total": tot}; garder(u[0], dict(R, sem=W, an=a))
    conge = not libre and BI.conges(jour(lun)); but = 0 if conge else min(MAXI, W["but"]); O["semaine"] = {"but": but, "faites": max(0, fin - W["depart"]), "conges": 1 if conge else 0}
    # quelles leçons cette semaine : les matières les plus en retard d'abord, puis les gros coefficients ; pas plus d'une de plus que nécessaire par matière
    n0 = max(0, but - O["semaine"]["faites"]); pris = {x["matiere"]: 0 for x in C}; P = []
    while len(P) < min(n0, 8):
        Q = [x for x in C if pris[x["matiere"]] < x["total"] - x["finies"]]
        if not Q: break
        x = max(Q, key=lambda x: ((x["total"] - x["finies"] - pris[x["matiere"]]) / x["total"] / (1 + pris[x["matiere"]]) * (x["k"] if O["trop"] else 1 + .1 * x["k"]), x["k"])); i = pris[x["matiere"]]; y = x["suite"][i] if i < len(x["suite"]) else None
        P.append({"matiere": x["matiere"], "id": y["id"] if y else "", "titre": y["t"] if y else "", "saisi": x["saisi"]}); pris[x["matiere"]] += 1
    O["plan"] = P; O["matieres"] = [dict({k: v for k, v in x.items() if k != "suite"}, retard=x.get("retard", 0), suite=x["suite"][:3]) for x in L]; O["acompleter"] = [x["matiere"] for x in L if not x["total"]]
    O["agenda"] = 1 if E.sql("select 1 from edt_agenda where uid=? and type='examen' and date=?", (u[0], d)).fetchone() else 0
    return O
def suite(u, m):
    """Toutes les leçons qui restent dans une matière, dans l'ordre (une de chaque cahier, tour à tour)."""
    e = MP.etat(u[0], E.niveau_de(u), m, E.serie_de(u)); S = [[x for x in e["L"] if x["f"] == f and x["id"] not in e["faites"]] for f in e["fils"]]
    return [x[i] for i in range(max(map(len, S), default=0)) for x in S if i < len(x)]
def total_fini(u):
    n, s = E.niveau_de(u), E.serie_de(u) or E.serie_bac(u)[:1]; cp = reglage(u[0]).get("compte", {}); t = 0
    for m in matieres(u):
        if m in INCOMPLET[n] or m not in MP.LECONS.get(n, {}): t += cp.get(m, [0])[0]
        else: t += len(MP.etat(u[0], n, m, s)["faites"])
    return t
def sans_credit(u, f):
    """L'élève remplit ce qu'il a fait depuis la rentrée : cela ne compte pas comme fini « cette semaine »."""
    if not examen(u): return f()
    a = total_fini(u); r = f(); d = total_fini(u) - a; R = reglage(u[0])
    if d and R.get("sem"): R["sem"]["depart"] = max(0, R["sem"]["depart"] + d); garder(u[0], R)
    return r
def regler(u, c):
    return sans_credit(u, lambda: _regler(u, c)) if "matiere" in c and not c.get("plus") else _regler(u, c)
def _regler(u, c):
    auj = E.maintenant().date(); a, X, R, off, d, deb, cible = cadre(u, auj)
    if not X: return 400, {"error": "Cet objectif est pour les classes de 3e et de Terminale."}
    if R.get("an") != a: R = {"an": a}
    if "date" in c:
        s = E.txt(c["date"], 10)
        if not s: R.pop("date", None)
        elif not E.date_ok(s) or not auj < jour(s) <= auj + J1 * 400: return 400, {"error": "Choisis une date à venir."}
        else: R["date"] = s
    if "matiere" in c:
        m, f, t = E.txt(c["matiere"], 40), E.ent(c.get("finies")), E.ent(c.get("total")); L = {x: 1 for x in matieres(u)}
        if m not in L or not (m in INCOMPLET[E.niveau_de(u)] or m not in MP.LECONS.get(E.niveau_de(u), {})): return 400, {"error": "Choisis une matière de la liste."}
        if not 1 <= t <= 60: return 400, {"error": "Le nombre de leçons doit être entre 1 et 60."}
        if not 0 <= f <= t: return 400, {"error": "Les leçons finies ne peuvent pas dépasser le total."}
        R.setdefault("compte", {})[m] = [f, t]
    garder(u[0], R); return 200, {"ok": True}
def lecon_finie(u, c):
    """« J'ai fini cette leçon » : dit par l'élève. Si c'était la leçon en cours, elle est notée finie aussi dans « Où j'en suis »."""
    i = E.txt(c.get("id"), 20); n, s = E.niveau_de(u), E.serie_de(u)
    for m in MP.LECONS.get(n, {}):
        if any(x["id"] == i for x in MP.lecons(n, m, s)):
            if c.get("annuler"): E.sql("delete from edt_faites where uid=? and lecon=?", (u[0], i)); return 200, {"ok": True}
            E.sql("insert or ignore into edt_faites(uid,matiere,lecon) values(?,?,?)", (u[0], m, i)); E.sql("update edt_marque set partie=?,maj=? where uid=? and lecon=?", (MP.FIN, E.time.time(), u[0], i)); return 200, {"ok": True}
    return 404, {"error": "Leçon introuvable."}
def parent(u):
    O = etat(u)
    return {k: O.get(k) for k in ("examen", "date", "jours", "total", "finies", "reste", "rythme", "semaine", "attendu", "commence")} if O and not O.get("manque") else None

# ---------------- A14 : notification si le téléphone est en veille ----------------
MOTS = {"exercices": ("⏱ Fin de la leçon", "Ferme ton cahier de leçon et commence les exercices de %s."), "ecrit": ("⏱ Fin de la leçon", "Ferme ton cahier de leçon et commence le travail écrit de %s."),
        "pause": ("⏱ C'est l'heure de la pause", "Bravo pour %s. Repose-toi, bois de l'eau, laisse le téléphone."), "fin": ("⏱ La pause est finie", "Reviens à ton programme.")}
GRACE = 12                          # si le téléphone a sonné lui-même, il annule l'envoi avant
def chrono(u, c):
    m = E.txt(c.get("matiere"), 40); t0 = E.time.time(); S = []
    for x in (c.get("etapes") if isinstance(c.get("etapes"), list) else [])[:4]:
        try: t, q = float(x["t"]), E.txt(x["q"], 12)
        except Exception: continue
        if q in MOTS and t0 - 5 < t < t0 + 6 * 3600: S.append([t, q])
    S.sort()
    if not S or m not in E.MATIERES: E.sql("delete from edt_chrono where uid=?", (u[0],))
    else: E.sql("insert or replace into edt_chrono(uid,prochain,data) values(?,?,?)", (u[0], S[0][0], json.dumps({"m": m, "s": S}, ensure_ascii=False)))
    return 200, {"ok": True}
def sonner(pousser):
    t0 = E.time.time()
    for uid, data in E.sql("select uid,data from edt_chrono where prochain<=?", (t0 - GRACE,)).fetchall():
        d = json.loads(data); P = [x for x in d["s"] if x[0] <= t0 - GRACE]; S = [x for x in d["s"] if x[0] > t0 - GRACE]
        if S: E.sql("update edt_chrono set prochain=?,data=? where uid=? and data=?", (S[0][0], json.dumps(dict(d, s=S), ensure_ascii=False), uid, data))
        else: E.sql("delete from edt_chrono where uid=? and data=?", (uid, data))
        t, q = P[-1]
        if t > t0 - 600: a, b = MOTS[q]; pousser([uid], a, b % d["m"] if "%s" in b else b)
def jalons(n, une_fois, notifier):
    """À 18 h, à 100, 50 et 30 jours des épreuves écrites."""
    if not 18 <= n.hour < 21: return
    a = MN.annee_de(n.date())
    for X, niv in (("BAC", "Terminale"), ("BEPC", "3e")):
        for k in JALONS:
            for u in E.sql("select u.* from users u join edt_objectif o on o.uid=u.id where (u.role='eleve' or exists(select 1 from edt_candidat k where k.uid=u.id)) and coalesce(u.bloque,0)=0 and u.etudes=?", (niv,)).fetchall() if EXAMENS.get(a, {}).get(X) else ():
                O = cadre(u, n.date())
                if not O[4] or (jour(O[4]) - n.date()).days != k or E.en_pause(u[0]) or not une_fois("o|%d|%s|%s" % (k, a, u[0])): continue
                e = etat(u); r = e.get("rythme") or 0
                notifier([u[0]], "🎓 %s : il reste %d jours" % (X, k), ("Il te reste %d leçon%s à finir. " % (e["reste"], "s" if e["reste"] > 1 else "") + ("Commence par les gros coefficients." if e.get("trop") else "Vise %d par semaine." % r)) if e.get("reste") else "Continue tes révisions, tu es sur la bonne voie.", genre="objectif")
