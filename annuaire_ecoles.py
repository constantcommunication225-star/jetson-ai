# -*- coding: utf-8 -*-
"""Jetson AI – ajout A32 : l'annuaire des écoles (région → ville → école).
L'élève choisit son école dans une liste. L'administratrice voit les élèves de chaque école, valide les écoles nouvelles,
importe des listes (CSV) et fusionne les doublons. Aucun appel à l'IA. La liste de départ (lycées publics, source DSPS 2021-2022) est dans ecoles_base.json."""
import os, csv, io, json, re, time, unicodedata
from pathlib import Path
E = None
ICI = Path(__file__).resolve().parent
ROLES = ("eleve", "visiteur")
ATTENTE_PLUS_TARD = 3 * 86400      # « Plus tard » : on ne redemande qu'après 3 jours
TABLES = """create table if not exists edt_annu(id integer primary key autoincrement, region text, ville text, nom text, type text default 'public', source text default 'liste', cle text unique, t real);
create table if not exists edt_annu_eleve(uid integer primary key, ecole integer, libre text default '', region text default '', ville text default '', statut text default 'ok', t real);
create table if not exists edt_annu_meta(k text primary key, v text);
create index if not exists idx_edt_annu_r on edt_annu(region, ville);
create index if not exists idx_edt_annu_e on edt_annu_eleve(ecole);"""

def fold(x):
    s = unicodedata.normalize("NFD", str(x or "").lower().replace("’", "'"))
    return re.sub(r"[^a-z0-9]+", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))
def net(x, n=90): return re.sub(r"\s+", " ", str(x or "")).strip()[:n]
def lire(nom, defaut):
    try: return json.loads((ICI / nom).read_text(encoding="utf8"))
    except Exception: return defaut
def regions_app():
    V = lire("villes_ci.json", {}); return V
def region_de(x):
    """Retrouve l'écriture de l'application pour une région (sans accent, avec ou sans tiret). None si inconnue."""
    f = fold(x); extra = {fold("Abidjan"): "District d'Abidjan", fold("Yamoussoukro"): "District de Yamoussoukro"}
    for k in regions_app():
        if fold(k) == f: return k
    return extra.get(f)
def ville_de(region, x):
    f = fold(x)
    for v in regions_app().get(region, []):
        if fold(v) == f and v != "Autre localité": return v
    return net(x, 60)

def cle(region, ville, nom): return "%s|%s|%s" % (fold(region), fold(ville), fold(nom))
def ajouter(region, ville, nom, type_="public", source="liste"):
    """Retourne l'identifiant, et si l'école existait déjà."""
    nom = net(nom, 100); ville = net(ville, 60)
    if not (region and ville and nom): return None, False
    k = cle(region, ville, nom); r = E.sql("select id from edt_annu where cle=?", (k,)).fetchone()
    if r: return r[0], True
    E.sql("insert or ignore into edt_annu(region,ville,nom,type,source,cle,t) values(?,?,?,?,?,?,?)", (region, ville, nom, "prive" if str(type_).lower().startswith("pr") else "public", source, k, time.time()))
    return E.sql("select id from edt_annu where cle=?", (k,)).fetchone()[0], False

def brancher(g=None):
    """Remplit l'annuaire avec la liste de départ. Refait seulement si le fichier ecoles_base.json a changé : les écoles ajoutées à la main, importées ou choisies par des élèves ne bougent pas."""
    import hashlib
    L = lire("ecoles_base.json", []); v = hashlib.sha1(json.dumps(L, ensure_ascii=False).encode("utf8")).hexdigest()[:16]
    r = E.sql("select v from edt_annu_meta where k='base_v'").fetchone()
    if r and r[0] == v: return
    if r or E.sql("select v from edt_annu_meta where k='base'").fetchone():   # ancienne liste de départ : on retire celles que personne n'a choisies, puis on remet la nouvelle
        E.sql("delete from edt_annu where source='dsps' and id not in (select ecole from edt_annu_eleve where ecole is not null)")
    for x in L:
        try: ajouter(x[0], x[1], x[2], x[3], "dsps")
        except Exception: pass
    E.sql("insert or replace into edt_annu_meta(k,v) values('base_v',?)", (v,))

# ---------------- Côté élève ----------------
def mon(uid):
    r = E.sql("select c.ecole,c.libre,c.statut,c.region,c.ville,a.nom,a.region,a.ville from edt_annu_eleve c left join edt_annu a on a.id=c.ecole where c.uid=?", (uid,)).fetchone()
    if not r: return None
    if r[2] == "ok" and r[5]: return {"statut": "ok", "id": r[0], "nom": r[5], "region": r[6], "ville": r[7]}
    if r[2] == "attente": return {"statut": "attente", "nom": r[1], "region": r[3], "ville": r[4]}
    if r[2] == "aucune": return {"statut": "aucune"}
    return None
def profil(uid):
    r = E.sql("select data from users where id=?", (uid,)).fetchone()
    try: d = json.loads(r[0] or "{}") if r else {}
    except Exception: d = {}
    reg = region_de(d.get("region")) or ""
    return reg, (ville_de(reg, d.get("ville")) if reg and d.get("ville") else "")
def villes_de(region):
    """Les villes de l'application pour cette région, plus celles de l'annuaire. « Autre localité » reste en dernier."""
    L = [v for v in regions_app().get(region, []) if v != "Autre localité"]; vus = {fold(v) for v in L}
    for (v,) in E.sql("select distinct ville from edt_annu where region=? order by ville", (region,)).fetchall():
        if fold(v) not in vus: L.append(v); vus.add(fold(v))
    return sorted(L, key=lambda x: fold(x))
def parler(u, c):
    if u[1] not in ROLES: return 200, {"actif": False}
    op = c.get("op") or "etat"; m = mon(u[0])
    if op == "etat":
        t = E.sql("select t from edt_annu_eleve where uid=? and statut='plus_tard'", (u[0],)).fetchone()
        demander = (not m) and not (t and time.time() - t[0] < ATTENTE_PLUS_TARD)
        return 200, {"actif": True, "mon": m, "demander": demander}
    if op == "voir":
        if "region" in c: reg = region_de(c.get("region")) or ""; ville = net(c.get("ville"), 60)
        else: reg, ville = profil(u[0])
        out = {"actif": True, "mon": m, "regions": sorted(regions_app(), key=lambda x: fold(x)), "region": reg, "ville": ville, "villes": villes_de(reg) if reg else [], "ecoles": []}
        if reg and ville:
            out["ecoles"] = [{"id": r[0], "nom": r[1], "type": r[2]} for r in E.sql("select id,nom,type from edt_annu where region=? and lower(ville)=lower(?) order by nom", (reg, ville)).fetchall()]
        return 200, out
    if op == "plus_tard":
        if m: return 200, {"ok": True}
        E.sql("insert into edt_annu_eleve(uid,statut,t) values(?,?,?) on conflict(uid) do update set statut='plus_tard', t=excluded.t", (u[0], "plus_tard", time.time())); return 200, {"ok": True}
    if op == "choisir":
        if E.G["trop_de_tentatives"](str(u[0]), "annu", 12, 3600): return 429, {"error": "Trop de changements. Réessaie dans une heure."}
        t = time.time(); reg = region_de(c.get("region")) or ""; ville = ville_de(reg, c.get("ville")) if reg else ""
        if c.get("aucune"):
            E.sql("insert into edt_annu_eleve(uid,ecole,libre,region,ville,statut,t) values(?,?,?,?,?,?,?) on conflict(uid) do update set ecole=null, libre='', region=excluded.region, ville=excluded.ville, statut='aucune', t=excluded.t", (u[0], None, "", reg, ville, "aucune", t))
            return 200, {"ok": True, "mon": mon(u[0]), "message": "C’est noté."}
        i = E.ent(c.get("ecole"))
        if i:
            r = E.sql("select id,region,ville from edt_annu where id=?", (i,)).fetchone()
            if not r: return 404, {"error": "Cette école n’existe plus. Choisis-en une autre."}
            E.sql("insert into edt_annu_eleve(uid,ecole,libre,region,ville,statut,t) values(?,?,?,?,?,?,?) on conflict(uid) do update set ecole=excluded.ecole, libre='', region=excluded.region, ville=excluded.ville, statut='ok', t=excluded.t", (u[0], r[0], "", r[1], r[2], "ok", t))
            return 200, {"ok": True, "mon": mon(u[0]), "message": "Ton école est enregistrée."}
        libre = net(c.get("libre"), 80)
        if len(libre) < 3 or not reg or not ville: return 400, {"error": "Écris le nom de ton école, après avoir choisi ta région et ta ville."}
        r = E.sql("select id from edt_annu where region=? and lower(ville)=lower(?) and cle=?", (reg, ville, cle(reg, ville, libre))).fetchone()
        if r:
            E.sql("insert into edt_annu_eleve(uid,ecole,libre,region,ville,statut,t) values(?,?,?,?,?,?,?) on conflict(uid) do update set ecole=excluded.ecole, libre='', region=excluded.region, ville=excluded.ville, statut='ok', t=excluded.t", (u[0], r[0], "", reg, ville, "ok", t))
            return 200, {"ok": True, "mon": mon(u[0]), "message": "Ton école est enregistrée."}
        E.sql("insert into edt_annu_eleve(uid,ecole,libre,region,ville,statut,t) values(?,?,?,?,?,?,?) on conflict(uid) do update set ecole=null, libre=excluded.libre, region=excluded.region, ville=excluded.ville, statut='attente', t=excluded.t", (u[0], None, libre, reg, ville, "attente", t))
        return 200, {"ok": True, "mon": mon(u[0]), "message": "Merci. Ton école sera vérifiée, puis ajoutée à la liste."}
    return 400, {"error": "Demande inconnue."}
def supprimer(uid): E.sql("delete from edt_annu_eleve where uid=?", (uid,))

# ---------------- Côté administratrice ----------------
def _eleves(i):
    out = []
    for r in E.sql("select u.id,u.nom,u.prenoms,u.niveau,u.etudes,u.role from edt_annu_eleve c join users u on u.id=c.uid where c.ecole=? and c.statut='ok' order by u.nom,u.prenoms", (i,)).fetchall():
        out.append({"id": r[0], "nom": r[1] or "", "prenoms": r[2] or "", "niveau": r[3] or "", "etudes": r[4] or "", "role": r[5]})
    return out
def _csv(rows):
    o = io.StringIO(); w = csv.writer(o, delimiter=";"); [w.writerow(r) for r in rows]; return "\ufeff" + o.getvalue()
def _attente():
    A = {}
    for r in E.sql("select uid,libre,region,ville from edt_annu_eleve where statut='attente'").fetchall():
        k = (r[2], r[3], fold(r[1])); a = A.setdefault(k, {"region": r[2], "ville": r[3], "libre": r[1], "n": 0, "noms": {}}); a["n"] += 1; a["noms"][r[1]] = a["noms"].get(r[1], 0) + 1
    return sorted(A.values(), key=lambda a: (-a["n"], a["libre"]))
def importer(texte):
    texte = str(texte or "")[:400000].lstrip("\ufeff"); L = [l for l in texte.splitlines() if l.strip()][:5000]
    if not L: return {"ajoutees": 0, "doublons": 0, "ignorees": [], "erreur": "Rien à importer."}
    sep = ";" if L[0].count(";") >= L[0].count(",") else ","
    a = d = 0; ign = []
    for n, l in enumerate(csv.reader(L, delimiter=sep), 1):
        l = [x.strip() for x in l]
        if len(l) < 3: ign.append("ligne %d : il manque des colonnes" % n); continue
        if n == 1 and fold(l[0]) in ("region", "regions"): continue
        reg = region_de(l[0])
        if not reg: ign.append("ligne %d : région inconnue (%s)" % (n, net(l[0], 30))); continue
        if not (l[1] and l[2]): ign.append("ligne %d : ville ou école vide" % n); continue
        i, deja = ajouter(reg, ville_de(reg, l[1]), l[2], l[3] if len(l) > 3 else "public", "import")
        if i is None: ign.append("ligne %d : ligne vide" % n)
        elif deja: d += 1
        else: a += 1
    return {"ajoutees": a, "doublons": d, "ignorees": ign[:30], "nb_ignorees": len(ign)}
def admin(c, ip):
    e = E.G["admin_auth"](c, ip)
    if e: return e
    op = c.get("op") or "etat"; log = E.G["_log_admin"]
    if op == "etat":
        R = {}
        for r in E.sql("select region,count(*) from edt_annu group by region").fetchall(): R.setdefault(r[0], [0, 0])[0] = r[1]
        for r in E.sql("select a.region,count(*) from edt_annu_eleve c join edt_annu a on a.id=c.ecole where c.statut='ok' group by a.region").fetchall(): R.setdefault(r[0], [0, 0])[1] = r[1]
        att = _attente(); tot = E.sql("select count(*) from users where role in ('eleve','visiteur')").fetchone()[0]
        ok = E.sql("select count(*) from edt_annu_eleve where statut='ok'").fetchone()[0]
        return 200, {"regions": sorted(([k, v[0], v[1]] for k, v in R.items()), key=lambda x: fold(x[0])), "ecoles": sum(v[0] for v in R.values()), "rattaches": ok, "eleves": tot,
                     "attente": sum(a["n"] for a in att), "a_valider": len(att), "aucune": E.sql("select count(*) from edt_annu_eleve where statut='aucune'").fetchone()[0]}
    if op == "region":
        reg = region_de(c.get("region")) or net(c.get("region"), 60); V = {}
        for r in E.sql("select a.id,a.ville,a.nom,a.type,(select count(*) from edt_annu_eleve c where c.ecole=a.id and c.statut='ok') from edt_annu a where a.region=? order by a.ville,a.nom", (reg,)).fetchall():
            V.setdefault(r[1], []).append({"id": r[0], "nom": r[2], "type": r[3], "n": r[4]})
        return 200, {"region": reg, "villes": [[k, v] for k, v in sorted(V.items(), key=lambda x: fold(x[0]))], "toutes_villes": villes_de(reg)}
    if op == "eleves":
        r = E.sql("select id,nom,region,ville,type from edt_annu where id=?", (E.ent(c.get("id")),)).fetchone()
        if not r: return 404, {"error": "École introuvable."}
        return 200, {"ecole": {"id": r[0], "nom": r[1], "region": r[2], "ville": r[3], "type": r[4]}, "eleves": _eleves(r[0])}
    if op == "csv_ecole":
        r = E.sql("select id,nom,region,ville from edt_annu where id=?", (E.ent(c.get("id")),)).fetchone()
        if not r: return 404, {"error": "École introuvable."}
        return 200, {"nom": "eleves-" + re.sub(r"[^A-Za-z0-9]+", "-", r[1]).strip("-")[:40] + ".csv", "csv": _csv([["region", "ville", "ecole", "nom", "prenoms", "niveau", "etudes"]] + [[r[2], r[3], r[1], x["nom"], x["prenoms"], x["niveau"], x["etudes"]] for x in _eleves(r[0])])}
    if op == "csv_tout":
        rows = [["region", "ville", "ecole", "type", "eleves"]]
        for r in E.sql("select a.region,a.ville,a.nom,a.type,(select count(*) from edt_annu_eleve c where c.ecole=a.id and c.statut='ok') from edt_annu a order by a.region,a.ville,a.nom").fetchall(): rows.append(list(r))
        return 200, {"nom": "annuaire-ecoles.csv", "csv": _csv(rows)}
    if op == "attente": return 200, {"liste": _attente()}
    if op == "valider":
        reg = region_de(c.get("region")) or ""; ville = net(c.get("ville"), 60); libre = net(c.get("libre"), 80); i = E.ent(c.get("ecole"))
        if i:
            if not E.sql("select 1 from edt_annu where id=?", (i,)).fetchone(): return 404, {"error": "École introuvable."}
        else:
            nom = net(c.get("nom") or libre, 100); i, _ = ajouter(reg, ville, nom, c.get("type") or "public", "eleve")
            if not i: return 400, {"error": "Il manque la région, la ville ou le nom."}
        n = E.sql("update edt_annu_eleve set ecole=?, libre='', statut='ok' where statut='attente' and region=? and lower(ville)=lower(?) and lower(libre)=lower(?)", (i, reg, ville, libre)).rowcount
        log(ip, "ecole-valider", "ecole %d" % i, "%d élèves" % n); return 200, {"message": "%d élève%s rattaché%s." % (n, "s" if n > 1 else "", "s" if n > 1 else ""), "id": i}
    if op == "rejeter":
        reg = region_de(c.get("region")) or ""; n = E.sql("delete from edt_annu_eleve where statut='attente' and region=? and lower(ville)=lower(?) and lower(libre)=lower(?)", (reg, net(c.get("ville"), 60), net(c.get("libre"), 80))).rowcount
        log(ip, "ecole-rejeter", "", "%d élèves" % n); return 200, {"message": "%d élève%s devra choisir à nouveau." % (n, "s" if n > 1 else "")}
    if op == "ajouter":
        reg = region_de(c.get("region")) or ""
        if not reg: return 400, {"error": "Choisis une région."}
        i, deja = ajouter(reg, ville_de(reg, c.get("ville")), c.get("nom"), c.get("type") or "public", "admin")
        if not i: return 400, {"error": "Il manque la ville ou le nom."}
        log(ip, "ecole-ajouter", "ecole %d" % i); return 200, {"message": "Cette école était déjà dans la liste." if deja else "École ajoutée.", "id": i}
    if op == "importer":
        r = importer(c.get("texte")); log(ip, "ecole-importer", "", "%d ajoutées" % r["ajoutees"]); return 200, r
    if op == "renommer":
        i = E.ent(c.get("id")); nom = net(c.get("nom"), 100); r = E.sql("select region,ville from edt_annu where id=?", (i,)).fetchone()
        if not r or len(nom) < 3: return 400, {"error": "Nom trop court ou école introuvable."}
        k = cle(r[0], r[1], nom); x = E.sql("select id from edt_annu where cle=? and id!=?", (k, i)).fetchone()
        if x: return 400, {"error": "Une école porte déjà ce nom dans cette ville. Utilise « Fusionner »."}
        E.sql("update edt_annu set nom=?, cle=? where id=?", (nom, k, i)); log(ip, "ecole-renommer", "ecole %d" % i); return 200, {"message": "Nom changé."}
    if op == "fusionner":
        a, b = E.ent(c.get("id")), E.ent(c.get("vers"))
        if not a or not b or a == b or not E.sql("select 1 from edt_annu where id=?", (b,)).fetchone() or not E.sql("select 1 from edt_annu where id=?", (a,)).fetchone(): return 400, {"error": "Choisis deux écoles différentes."}
        n = E.sql("update edt_annu_eleve set ecole=? where ecole=?", (b, a)).rowcount; E.sql("delete from edt_annu where id=?", (a,)); log(ip, "ecole-fusionner", "ecole %d" % a, "vers %d" % b)
        return 200, {"message": "Fusionnées : %d élève%s déplacé%s." % (n, "s" if n > 1 else "", "s" if n > 1 else "")}
    if op == "supprimer":
        i = E.ent(c.get("id"))
        if E.sql("select 1 from edt_annu_eleve where ecole=?", (i,)).fetchone(): return 400, {"error": "Des élèves sont dans cette école. Fusionne-la avec une autre d’abord."}
        E.sql("delete from edt_annu where id=?", (i,)); log(ip, "ecole-supprimer", "ecole %d" % i); return 200, {"message": "École retirée de la liste."}
    return 400, {"error": "Demande inconnue."}

# ---------------- A37 : région -> ville -> école OBLIGATOIRES à l'inscription de l'élève ----------------
def liste(c, ip):
    """Liste des écoles d'une ville, pour le formulaire d'inscription (la personne n'est pas encore connectée)."""
    if E.G["trop_de_tentatives"](ip, "annuliste", 240, 3600): return 429, {"error": "Trop de demandes. Réessaie plus tard."}
    reg = region_de(c.get("region")) or ""; ville = ville_de(reg, c.get("ville")) if reg else ""
    if not reg or not ville: return 200, {"ecoles": []}
    return 200, {"ecoles": [{"id": i, "nom": n, "type": t} for i, n, t in E.sql("select id,nom,type from edt_annu where region=? and lower(ville)=lower(?) order by nom limit 600", (reg, ville)).fetchall()]}
def imposer(g):
    """Après l'inscription d'un élève, son école (choisie dans le formulaire) est enregistrée tout de suite. Le formulaire ne s'envoie pas sans région, ville et école."""
    ins0 = g["inscrire"]
    def inscrire(c, ip):
        d0 = c.get("data") if isinstance(c.get("data"), dict) else {}
        if c.get("role") == "eleve" and not os.environ.get("EDT_ECOLE_LAX"):      # A47 : l'école se choisit À l'inscription, le serveur ne laisse plus passer sans
            e0 = str(d0.get("ecole") or "").strip(); l0 = str(d0.get("ecole_libre") or "").strip()
            if not e0 or (e0 == "__autre" and len(l0) < 3) or not str(d0.get("region") or "").strip() or not str(d0.get("ville") or "").strip():
                return 400, {"error": "Choisis ton école : d'abord Public ou Privé, puis ta région, ta ville, et ton école."}
        r = ins0(c, ip)
        try:
            d = c.get("data") or {}
            if r[0] == 200 and c.get("role") == "eleve" and isinstance(d, dict) and (d.get("ecole") or d.get("ecole_libre")):
                u = E.sql("select * from users where role='eleve' and cle=? order by id desc limit 1", (g["hcle"]("eleve", str(d.get("matricule", "")).strip()[:40]),)).fetchone()
                if u: parler(u, {"op": "choisir", "ecole": d.get("ecole"), "libre": d.get("ecole_libre"), "region": d.get("region"), "ville": d.get("ville")})
        except Exception: pass
        return r
    g["inscrire"] = inscrire

def lien_admin(g):
    H = g["H"]; envoyer0 = H.envoyer
    def envoyer(self, code, data, ctype="application/json; charset=utf-8", *a, **k):
        if code == 200 and ctype.startswith("text/html") and self.command == "GET" and self.path.split("?")[0] == g["ADMIN_PATH"] and isinstance(data, bytes) and b"</body>" in data:
            i = data.rindex(b"</body>"); data = data[:i] + LIEN.encode("utf8") + data[i:]
        return envoyer0(self, code, data, ctype, *a, **k)
    H.envoyer = envoyer
LIEN = r"""<div id="anl" style="position:fixed;right:12px;bottom:12px;z-index:50;font:600 15px system-ui"><div id="anlm" hidden style="background:#fff;border:1px solid #9fb8aa;border-radius:14px;padding:6px;margin-bottom:8px;box-shadow:0 4px 14px rgba(0,0,0,.25);min-width:230px"><a href="/admin-ecoles" style="display:block;padding:12px 14px;min-height:44px;box-sizing:border-box;color:#0c3422;text-decoration:none">🏫 Écoles</a><a href="/admin-packs" style="display:block;padding:12px 14px;min-height:44px;box-sizing:border-box;color:#0c3422;text-decoration:none">💰 Packs et prix</a><a href="/admin-relance" style="display:block;padding:12px 14px;min-height:44px;box-sizing:border-box;color:#0c3422;text-decoration:none">📣 Relancer</a><a id="anla" href="/admin-agent" style="display:block;padding:12px 14px;min-height:44px;box-sizing:border-box;color:#0c3422;text-decoration:none">🔑 Agent d’accès</a><a id="anlp" href="/admin-donnees" style="display:block;padding:12px 14px;min-height:44px;box-sizing:border-box;color:#0c3422;text-decoration:none">🛡️ Protection des données</a></div><button id="anlb" type="button" aria-expanded="false" style="display:block;margin-left:auto;min-height:48px;border:0;border-radius:12px;padding:0 16px;background:#0c3422;color:#fff;font:600 15px system-ui;box-shadow:0 2px 8px rgba(0,0,0,.3)">🧰 Outils</button></div><style>#pdl,#agl{display:none!important}</style><script>(function(){var b=document.getElementById('anlb'),m=document.getElementById('anlm');if(!b)return;b.onclick=function(e){e.stopPropagation();m.hidden=!m.hidden;b.setAttribute('aria-expanded',String(!m.hidden))};document.addEventListener('click',function(){m.hidden=true;b.setAttribute('aria-expanded','false')});function sy(){var al=0;[['agl','anla'],['pdl','anlp']].forEach(function(p){var o=document.getElementById(p[0]),q=document.getElementById(p[1]);if(o&&q&&o.style.background){al=1;q.textContent=o.textContent;q.style.color='#b3261e'}});b.style.background=al?'#b3261e':'#0c3422';b.textContent=al?'🧰 Outils ⚠️':'🧰 Outils'}sy();setInterval(sy,2000)})()</script>"""
PAGE = r"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Écoles – Jetson AI</title><style>
body{margin:0;background:#f3f7f4;color:#10231a;font:16px/1.5 system-ui,Arial,sans-serif}main{max-width:720px;margin:0 auto;padding:20px 16px 70px}h1{font-size:24px;margin:6px 0 14px}h2{font-size:18px;margin:0 0 8px}.b{background:#fff;border:1px solid #cfe0d6;border-radius:14px;padding:14px;margin:0 0 12px}.o{border-left:6px solid #f28000}.v{border-left:6px solid #128048}
button,a.w{display:inline-block;min-height:44px;box-sizing:border-box;border:0;border-radius:12px;padding:10px 14px;font:600 15px/22px system-ui;background:#128048;color:#fff;cursor:pointer;margin:4px 6px 4px 0;text-decoration:none}button.s,a.w{background:#fff;color:#10231a;border:1px solid #9fb8aa}button.r{background:#b3261e}button:disabled{opacity:.5}
input,select,textarea{min-height:44px;width:100%;box-sizing:border-box;border:1px solid #9fb8aa;border-radius:10px;padding:8px 12px;font:16px system-ui;margin:4px 0;background:#fff}textarea{min-height:140px;font:16px ui-monospace,monospace}label{display:block;margin:8px 0;font-weight:600}
.l{display:flex;flex-wrap:wrap;gap:4px 10px;justify-content:space-between;align-items:center;border-top:1px solid #dfe9e3;padding:8px 0}.m{color:#4a6256;font-size:14px}.rr{color:#b3261e;font-weight:600}.n{font-weight:700;color:#128048}details{border-top:1px solid #dfe9e3;padding:6px 0}summary{cursor:pointer;font-weight:600;min-height:36px}</style></head><body><main><p><a href="/admin">← Administration</a></p><h1>Écoles</h1><div id="z"><form class="b" id="f"><label>Ton code administrateur<input type="password" id="c" autocomplete="current-password" required></label><p><button>Ouvrir</button></p><p id="e" role="alert" class="rr"></p></form></div></main><script>
(function(){var C='',Z=document.getElementById('z'),S={},msg='',err='',pm='';
function E(s){var d=document.createElement('i');d.textContent=s==null?'':s;return d.innerHTML}
function api(o){o.code=C;return fetch('/api/admin/ecoles',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)}).then(function(r){return r.json().then(function(j){return{ok:r.ok,j:j}})}).catch(function(){return{ok:false,j:{error:'Pas de connexion. Réessaie.'}}})}
function top(){return(msg?'<p role="status"><b>'+E(msg)+'</b></p>':'')+(err?'<p role="alert" class="rr">'+E(err)+'</p>':'')}
function pl(n,a,b){return n+' '+(n>1?b:a)}
function accueil(){api({op:'etat'}).then(function(x){if(!x.ok){err=x.j.error;return}S.e=x.j;S.v='home';dessiner()})}
function dessiner(){var e=S.e,h='';
if(S.v==='home'){
h+=top()+'<div class="b v"><h2>'+pl(e.ecoles,'école','écoles')+' dans la liste</h2><p>'+e.rattaches+' élève'+(e.rattaches>1?'s':'')+' sur '+e.eleves+' ont choisi leur école.'+(e.aucune?' '+e.aucune+' sans école (candidats libres).':'')+'</p><button class="s" data-a="importer">📥 Importer une liste</button><button class="s" data-a="ajouter">➕ Ajouter une école</button><button class="s" data-a="tout">⬇️ Télécharger la liste</button></div>';
if(e.a_valider)h+='<div class="b o"><h2>⏳ '+pl(e.a_valider,'école à vérifier','écoles à vérifier')+'</h2><p class="m">'+pl(e.attente,'élève a écrit','élèves ont écrit')+' le nom de son école.</p><button data-a="attente">Vérifier</button></div>';
h+='<div class="b"><h2>Régions</h2>'+e.regions.map(function(r){return'<div class="l"><button class="s" data-a="region" data-v="'+E(r[0])+'">'+E(r[0])+'</button><span class="m">'+pl(r[1],'école','écoles')+' · '+pl(r[2],'élève','élèves')+'</span></div>'}).join('')+'</div>'}
else if(S.v==='region'){var R=S.r;h+=top()+'<p><button class="s" data-a="home">← Retour</button></p><h2>'+E(R.region)+'</h2>'+(R.villes.length?R.villes.map(function(v){return'<div class="b"><details><summary>'+E(v[0])+' <span class="m">· '+pl(v[1].length,'école','écoles')+'</span></summary>'+v[1].map(function(s){return'<div class="l"><span>'+E(s.nom)+(s.type==='prive'?' <span class="m">(privé)</span>':'')+'</span><span><span class="n">'+pl(s.n,'élève','élèves')+'</span> <button class="s" data-a="ecole" data-v="'+s.id+'">Ouvrir</button></span></div>'}).join('')+'</details></div>'}).join(''):'<p class="m">Aucune école dans cette région.</p>')}
else if(S.v==='ecole'){var K=S.k,I=K.ecole;h+=top()+'<p><button class="s" data-a="region" data-v="'+E(I.region)+'">← '+E(I.region)+'</button></p><div class="b"><h2>'+E(I.nom)+'</h2><p class="m">'+E(I.ville)+' · '+E(I.region)+' · '+(I.type==='prive'?'privé':'public')+'</p><p class="n">'+pl(K.eleves.length,'élève','élèves')+'</p>'+K.eleves.map(function(x){return'<div class="l"><span>'+E(x.prenoms+' '+x.nom)+'</span><span class="m">'+E(x.etudes||x.niveau)+'</span></div>'}).join('')+(K.eleves.length?'<button class="s" data-a="csv" data-v="'+I.id+'">⬇️ Télécharger les élèves</button>':'')+'</div>'+
'<div class="b"><h2>Corriger</h2><label>Nom de l’école<input id="nn" value="'+E(I.nom)+'" maxlength="100"></label><button data-a="renommer">Changer le nom</button>'+
(K.autres.length?'<label>Même école qu’une autre ? Fusionner dans :<select id="fu">'+K.autres.map(function(s){return'<option value="'+s.id+'">'+E(s.ville+' – '+s.nom)+'</option>'}).join('')+'</select></label><button class="s" data-a="fusionner">Fusionner (les élèves sont déplacés)</button>':'')+
(K.eleves.length?'':'<button class="r" data-a="supprimer">Retirer cette école</button>')+'</div>'}
else if(S.v==='attente'){h+=top()+'<p><button class="s" data-a="home">← Retour</button></p><h2>Écoles à vérifier</h2>'+(S.l.length?S.l.map(function(a,i){return'<div class="b o"><p><b>'+E(a.libre)+'</b><br><span class="m">'+E(a.ville)+' · '+E(a.region)+' · '+pl(a.n,'élève','élèves')+'</span></p><label class="m">Type<select id="ty'+i+'"><option value="public">Public</option><option value="prive"'+(/priv/i.test(a.libre)?' selected':'')+'>Privé</option></select></label><button data-a="ok" data-v="'+i+'">✅ Ajouter à la liste</button><button class="s" data-a="lier" data-v="'+i+'">Déjà dans la liste…</button><button class="s r" data-a="non" data-v="'+i+'">Refuser</button></div>'}).join(''):'<p class="m">Rien à vérifier.</p>')}
else if(S.v==='lier'){var a=S.l[S.i];h+=top()+'<p><button class="s" data-a="attente">← Retour</button></p><div class="b"><h2>« '+E(a.libre)+' » est la même école que :</h2>'+(S.pr.length?'<label><select id="li">'+S.pr.map(function(s){return'<option value="'+s.id+'">'+E(s.nom)+'</option>'}).join('')+'</select></label><button data-a="lier2">Rattacher ses élèves</button>':'<p class="m">Aucune école dans la ville '+E(a.ville)+'.</p>')+'</div>'}
else if(S.v==='importer'){h+=top()+'<p><button class="s" data-a="home">← Retour</button></p><div class="b"><h2>Importer une liste</h2><p class="m">Colle les lignes du fichier de ChatGPT : <b>region;ville;ecole;type;confiance</b>. La première ligne (titres) est facultative. Les écoles déjà présentes ne sont pas doublées.</p><textarea id="tx" placeholder="Grands-Ponts;Dabou;Collège Exemple;prive;sur"></textarea><button data-a="imp">Importer</button>'+(S.imp?'<p><b>'+S.imp.ajoutees+' ajoutée'+(S.imp.ajoutees>1?'s':'')+'</b>, '+S.imp.doublons+' déjà présente'+(S.imp.doublons>1?'s':'')+(S.imp.nb_ignorees?', <span class="rr">'+S.imp.nb_ignorees+' ligne'+(S.imp.nb_ignorees>1?'s':'')+' refusée'+(S.imp.nb_ignorees>1?'s':'')+'</span>':'')+'.</p>'+(S.imp.ignorees.length?'<ul class="m">'+S.imp.ignorees.map(function(x){return'<li>'+E(x)+'</li>'}).join('')+'</ul>':''):'')+'</div>'}
else if(S.v==='ajouter'){h+=top()+'<p><button class="s" data-a="home">← Retour</button></p><div class="b"><h2>Ajouter une école</h2><label>Région<select id="ar">'+S.e.regions.map(function(r){return'<option>'+E(r[0])+'</option>'}).join('')+'</select></label><label>Ville<input id="av" maxlength="60"></label><label>Nom de l’école<input id="an" maxlength="100"></label><label>Type<select id="at"><option value="public">Public</option><option value="prive">Privé</option></select></label><button data-a="aj">Ajouter</button></div>'}
Z.innerHTML=h;scrollTo(0,0)}
function go(o,ok){msg=pm;pm='';err='';return api(o).then(function(x){if(!x.ok){err=x.j.error||'Erreur';dessiner();return}if(x.j.message)pm=x.j.message;ok(x.j)})}
function tel(nom,csv){var b=new Blob([csv],{type:'text/csv;charset=utf-8'}),a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=nom;document.body.appendChild(a);a.click();setTimeout(function(){a.remove()},500)}
function region(r){go({op:'region',region:r},function(j){S.r=j;S.v='region';dessiner()})}
function ecole(i){api({op:'eleves',id:i}).then(function(x){if(!x.ok){err=x.j.error;dessiner();return}var k=x.j;go({op:'region',region:k.ecole.region},function(j){var au=[];j.villes.forEach(function(v){v[1].forEach(function(s){if(s.id!==k.ecole.id)au.push({id:s.id,ville:v[0],nom:s.nom})})});k.autres=au;S.k=k;S.v='ecole';dessiner()})})}
function attente(){go({op:'attente'},function(j){S.l=j.liste;S.v='attente';dessiner()})}
function etat(){go({op:'etat'},function(j){S.e=j;S.v='home';dessiner()})}
document.getElementById('f').onsubmit=function(e){e.preventDefault();C=document.getElementById('c').value;api({op:'etat'}).then(function(x){if(!x.ok){document.getElementById('e').textContent=x.j.pas_configure?'Crée d’abord ton code dans la page d’administration.':x.j.error;return}S.e=x.j;S.v='home';dessiner()})};
Z.addEventListener('click',function(ev){var b=ev.target.closest('button');if(!b||!b.dataset.a)return;var a=b.dataset.a,v=b.dataset.v;
if(a==='home')etat();else if(a==='region')region(v);else if(a==='ecole')ecole(+v);else if(a==='attente')attente();
else if(a==='importer'){S.imp=null;S.v='importer';msg=err='';dessiner()}else if(a==='ajouter'){S.v='ajouter';msg=err='';dessiner()}
else if(a==='tout')go({op:'csv_tout'},function(j){tel(j.nom,j.csv)});else if(a==='csv')go({op:'csv_ecole',id:+v},function(j){tel(j.nom,j.csv)});
else if(a==='imp'){var t=document.getElementById('tx').value;go({op:'importer',texte:t},function(j){S.imp=j;msg=j.erreur||'';dessiner()})}
else if(a==='aj')go({op:'ajouter',region:document.getElementById('ar').value,ville:document.getElementById('av').value,nom:document.getElementById('an').value,type:document.getElementById('at').value},function(j){etat()});
else if(a==='renommer')go({op:'renommer',id:S.k.ecole.id,nom:document.getElementById('nn').value},function(j){ecole(S.k.ecole.id)});
else if(a==='fusionner'){var s=document.getElementById('fu');if(s&&confirm('Fusionner « '+S.k.ecole.nom+' » dans l’école choisie ? Les élèves sont déplacés et cette école disparaît de la liste.'))go({op:'fusionner',id:S.k.ecole.id,vers:+s.value},function(j){region(S.k.ecole.region)})}
else if(a==='supprimer'){if(confirm('Retirer cette école de la liste ?'))go({op:'supprimer',id:S.k.ecole.id},function(j){region(S.k.ecole.region)})}
else if(a==='ok'){var q=S.l[+v];go({op:'valider',region:q.region,ville:q.ville,libre:q.libre,nom:q.libre,type:document.getElementById('ty'+v).value},function(j){attente()})}
else if(a==='non'){var q2=S.l[+v];if(confirm('Refuser « '+q2.libre+' » ? Les élèves devront choisir à nouveau.'))go({op:'rejeter',region:q2.region,ville:q2.ville,libre:q2.libre},function(j){attente()})}
else if(a==='lier'){S.i=+v;var q3=S.l[S.i];go({op:'region',region:q3.region},function(j){var pr=[];j.villes.forEach(function(x){if(x[0].toLowerCase()===q3.ville.toLowerCase())pr=x[1]});S.pr=pr;S.v='lier';dessiner()})}
else if(a==='lier2'){var q4=S.l[S.i];go({op:'valider',region:q4.region,ville:q4.ville,libre:q4.libre,ecole:+document.getElementById('li').value},function(j){attente()})}});
})();
</script></body></html>
"""
