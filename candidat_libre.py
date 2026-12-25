# -*- coding: utf-8 -*-
"""Jetson AI – ajout A18 : l'espace du candidat libre (compte « visiteur » qui prépare seul le BEPC ou le BAC). Aucun appel à l'IA, aucun crédit.
Il n'a ni classe ni professeur : c'est donc Jetson AI qui donne l'ordre des leçons et le rythme.
- Il dit son examen, sa série, s'il est déjà inscrit. S'il ne l'est pas et que les inscriptions sont fermées, on prépare la session suivante, avec un rappel quand elles ouvrent.
- Il dit quand il est occupé (travail, maison) : le programme d'étude des élèves (A1 à A15) est réutilisé, avec ses heures à lui.
- Pour chaque matière, la leçon à étudier est la première leçon pas encore finie. On passe à la suivante seulement quand il dit qu'il l'a comprise.
- Un examen blanc toutes les 3 semaines, puis chaque semaine les 2 derniers mois, seulement dans une matière déjà bien avancée.
Rien n'est changé pour les élèves."""
import datetime, json
E = MC = MN = MP = OB = None       # posés au branchement
J1 = datetime.timedelta(days=1)
# À compléter chaque année, d'après la DECO (men-deco.org) : ouverture des inscriptions, dernier jour pour s'inscrire, dernier jour pour payer.
INSCRIPTIONS = {2027: ("2026-10-12", "2026-12-18", "2026-12-25")}
# Tant que la date de l'examen n'est pas publiée, une date prudente (plutôt tôt) : mois et jour. Les vraies dates sont dans EXAMENS (objectif.py).
PRUDENTE = {"BAC": "06-05", "BEPC": "05-22"}
CLASSE = {"BEPC": "3e", "BAC": "Terminale"}
SERIES = ("A1", "A2", "C", "D")
# Pièces du dossier, d'après servicepublic.gouv.ci (décembre 2026). La liste peut changer : l'écran le dit.
PAPIERS = {"BAC": [("fiche", "Fiche de préinscription de ta série, imprimée et signée, avec ta photo"), ("quittance", "Reçu du paiement : 5 000 F, plus 1 000 F par épreuve facultative"), ("bepc", "Copie légalisée du diplôme du BEPC, ou du relevé de notes du BEPC"),
                   ("cursus", "Attestation de fréquentation en 2nde, 1ère et Terminale. Si tu as déjà passé le BAC : ton relevé de notes du BAC"), ("identite", "Copie de la carte d’identité ou du passeport. Pour un étranger : carte de séjour ou carte consulaire")],
           "BEPC": [("fiche", "Fiche de préinscription, imprimée et signée"), ("quittance", "Reçu du paiement : 2 000 F, plus 500 F pour une épreuve facultative"), ("photo", "Une photo d’identité récente"),
                    ("cursus", "Un papier qui prouve ton niveau de 3e"), ("identite", "Copie de la carte d’identité ou du passeport. Pour un étranger : carte de séjour ou carte consulaire")]}
RYTHME, SERRE, DERNIERS = 21, 7, 60  # un examen blanc tous les 21 jours, puis tous les 7 jours pendant les 60 derniers jours
TIERS = 1 / 3                       # part des leçons à finir avant le premier examen blanc dans une matière
TABLES = "create table if not exists edt_candidat(uid integer primary key, data text);"

MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
def jour_fr(d): d = jour(d); return "%s %s %d" % ("1er" if d.day == 1 else d.day, MOIS[d.month - 1], d.year)
def jour(s): return datetime.date.fromisoformat(s)
def fiche(uid):
    r = E.sql("select data from edt_candidat where uid=?", (uid,)).fetchone()
    try: return json.loads(r[0]) if r else None
    except Exception: return None
def garder(uid, F): E.sql("insert or replace into edt_candidat(uid,data) values(?,?)", (uid, json.dumps(F, ensure_ascii=False)))
def date_examen(X, s):
    """(date, 1 si officielle)"""
    d = OB.EXAMENS.get(s - 1, {}).get(X); return (d, 1) if d else ("%d-%s" % (s, PRUDENTE[X]), 0)
def prochaine(X, auj):
    s = auj.year
    while jour(date_examen(X, s)[0]) <= auj: s += 1
    return s
def fermee(s, auj): I = INSCRIPTIONS.get(s); return bool(I) and auj.isoformat() > I[1]
def date_de(F): return (F["date"], 0) if F.get("date") else date_examen(F["examen"], F["session"])
def compte(uid): return E.sql("select * from users where id=?", (uid,)).fetchone()

# ---------------- Commencer, changer, arrêter ----------------
def permis(u): return u[1] == "visiteur" or bool(fiche(u[0]))
def meme_acces(g):
    """A19 : un candidat libre passe le même examen qu'un élève. Il a donc le même accès : série, modes, matières, leçons, sujets, proche qui le suit.
    Mais il n'a pas de classe (A20) : rien de ce qui vient d'un professeur ou d'une classe ne lui est proposé.
    Dans la base, son compte reste « visiteur » : s'il quitte cet espace, il retrouve son compte d'avant."""
    H = g["H"]; s0, d0 = H.session, g["utilisateur"]
    def session(self):
        u = s0(self); return u[:1] + ("eleve",) + u[2:] if u and u[1] == "visiteur" and fiche(u[0]) else u
    def utilisateur(u):
        F = fiche(u[0]); return dict(d0(u[:1] + ("eleve",) + u[2:]), libre=1) if F and u[1] in ("visiteur", "eleve") else d0(u)
    r0 = g["rejoindre"]
    def rejoindre(u, c, ip): return (403, {"error": "Un candidat libre n’a pas de classe à rejoindre."}) if fiche(u[0]) else r0(u, c, ip)
    H.session = session; g["utilisateur"] = utilisateur; g["rejoindre"] = rejoindre
def accueil(u):
    auj = E.maintenant().date(); F = fiche(u[0]); O = {}
    for X in ("BEPC", "BAC"):
        s = prochaine(X, auj); O[X] = {"session": s, "fermee": 1 if fermee(s, auj) else 0, "inscription": INSCRIPTIONS.get(s), "date": date_examen(X, s)[0], "officielle": date_examen(X, s)[1], "apres": s + 1}
    return {"candidat": 1 if F else 0, "examens": O, "serie": E.serie_de(u), "classe": E.niveau_de(u), "fiche": F and {k: F.get(k) for k in ("examen", "serie", "session", "inscrit")}}
def creer(u, c):
    if not permis(u): return 403, {"error": "Cet espace est pour les candidats libres. Un élève a déjà son emploi du temps."}
    X, S, i = E.txt(c.get("examen"), 5), E.txt(c.get("serie"), 2), E.txt(c.get("inscrit"), 5); auj = E.maintenant().date()
    if X not in CLASSE: return 400, {"error": "Choisis ton examen."}
    if X == "BAC" and S not in SERIES: return 400, {"error": "Choisis ta série."}
    if i not in ("oui", "non", "doute"): return 400, {"error": "Dis-moi si tu es déjà inscrit à l’examen."}
    if X == "BEPC": S = ""
    s = prochaine(X, auj)
    if i == "non" and fermee(s, auj): s += 1
    A = fiche(u[0]) or {}; meme = A.get("examen") == X
    F = {"examen": X, "serie": S, "session": s, "inscrit": i, "debut": A["debut"] if meme and A.get("session") == s else auj.isoformat(), "avant": A.get("avant") or [u[6] or "", (u[17] if len(u) > 17 else "") or ""], "papiers": A.get("papiers", []) if meme else [], "connues": A.get("connues", 0) if meme and A.get("session") == s else 0}
    E.sql("update users set etudes=?,serie=? where id=?", (CLASSE[X], S[:1], u[0])); MC.garder_choix(u[0], serie=S)
    if A and (not meme or A.get("serie") != S):      # autre examen ou autre série : le programme d'avant ne va plus
        E.sql("delete from edt_creneaux where uid=? and type='etude'", (u[0],)); E.sql("delete from edt_marque where uid=?", (u[0],))
    if not meme or A.get("session") != s: E.sql("delete from edt_objectif where uid=?", (u[0],))
    garder(u[0], F); entretien(compte(u[0]), True); return 200, {"ok": True}
def arreter(u):
    F = fiche(u[0])
    if not F: return 404, {"error": "Tu n’es pas dans l’espace candidat libre."}
    E.sql("update users set etudes=?,serie=? where id=?", (F["avant"][0], F["avant"][1], u[0]))
    if F.get("agenda"): E.sql("delete from edt_agenda where id=? and uid=?", (F["agenda"][0], u[0]))
    E.sql("delete from edt_creneaux where uid=? and type='etude'", (u[0],)); E.sql("delete from edt_revisions where uid=? and date>=?", (u[0], E.maintenant().date().isoformat())); E.sql("delete from edt_candidat where uid=?", (u[0],)); return 200, {"ok": True}
def regler(u, c):
    """Cocher un papier, dire qu'on est inscrit, changer la date de l'examen."""
    F = fiche(u[0]); auj = E.maintenant().date()
    if "papier" in c:
        p = E.txt(c["papier"], 12)
        if p not in {k for k, _ in PAPIERS[F["examen"]]}: return 400, {"error": "Choisis dans la liste."}
        F["papiers"] = [x for x in F["papiers"] if x != p] + ([p] if c.get("fait") else [])
    if "inscrit" in c:
        if c["inscrit"] not in ("oui", "non", "doute"): return 400, {"error": "Choisis dans la liste."}
        F["inscrit"] = c["inscrit"]
        if F["inscrit"] == "non" and fermee(F["session"], auj): F["session"] += 1; F["papiers"] = []; F.pop("date", None)
    if "date" in c:
        d = E.txt(c["date"], 10)
        if not d: F.pop("date", None)
        elif not E.date_ok(d) or not auj < jour(d) <= auj + J1 * 800: return 400, {"error": "Choisis une date à venir."}
        else: F["date"] = d
    garder(u[0], F); entretien(u, True); return 200, {"ok": True}

# ---------------- Les leçons, dans l'ordre ----------------
def listees(u):
    """Matières dont Jetson AI connaît toutes les leçons."""
    n = E.niveau_de(u); return [m for m in E.matieres_de(u) if m in MP.LECONS.get(n, {}) and m not in OB.INCOMPLET.get(n, ()) and MP.lecons(n, m, E.serie_de(u))]
def avancer(u, m):
    """La leçon à étudier est la première pas encore finie de chaque cahier."""
    e = MP.etat(u[0], E.niveau_de(u), m, E.serie_de(u))
    for f in e["fils"]:
        T = [x for x in e["L"] if x["f"] == f]; k = next((x for x in T if x["id"] not in e["faites"]), T[-1] if T else None); q = e["marques"].get(f)
        if k and (not q or q["lecon"] != k["id"]): E.sql("insert or replace into edt_marque(uid,matiere,fil,lecon,titre,partie,maj) values(?,?,?,?,?,?,?)", (u[0], m, f, k["id"], "", MP.FIN, E.time.time()))
def cahier(u, m):
    """Le cahier (Histoire ou Géographie, Grammaire ou Expression écrite…) le moins avancé, pour ne rien laisser de côté."""
    if m not in listees(u): return "", None
    avancer(u, m); e = MP.etat(u[0], E.niveau_de(u), m, E.serie_de(u)); R = []
    for i, f in enumerate(e["fils"]):
        T = [x for x in e["L"] if x["f"] == f]; n = sum(x["id"] in e["faites"] for x in T)
        if T: R.append((n / len(T), i, f))
    f = min(R)[2]; q = e["marques"].get(f); return f, (None if not q or q["lecon"] in e["faites"] else e["ids"][q["lecon"]])
def pour_seance(u, m):
    """Ce qu'il faut étudier avant les exercices. La leçon reste la même tant qu'il ne l'a pas comprise."""
    f, x = cahier(u, m); return f, {"lecon": x["id"] if x else "", "titre": x["t"] if x else "", "livre": 0 if m in listees(u) else 1}
def lecon(u, c):
    """fait = comprise (compte cette semaine) ; connue = déjà connue avant ; sinon : à refaire."""
    i, e = E.txt(c.get("id"), 20), E.txt(c.get("etat"), 8); n = E.niveau_de(u)
    m = next((m for m in MP.LECONS.get(n, {}) if any(x["id"] == i for x in MP.lecons(n, m, E.serie_de(u)))), None)
    if not m or e not in ("finie", "connue", "refaire"): return 404, {"error": "Leçon introuvable."}
    f = lambda: OB.lecon_finie(u, {"id": i, "annuler": e == "refaire"}); av = OB.total_fini(u); r = OB.sans_credit(u, f) if e == "connue" else f()
    if e == "connue": F = fiche(u[0]); F["connues"] = F.get("connues", 0) + max(0, OB.total_fini(u) - av); garder(u[0], F)
    avancer(u, m); blancs(u); return r
def lecons(u):
    n, s = E.niveau_de(u), E.serie_de(u); K = MN.coefs(u); ecrit = MC.epreuves(u); R = []
    for m in listees(u):
        if m not in ecrit and m not in {x["matiere"] for x in E.creneaux(u[0])}: continue
        avancer(u, m); e = MP.etat(u[0], n, m, s); cour = {q["lecon"] for q in e["marques"].values()}
        R.append({"matiere": m, "k": K.get(m, 1), "finies": len(e["faites"]), "total": len(e["L"]), "lecons": [{"id": x["id"], "t": x["t"], "f": x["f"], "e": "finie" if x["id"] in e["faites"] else "cours" if x["id"] in cour else ""} for x in e["L"]]})
    return sorted(R, key=lambda x: -x["k"])

# ---------------- Les examens blancs ----------------
def blancs(u):
    """Place le prochain examen blanc. Les 14 jours avant l'examen sont gérés par le mode composition (A9)."""
    F = fiche(u[0]); cl = E.classe_de(u[0]); S = E.creneaux(u[0]); ET = [x for x in S if x["type"] == "etude"]
    if not F or not cl or not ET or MC.choix(u[0]).get("sans"): return
    auj = E.maintenant().date(); fin = jour(date_de(F)[0]); EP = MC.epreuves(u); limite = fin - J1 * (MC.JOURS_AVANT + 1)
    P = [(jour(d), m) for d, m in E.sql("select date,matiere from edt_revisions where uid=? and blanc=1 and date<=? order by date", (u[0], limite.isoformat())).fetchall()]
    if any(d > auj for d, _ in P): return
    der = P[-1][0] if P else jour(F["debut"]); O = OB.etat(u) or {}; pret = [x for x in O.get("matieres", []) if x["matiere"] in EP and x["total"] and (x["finies"] >= max(1, x["total"] * TIERS))]
    if not pret and (fin - auj).days <= DERNIERS: pret = [x for x in O.get("matieres", []) if x["matiere"] in EP]
    if not pret: return
    pas = SERRE if (fin - auj).days <= DERNIERS else RYTHME; d0 = max(auj + J1 * 2, der + J1 * pas - J1 * 3); actifs = {x["jour"] for x in ET}
    pret.sort(key=lambda x: ((sum(1 for _, m in P if m == x["matiere"]) + .5) / x["k"], -x["k"]))
    for d in sorted((d0 + J1 * k for k in range(10)), key=lambda d: (d.weekday() != 5, d.weekday() != 6, d)):
        if d > limite or E.sql("select 1 from edt_revisions where uid=? and date=?", (u[0], d.isoformat())).fetchone(): continue
        j = d.weekday(); soir = min([E.minutes(x["debut"]) for x in ET if x["jour"] == j and x["debut"] >= "17:00"] or [19 * 60]); pris = [x for x in E.occupe(cl) + [x for x in S if x["type"] == "cours"] if x["jour"] == j]
        for x in pret:
            for a, pref, z in E.moments_libres(cl, j, max(soir, 17 * 60)):
                t = E.caser((a, 8 * 60 if a < 12 * 60 else 14 * 60, z), EP[x["matiere"]], pris)
                if t is not None:
                    E.sql("insert into edt_revisions(uid,date,debut,fin,matiere,cree,blanc) values(?,?,?,?,?,?,1)", (u[0], d.isoformat(), E.hhmm(t), E.hhmm(t + EP[x["matiere"]]), x["matiere"], E.time.time())); return
def refaire(u, f0):
    """Recalcule les révisions sans déplacer l'examen blanc déjà annoncé, sauf s'il tombe maintenant sur des heures occupées."""
    F = fiche(u[0])
    if not F: return f0(u)
    auj = E.maintenant().date().isoformat(); lim = (jour(date_de(F)[0]) - J1 * (MC.JOURS_AVANT + 1)).isoformat(); C = "id,uid,date,debut,fin,matiere,non,cree,blanc"
    V = E.sql("select %s from edt_revisions where uid=? and blanc=1 and non=0 and date>? and date<=?" % C, (u[0], auj, lim)).fetchall(); f0(u); cl = E.classe_de(u[0]); EP = MC.epreuves(u); sans = MC.choix(u[0]).get("sans")
    for r in V:
        if sans or not cl or r[5] not in EP or any(x["jour"] == jour(r[2]).weekday() and x["debut"] < r[4] and r[3] < x["fin"] for x in E.occupe(cl)) or E.sql("select 1 from edt_revisions where id=? or (uid=? and date=?)", (r[0], u[0], r[2])).fetchone(): continue
        E.sql("insert into edt_revisions(%s) values(?,?,?,?,?,?,?,?,?)" % C, r)
    blancs(u)
def entretien(u, force=False):
    """Une fois par jour, à l'ouverture : la date de l'examen dans l'agenda, les leçons à étudier, le prochain examen blanc."""
    F = fiche(u[0]); auj = E.maintenant().date()
    if F and F["examen"] == "BAC" and E.serie_de(u) and E.serie_de(u) != F["serie"][:1]:      # il a changé de série en haut du chat, comme un élève
        creer(u, {"examen": "BAC", "serie": {"A": "A1"}.get(E.serie_de(u), E.serie_de(u)), "inscrit": F["inscrit"]}); return
    if not F or F.get("vu") == auj.isoformat() and not force: return
    d, off = date_de(F); A = F.get("agenda")
    if A and (A[1] != d or not E.sql("select 1 from edt_agenda where id=? and uid=?", (A[0], u[0])).fetchone()): E.sql("delete from edt_agenda where id=? and uid=?", (A[0], u[0])); A = None
    if not A and (off or F.get("date")) and jour(d) > auj: A = [E.sql("insert into edt_agenda(uid,date,heure,type,titre,matiere) values(?,?,'','examen',?,'')", (u[0], d, "%s %d, épreuves écrites" % (F["examen"], F["session"]))).lastrowid, d]
    F["agenda"] = A; F["vu"] = auj.isoformat(); garder(u[0], F)
    for m in listees(u): avancer(u, m)
    MC.refaire(u) if force else blancs(u)

# ---------------- Ce que montre l'écran ----------------
def etat(u):
    F = fiche(u[0])
    if not F: return None
    auj = E.maintenant().date(); d, off = date_de(F); I = INSCRIPTIONS.get(F["session"])
    return {"examen": F["examen"], "serie": F["serie"], "session": F["session"], "inscrit": F["inscrit"], "date": d, "officielle": off, "choisie": 1 if F.get("date") else 0, "passe": 1 if jour(d) < auj else 0,
            "inscription": I, "ouverte": 1 if I and I[0] <= auj.isoformat() <= I[1] else 0, "fermee": 1 if fermee(F["session"], auj) else 0, "payer": 1 if I and auj.isoformat() <= I[2] else 0,
            "papiers": [{"id": k, "t": t, "fait": 1 if k in F["papiers"] else 0} for k, t in PAPIERS[F["examen"]]]}
def parcours(u):
    """Mois par mois, les leçons à finir jusqu'au début des révisions ; puis les résultats des examens blancs."""
    F = fiche(u[0]); auj = E.maintenant().date(); O = OB.etat(u); M = {}; cible = jour(O["cible"]) if O and O.get("cible") else None; total = 0
    if cible and cible > auj:
        n = (cible - auj).days
        for x in O["matieres"]:
            r = x["total"] - x["finies"]
            if r <= 0: continue
            T = [y["t"] for y in x["suite"]] if x["saisi"] else [y["t"] for y in OB.suite(u, x["matiere"])]
            for i in range(r): d = auj + J1 * round(n * (i + 1) / r); M.setdefault(d.isoformat()[:7], {}).setdefault(x["matiere"], []).append(T[i] if i < len(T) else ""); total += 1
    D = cible and {"mois": [{"mois": k, "matieres": [{"matiere": m, "n": len(L), "titres": [t for t in L if t]} for m, L in v.items()], "n": sum(map(len, v.values()))} for k, v in sorted(M.items())], "cible": cible.isoformat()}
    return dict(D or {"mois": [], "cible": ""}, blancs=resultats(u), prochain=next(({k: x[k] for k in ("date", "debut", "fin", "matiere")} for x in MC.liste(u[0], auj, auj + J1 * 60) if x["blanc"]), None), lecons=lecons(u))
def resultats(u):
    K = MN.coefs(u); EP = MC.epreuves(u); R = {}
    for i, m, n, s, d in E.sql("select id,matiere,note,sur,date from edt_notes where uid=? and type='compo' and eid=0 order by date,id", (u[0],)).fetchall():
        if m in EP: R.setdefault(m, []).append({"id": i, "note": MN.arrondi(n / s * 20), "date": d})
    L = [{"matiere": m, "k": K.get(m, 1), "notes": R.get(m, []), "moy": MN.arrondi(sum(x["note"] for x in R[m][-2:]) / len(R[m][-2:])) if m in R else None} for m in sorted((x["matiere"] for x in (OB.etat(u) or {}).get("matieres", []) or [{"matiere": m} for m in EP]), key=lambda m: -K.get(m, 1))]
    V = [x for x in L if x["moy"] is not None]; k = sum(x["k"] for x in V)
    return {"matieres": L, "moyenne": MN.arrondi(sum(x["k"] * x["moy"] for x in V) / k) if k else None, "vues": len(V)}

# ---------------- Rappels de l'inscription ----------------
def rappels(n, une_fois, notifier):
    """À 18 h. Personne ne prévient un candidat libre : c'est ici qu'on lui rappelle ses démarches."""
    if not 18 <= n.hour < 21: return
    auj = n.date()
    for uid, data in E.sql("select c.uid,c.data from edt_candidat c join users u on u.id=c.uid where coalesce(u.bloque,0)=0").fetchall():
        try: F = json.loads(data)
        except Exception: continue
        s, X = F["session"], F["examen"]; I = INSCRIPTIONS.get(s); nom = "%s %d" % (X, s); d, off = date_de(F); m = None; J = auj.isoformat()
        if F["inscrit"] != "oui":
            if I:
                r = (jour(I[1]) - auj).days
                if J == I[0]: m = ("📝 Les inscriptions au %s sont ouvertes" % nom, "Inscris-toi sur men-deco.org avant le %s. Prépare tes papiers : la liste est dans « Mon inscription »." % jour_fr(I[1]))
                elif r in (30, 14, 7, 2, 0): m = ("📝 Inscription au %s : %s" % (nom, "dernier jour" if not r else "il reste %d jours" % r), "Es-tu inscrit ? Le dernier jour est le %s, sur men-deco.org." % jour_fr(I[1]))
            elif J in ["%d-%s" % (s - 1, x) for x in ("10-01", "10-15", "11-02", "11-23", "12-07")]: m = ("📝 Pense à ton inscription au %s" % nom, "D’habitude, les inscriptions ouvrent en octobre et ferment en décembre. Vérifie la date sur men-deco.org.")
        elif I and "quittance" not in F["papiers"] and (jour(I[2]) - auj).days in (7, 3, 1, 0): m = ("💳 As-tu payé ton inscription ?", "Le dernier jour pour payer est le %s. Sans paiement, ton inscription n’est pas validée." % jour_fr(I[2]))
        elif off and (jour(d) - auj).days in (75, 45): m = ("📝 Vérifie tes convocations", "Les oraux et le sport passent avant l’écrit. Regarde les dates et imprime ta convocation sur men-deco.org.")
        if m and une_fois("cl|%s|%s" % (uid, J)): notifier([uid], m[0], m[1], genre="etude")
