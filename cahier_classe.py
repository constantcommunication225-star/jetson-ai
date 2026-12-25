# -*- coding: utf-8 -*-
"""Jetson AI – ajout A17 : le cahier de l'enseignant (notes de la classe et appel). Aucun appel à l'IA, aucun crédit.
- L'enseignant travaille dans ses classes déjà créées (« Mes classes »). Il peut aussi écrire le nom des élèves qui n'ont pas encore de compte.
- Un devoir noté reste en brouillon tant qu'il n'est pas envoyé. Une fois envoyé, la note arrive dans « Mes notes » de l'élève, et l'élève et son parent lié sont prévenus.
- L'appel : le parent lié est prévenu si son enfant est absent ou en retard, et prévenu aussi si le professeur corrige.
- Personne ne voit les notes d'un autre élève : seulement la moyenne de la classe, à partir de 5 notes."""
import datetime, re, threading, unicodedata
E = MN = MC = None                 # posés au branchement
TYPES = {"interro": "Interrogation", "devoir": "Devoir", "compo": "Composition"}
MAX_NOMS, MAX_EVALS, JOURS_APPEL = 150, 200, 7
DIRECT = False                     # True : envoi immédiat (tests)
TABLES = """create table if not exists edt_eval(id integer primary key autoincrement, cid integer, prof integer, annee integer, tri integer, titre text, type text, sur real, date text, publie real default 0, cree real);
create index if not exists idx_edt_ev on edt_eval(cid, annee, tri);
create table if not exists edt_eval_notes(eid integer, uid integer, note real, abs integer default 0, primary key(eid, uid));
create table if not exists edt_appel(id integer primary key autoincrement, cid integer, prof integer, jour text, heure text, cree real, unique(cid, jour, heure));
create table if not exists edt_absences(aid integer, uid integer, etat text, primary key(aid, uid));
create index if not exists idx_edt_abs on edt_absences(uid);
create table if not exists edt_eleves_noms(id integer primary key autoincrement, cid integer, nom text);
create table if not exists edt_cahier_reg(cid integer primary key, compo integer default 1);"""
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()

def fold(s): return " ".join(sorted(re.findall(r"[a-z]+", "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c)))))
def cle(s): return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c))
def vg(x): return ("%g" % round(x, 2)).replace(".", ",")
def jour_fr(d): d = datetime.date.fromisoformat(d); return "%s %s" % ("1er" if d.day == 1 else d.day, MOIS[d.month - 1])
def quand(d): return "aujourd’hui" if d == E.maintenant().date().isoformat() else "le " + jour_fr(d)
def en_fond(f):
    if DIRECT: return f()
    def g():
        try: f()
        except Exception:
            import traceback; traceback.print_exc()
    threading.Thread(target=g, daemon=True).start()
def classe(u, cid): return E.G["classe_de"](u, cid)          # (id, prof, nom, niveau, matiere, code) ou None : seulement les classes de cet enseignant
def compo(cid): r = E.sql("select compo from edt_cahier_reg where cid=?", (cid,)).fetchone(); return r[0] if r else 1
def parents(uid): return [r[0] for r in E.sql("select parent from liens where enfant=? and statut='accepte'", (uid,)).fetchall()]
def eleves(cid):
    """Élèves inscrits (id positif) et noms écrits par l'enseignant (id négatif), par ordre alphabétique."""
    L = [{"id": i, "nom": ("%s %s" % ((n or "").strip().upper(), (p or "").strip())).strip(), "compte": 1, "parent": k} for i, n, p, k in E.sql(
        "select u.id,u.nom,u.prenoms,(select count(*) from liens l where l.enfant=u.id and l.statut='accepte') from classe_eleves e join users u on u.id=e.uid where e.cid=?", (cid,)).fetchall()]
    L += [{"id": -i, "nom": n, "compte": 0, "parent": 0} for i, n in E.sql("select id,nom from edt_eleves_noms where cid=?", (cid,)).fetchall()]
    return sorted(L, key=lambda x: (cle(x["nom"]), x["id"]))
def moyennes(evs, ids, k):
    """Même calcul que « Mes notes » : une note sur 10 compte moitié moins qu'une note sur 20 ; la composition peut compter double ou triple."""
    M = {}
    for i in ids:
        S = W = 0
        for e in evs:
            n = e["notes"].get(str(i))
            if n is None: continue
            w = e["sur"] / 20 * (k if e["type"] == "compo" else 1); S += n / e["sur"] * 20 * w; W += w
        if W: M[i] = MN.arrondi(S / W)
    T = sorted(M.values(), reverse=True); return {str(i): {"moy": m, "rang": T.index(m) + 1} for i, m in M.items()}

def ecran(u, cid, tri=0):
    R = E.sql("select id,nom,niveau,matiere from classes where prof=? order by id", (u[0],)).fetchall(); CL = [{"id": a, "nom": b, "niveau": c, "matiere": d} for a, b, c, d in R]
    if not CL: return 200, {"classes": []}
    c = next((x for x in CL if x["id"] == cid), None)
    if cid and not c: return 404, {"error": "Classe introuvable."}
    c = c or CL[0]; cid = c["id"]; auj = E.maintenant().date(); a = MN.annee_de(auj); cours = MN.trimestre_de(auj); t = tri if tri in (1, 2, 3) else cours; EL = eleves(cid); ids = [x["id"] for x in EL]; N = {}
    for e, i, n, ab in E.sql("select n.eid,n.uid,n.note,n.abs from edt_eval_notes n join edt_eval e on e.id=n.eid where e.cid=? and e.annee=?", (cid, a)).fetchall(): N.setdefault(e, {})[i] = "abs" if ab else n
    EV = []
    for i, ti, ty, s, d, p, tr in E.sql("select id,titre,type,sur,date,publie,tri from edt_eval where cid=? and annee=? and tri=? order by date desc,id desc", (cid, a, t)).fetchall():
        x = {k: v for k, v in N.get(i, {}).items() if k in ids}; V = [v / s * 20 for v in x.values() if v != "abs"]
        EV.append({"id": i, "titre": ti, "type": ty, "sur": s, "date": d, "tri": tr, "publie": 1 if p else 0, "notes": {str(k): v for k, v in x.items() if v != "abs"}, "abs": [k for k, v in x.items() if v == "abs"], "moy": MN.arrondi(sum(V) / len(V)) if V else None})
    AB = {}
    for i, uid, et in E.sql("select b.aid,b.uid,b.etat from edt_absences b join edt_appel p on p.id=b.aid where p.cid=?", (cid,)).fetchall(): AB.setdefault(i, {})[str(uid)] = et
    AP = [{"id": i, "jour": j, "heure": h, "etats": AB.get(i, {}), "modif": 1 if j >= (auj - datetime.timedelta(days=JOURS_APPEL)).isoformat() else 0} for i, j, h in E.sql("select id,jour,heure from edt_appel where cid=? and jour>=? order by jour desc,heure desc", (cid, "%d-09-01" % a)).fetchall()]
    k = compo(cid); M = moyennes(EV, ids, k); V = [m["moy"] for m in M.values()]
    libres = [x for x in EL if x["compte"]]; prop = {str(x["id"]): next((y["id"] for y in libres if fold(y["nom"]) == fold(x["nom"])), 0) for x in EL if not x["compte"]}
    return 200, {"classes": CL, "classe": c, "eleves": EL, "evals": EV, "tri": t, "cours": cours, "moyennes": M, "stats": {"moy": MN.arrondi(sum(V) / len(V)), "max": max(V), "min": min(V), "dix": sum(v >= 10 for v in V), "n": len(V)} if V else None,
                 "appels": AP, "compo": k, "memes": prop, "aujourdhui": auj.isoformat(), "heure": E.maintenant().strftime("%H:00"), "avant": (auj - datetime.timedelta(days=JOURS_APPEL)).isoformat()}

# ---------------- Les notes ----------------
def enregistrer(u, c):
    r = classe(u, c.get("cid"))
    if not r: return 404, {"error": "Classe introuvable."}
    i, ti, ty, s, d = E.ent(c.get("id")), E.txt(c.get("titre"), 60), E.txt(c.get("type"), 10), MN.nombre(c.get("sur")), E.txt(c.get("date"), 10); auj = E.maintenant().date()
    ti = re.sub(r"\s+", " ", ti).strip()
    if ty not in TYPES: ty = "devoir"
    if not ti: return 400, {"error": "Donnez un nom à ce devoir, par exemple « Devoir n° 1 »."}
    if s is None or not 5 <= s <= 100: return 400, {"error": "Le devoir est noté sur combien ? Par exemple 10 ou 20."}
    if not E.date_ok(d) or d > auj.isoformat(): return 400, {"error": "Choisissez une date qui n’est pas dans le futur."}
    dd = datetime.date.fromisoformat(d); a = MN.annee_de(dd)
    if a != MN.annee_de(auj): return 400, {"error": "Cette date n’est pas dans l’année scolaire en cours."}
    EL = {x["id"]: x["nom"] for x in eleves(r[0])}; V = {}
    if not isinstance(c.get("notes"), dict): return 400, {"error": "Requête invalide."}
    for k, x in c["notes"].items():
        k = E.ent(k); x = str("" if x is None else x).strip()[:10]
        if k not in EL or not x: continue
        if x.lower() in ("abs", "a"): V[k] = (None, 1); continue
        n = MN.nombre(x)
        if n is None or not 0 <= n <= s: return 400, {"error": "%s : la note doit être entre 0 et %s." % (EL[k], vg(s)), "eleve": k}
        V[k] = (round(n, 2), 0)
    env = bool(c.get("envoyer"))
    if env and not any(not ab for _, ab in V.values()): return 400, {"error": "Écrivez au moins une note avant d’envoyer."}
    ev = E.sql("select publie from edt_eval where id=? and cid=?", (i, r[0])).fetchone() if i else None
    if i and not ev: return 404, {"error": "Devoir introuvable."}
    if E.sql("select 1 from edt_eval where cid=? and annee=? and titre=? and type=? and date=? and id<>?", (r[0], a, ti, ty, d, i)).fetchone(): return 400, {"error": "Ce devoir est déjà dans votre cahier. Ouvrez-le pour le modifier."}
    if not i and E.sql("select count(*) from edt_eval where cid=? and annee=?", (r[0], a)).fetchone()[0] >= MAX_EVALS: return 400, {"error": "Cette classe a déjà beaucoup de devoirs cette année."}
    tri = MN.trimestre_de(dd); pub = (ev[0] if ev else 0) or (E.time.time() if env else 0)
    with E.G["VERROU"]:            # tout ou rien
        DB = E.G["DB"]
        if i: DB.execute("update edt_eval set annee=?,tri=?,titre=?,type=?,sur=?,date=?,publie=? where id=?", (a, tri, ti, ty, s, d, pub, i))
        else: i = DB.execute("insert into edt_eval(cid,prof,annee,tri,titre,type,sur,date,publie,cree) values(?,?,?,?,?,?,?,?,?,?)", (r[0], u[0], a, tri, ti, ty, s, d, pub, E.time.time())).lastrowid
        DB.executemany("delete from edt_eval_notes where eid=? and uid=?", [(i, k) for k in EL]); DB.executemany("insert into edt_eval_notes(eid,uid,note,abs) values(?,?,?,?)", [(i, k, n, ab) for k, (n, ab) in V.items()]); DB.commit()
    n = porter(i) if pub else 0
    return 200, {"ok": True, "id": i, "tri": tri, "publie": 1 if pub else 0, "prevenus": n}
def porter(eid, seul=0, muet=False):
    """Met les notes d'un devoir envoyé dans « Mes notes » des élèves, et prévient seulement ceux dont la note est nouvelle ou corrigée."""
    cid, a, t, ti, ty, s, d = E.sql("select cid,annee,tri,titre,type,sur,date from edt_eval where id=?", (eid,)).fetchone(); mat, cl = E.sql("select matiere,nom from classes where id=?", (cid,)).fetchone(); ids = {x["id"] for x in eleves(cid)}
    N = {k: n for k, n in E.sql("select uid,note from edt_eval_notes where eid=? and abs=0", (eid,)).fetchall() if k in ids}; L = []; T = [n / s * 20 for n in N.values()]
    for uid in [k for k in ids if k > 0 and (not seul or k == seul)]:
        v = E.sql("select id,note,sur from edt_notes where uid=? and eid=?", (uid, eid)).fetchone(); n = N.get(uid)
        if n is None:
            if v: E.sql("delete from edt_notes where id=?", (v[0],)); L.append((uid, None, 1))
            continue
        x = (a, t, mat, ty, n, s, d)
        if v: E.sql("update edt_notes set annee=?,tri=?,matiere=?,type=?,note=?,sur=?,date=? where id=?", x + (v[0],))
        else:                      # l'élève l'avait déjà écrite lui-même : on reprend sa ligne, pour ne pas compter la note deux fois
            m = E.sql("select id from edt_notes where uid=? and eid=0 and annee=? and matiere=? and type=? and note=? and sur=? and abs(julianday(date)-julianday(?))<=10 order by abs(julianday(date)-julianday(?)) limit 1", (uid, a, mat, ty, n, s, d, d)).fetchone()
            if m: E.sql("update edt_notes set annee=?,tri=?,matiere=?,type=?,note=?,sur=?,date=?,eid=? where id=?", x + (eid, m[0]))
            else: E.sql("insert into edt_notes(annee,tri,matiere,type,note,sur,date,uid,cree,eid) values(?,?,?,?,?,?,?,?,?,?)", x + (uid, E.time.time(), eid))
        if not v or v[1:] != (n, s): L.append((uid, n, 1 if v else 0))
    def envoi():
        for uid, n, corr in L:
            u = E.sql("select * from users where id=?", (uid,)).fetchone()
            if not u: continue
            try: MC.refaire(u)
            except Exception: pass
            if muet: continue
            pr = E.prenom(u[4], u[3]); cm = " Moyenne de la classe : %s/20." % vg(MN.arrondi(sum(T) / len(T))) if len(T) >= 5 else ""; nt = "%s/%s" % (vg(n), vg(s)) if n is not None else ""
            if n is None: e, p = ("Note retirée : " + mat, "Ton professeur a retiré ta note de « %s »." % ti), ("%s : une note retirée en %s" % (pr, mat), "Le professeur a retiré la note de « %s »." % ti)
            else: e, p = ("📝 %s : %s" % ("Note corrigée" if corr else "Nouvelle note", mat), "%s, %s : %s.%s" % (ti, quand(d), nt, cm)), ("📝 %s : %s en %s%s" % (pr, nt, mat, " (note corrigée)" if corr else ""), "%s, %s.%s" % (ti, quand(d), cm))
            E.G["notifier"]([uid], *e, genre="notes"); P = parents(uid)
            if P: E.G["notifier"](P, *p, genre="bilan")
    if L: en_fond(envoi)
    return len(L)
def mon_eval(u, i): return E.sql("select e.id,e.cid,e.publie from edt_eval e join classes c on c.id=e.cid where e.id=? and c.prof=?", (E.ent(i), u[0])).fetchone()
def supprimer(u, c):
    v = mon_eval(u, c.get("id"))
    if not v: return 404, {"error": "Devoir introuvable."}
    E.sql("delete from edt_eval_notes where eid=?", (v[0],))
    if v[2]: porter(v[0])          # la note disparaît aussi chez les élèves, qui sont prévenus
    E.sql("delete from edt_notes where eid=?", (v[0],)); E.sql("delete from edt_eval where id=?", (v[0],)); return 200, {"ok": True}

# ---------------- L'appel ----------------
def appel(u, c):
    r = classe(u, c.get("cid"))
    if not r: return 404, {"error": "Classe introuvable."}
    j, h = E.txt(c.get("jour"), 10), E.txt(c.get("heure"), 5); auj = E.maintenant().date()
    if not E.date_ok(j) or not (auj - datetime.timedelta(days=JOURS_APPEL)).isoformat() <= j <= auj.isoformat(): return 400, {"error": "L’appel se fait pour aujourd’hui ou les %d derniers jours." % JOURS_APPEL}
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", h): return 400, {"error": "Choisissez l’heure du cours."}
    ids = {x["id"] for x in eleves(r[0])}
    if not ids: return 400, {"error": "Aucun élève dans cette classe."}
    if not isinstance(c.get("etats"), dict): return 400, {"error": "Requête invalide."}
    X = {E.ent(k): v for k, v in c["etats"].items() if v in ("absent", "retard") and E.ent(k) in ids}; i = E.ent(c.get("id"))
    if i and not E.sql("select 1 from edt_appel where id=? and cid=?", (i, r[0])).fetchone(): return 404, {"error": "Appel introuvable."}
    meme = E.sql("select id from edt_appel where cid=? and jour=? and heure=?", (r[0], j, h)).fetchone()
    if meme and i and meme[0] != i: return 400, {"error": "Un appel existe déjà à cette heure. Ouvrez-le pour le modifier."}
    i = i or (meme[0] if meme else 0); AV = dict(E.sql("select uid,etat from edt_absences where aid=?", (i,)).fetchall()) if i else {}
    with E.G["VERROU"]:
        DB = E.G["DB"]
        if i: DB.execute("update edt_appel set jour=?,heure=? where id=?", (j, h, i))
        else: i = DB.execute("insert into edt_appel(cid,prof,jour,heure,cree) values(?,?,?,?,?)", (r[0], u[0], j, h, E.time.time())).lastrowid
        DB.executemany("delete from edt_absences where aid=? and uid=?", [(i, k) for k in ids]); DB.executemany("insert into edt_absences(aid,uid,etat) values(?,?,?)", [(i, k, v) for k, v in X.items()]); DB.commit()
    n = prevenir(r, j, h, {k: v for k, v in AV.items() if k in ids}, X); return 200, {"ok": True, "id": i, "absents": sum(v == "absent" for v in X.values()), "retards": sum(v == "retard" for v in X.values()), "parents": n}
def prevenir(r, j, h, AV, X):
    """Prévient seulement ce qui a changé. Renvoie le nombre d'élèves dont un parent est prévenu."""
    CH = [(k, AV.get(k), X.get(k)) for k in sorted(set(AV) | set(X)) if k > 0 and AV.get(k) != X.get(k)]; n = sum(bool(parents(k)) for k, _, _ in CH); cours = "au cours de %s de %s, %s" % (r[4], h.replace(":", "h"), quand(j))
    def envoi():
        for k, a, b in CH:
            u = E.sql("select nom,prenoms from users where id=?", (k,)).fetchone()
            if not u: continue
            pr = E.prenom(u[1], u[0]); P = parents(k); m = {"absent": "absence", "retard": "retard"}
            if b: e, p = ("Appel : %s notée" % m[b] if b == "absent" else "Appel : retard noté", "Ton professeur a noté une %s %s. Si c’est une erreur, parle-lui." % (m[b], cours) if b == "absent" else "Ton professeur a noté un retard %s. Si c’est une erreur, parle-lui." % cours), ("%s : %s %s" % (pr, "⚠️ absence" if b == "absent" else "⏰ retard", quand(j)), "Le professeur a noté %s %s. Si c’est une erreur, parlez-en avec lui." % ("une absence" if b == "absent" else "un retard", cours))
            else: e, p = ("Appel corrigé", "Tu étais bien présent(e) %s." % cours), ("%s : appel corrigé" % pr, "Votre enfant était bien présent %s." % cours)
            E.G["notifier"]([k], *e, genre="notes")
            if P: E.G["notifier"](P, *p, genre="bilan")
    if CH: en_fond(envoi)
    return n
def appel_supprimer(u, c):
    v = E.sql("select a.id,a.cid,a.jour,a.heure from edt_appel a join classes c on c.id=a.cid where a.id=? and c.prof=?", (E.ent(c.get("id")), u[0])).fetchone()
    if not v: return 404, {"error": "Appel introuvable."}
    AV = dict(E.sql("select uid,etat from edt_absences where aid=?", (v[0],)).fetchall()); E.sql("delete from edt_absences where aid=?", (v[0],)); E.sql("delete from edt_appel where id=?", (v[0],))
    prevenir(classe(u, v[1]), v[2], v[3], AV, {}); return 200, {"ok": True}

# ---------------- Les élèves sans compte ----------------
def noms(u, c):
    r = classe(u, c.get("cid"))
    if not r: return 404, {"error": "Classe introuvable."}
    L = [re.sub(r"\s+", " ", re.sub(r"^\s*\d+\s*[.)\-]?\s*", "", x)).strip()[:60] for x in str(c.get("noms") or "").splitlines()]; L = [x for x in L if len(cle(x)) >= 2 and re.search(r"[^\W\d_]", x)]
    if not L: return 400, {"error": "Écrivez un nom par ligne."}
    deja = {fold(x["nom"]) for x in eleves(r[0])}; n = 0; k = E.sql("select count(*) from edt_eleves_noms where cid=?", (r[0],)).fetchone()[0]
    for x in L:
        if fold(x) in deja: continue
        if k + n >= MAX_NOMS: return 400, {"error": "%d noms ajoutés. La liste est pleine (%d noms au maximum)." % (n, MAX_NOMS)}
        E.sql("insert into edt_eleves_noms(cid,nom) values(?,?)", (r[0], x)); deja.add(fold(x)); n += 1
    return 200, {"ok": True, "ajoutes": n, "deja": len(L) - n}
def mon_nom(u, i): return E.sql("select n.id,n.cid from edt_eleves_noms n join classes c on c.id=n.cid where n.id=? and c.prof=?", (-E.ent(i), u[0])).fetchone()
def nom_supprimer(u, c):
    v = mon_nom(u, c.get("id"))
    if not v: return 404, {"error": "Nom introuvable."}
    for t in ("edt_eval_notes", "edt_absences"): E.sql("delete from %s where uid=?" % t, (-v[0],))
    E.sql("delete from edt_eleves_noms where id=?", (v[0],)); return 200, {"ok": True}
def relier(u, c):
    """L'élève a maintenant un compte : ses notes et ses absences passent du nom écrit à son compte."""
    v = mon_nom(u, c.get("id")); uid = E.ent(c.get("uid"))
    if not v or not E.sql("select 1 from classe_eleves where cid=? and uid=?", (v[1], uid)).fetchone(): return 404, {"error": "Choisissez un élève de la classe."}
    for t in ("edt_eval_notes", "edt_absences"): E.sql("update or ignore %s set uid=? where uid=?" % t, (uid, -v[0])); E.sql("delete from %s where uid=?" % t, (-v[0],))
    E.sql("delete from edt_eleves_noms where id=?", (v[0],))
    for (i,) in E.sql("select e.id from edt_eval e join edt_eval_notes n on n.eid=e.id where e.cid=? and e.publie>0 and n.uid=?", (v[1], uid)).fetchall(): porter(i, uid, True)
    return 200, {"ok": True}
def regler(u, c):
    r = classe(u, c.get("cid")); k = E.ent(c.get("compo"))
    if not r: return 404, {"error": "Classe introuvable."}
    if k not in (1, 2, 3): return 400, {"error": "Choisissez dans la liste."}
    E.sql("insert or replace into edt_cahier_reg(cid,compo) values(?,?)", (r[0], k)); return 200, {"ok": True}
OPS = {"noter": enregistrer, "supprimer": supprimer, "appel": appel, "appel-supprimer": appel_supprimer, "noms": noms, "nom-supprimer": nom_supprimer, "relier": relier, "regler": regler}

# ---------------- Ce que voient l'élève et son parent ----------------
def absences(uid):
    a = MN.annee_de(E.maintenant().date())
    return [{"jour": j, "heure": h, "etat": e, "matiere": m} for j, h, e, m in E.sql("select p.jour,p.heure,b.etat,c.matiere from edt_absences b join edt_appel p on p.id=b.aid join classes c on c.id=p.cid where b.uid=? and p.jour>=? order by p.jour desc,p.heure desc limit 60", (uid, "%d-09-01" % a)).fetchall()]
def parent(uid):
    L = [{"matiere": m, "note": n, "sur": s, "date": d, "titre": t} for m, n, s, d, t in E.sql("select n.matiere,n.note,n.sur,n.date,e.titre from edt_notes n join edt_eval e on e.id=n.eid where n.uid=? and n.annee=? order by n.date desc,n.id desc limit 6", (uid, MN.annee_de(E.maintenant().date()))).fetchall()]
    A = absences(uid); return {"notes": L, "absences": A} if L or A else None

def nettoyer():
    """Après la suppression d'une classe, d'un enseignant ou d'un élève : son cahier disparaît. Les élèves gardent leurs notes, qui deviennent des notes ordinaires."""
    perdu = "not in (select c.id from classes c join users u on u.id=c.prof)"
    E.sql("update edt_notes set eid=0 where eid in (select id from edt_eval where cid %s)" % perdu)
    E.sql("delete from edt_eval_notes where eid in (select id from edt_eval where cid %s)" % perdu); E.sql("delete from edt_absences where aid in (select id from edt_appel where cid %s)" % perdu)
    for t in ("edt_eval", "edt_appel", "edt_cahier_reg", "edt_eleves_noms"): E.sql("delete from %s where cid %s" % (t, perdu))
    for t in ("edt_eval_notes", "edt_absences"): E.sql("delete from %s where uid<0 and -uid not in (select id from edt_eleves_noms)" % t)
