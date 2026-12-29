# -*- coding: utf-8 -*-
"""Jetson AI – ajout A12 : étudier sans connexion. Aucun appel à l'IA, aucun crédit.
Quand l'élève a du réseau, son téléphone reçoit un « sac » : son programme, ses exercices des 7 prochains jours (avec les corrigés, cachés jusqu'à la fin) et la liste de ses leçons.
Sans réseau, il étudie avec ce sac. Au retour du réseau, le téléphone envoie seulement « telle séance préparée : commencée à…, finie à… ».
Le contenu des exercices reste celui que le serveur a préparé (table edt_hors) : le téléphone ne peut pas en inventer."""
import datetime, gzip, hashlib, json, re
E = MC = MN = MP = BI = CA = None      # posés au branchement
JOURS = 7                          # séances préparées d'avance
TABLES = """create table if not exists edt_hors(uid integer, cle text, jour text, creneau integer, matiere text, data text, cree real, primary key(uid, cle));"""
def empreinte(x): return hashlib.sha1(json.dumps(x, ensure_ascii=False, sort_keys=True).encode("utf8")).hexdigest()[:12]

# ---------------- Texte des leçons (celui des cours déjà présents dans Jetson AI) ----------------
_COURS = {}
def _index():
    for d in E.G.get("DOCS", []):
        if d["type"] in ("cours", "fiche_lecon"): _COURS.setdefault((d["niveau"], d["matiere"], d["lecon"]), []).append(d)
def _coller(T):
    """Les extraits se recouvrent : la fin de l'un est répétée au début du suivant. On enlève la répétition."""
    R = []
    for t in T:
        L = [x.rstrip() for x in t.split("\n")]; n = 0
        for k in range(min(len(L), len(R), 40), 0, -1):
            if R[-k:] == L[:k]: n = k; break
        if not n and R and L and len(L[0]) > 15 and R[-1].endswith(L[0]): n = 1
        if not n and R:              # recouvrement au milieu d'une ligne
            fin = R[-1]
            for k in range(min(len(fin), len(L[0])), 14, -1):
                if fin.endswith(L[0][:k]): R[-1] = fin + L[0][k:]; n = 1; break
        R += L[n:]
    return R
_ENTETE = re.compile(r"^(\d{1,3}|code\s*:?|coll[eè]ge|lyc[eé]e|c[oô]te d.ivoire.*|mon [eé]cole [aà] la maison|.{0,60}[eé]cole num[eé]rique.{0,20}|discipline\s*:.{0,40}|dur[eé]e\s*:.*|page \d+.*|\d+\s*/\s*\d+)$", re.I)
_TITRE = re.compile(r"^((?:[IVX]{1,4}|[A-H]|\d{1,2}(?:[.\-]\d{1,2}){0,2})\s*[.)\-–:/]\s*.{2,110}|(?:exercices?|corrig[eé]|activit[eé]|situation|le[cç]on|conclusion|introduction|r[eé]sum[eé]|remarques?|d[eé]finitions?|propri[eé]t[eé]s?|exemples?|document|consigne|synth[eè]se)\b.{0,70})$", re.I)
_CLASSE = re.compile(r"^(niveau\s*:?\s*|classe\s*(de|:)?\s*)?([3-6]\s*(e|è|[eè]me)|2\s*nde|1\s*[eè]re|tle|terminale|seconde|premi[eè]re|troisi[eè]me|quatri[eè]me|cinqui[eè]me|sixi[eè]me)(\s+[A-D]\d?)?$", re.I)
_MATHS = re.compile(r"[\U0001D400-\U0001D7FF]")
_FAIT = {}
def texte_lecon(niveau, matiere, x):
    """{"t": lignes, "h": empreinte, "scan": texte lu automatiquement ?, "maths": formules abîmées possibles ?} ou None."""
    c = (niveau, matiere, x["id"])
    if c in _FAIT: return _FAIT[c]
    if not _COURS: _index()
    S = {}
    for k in x["k"]:
        for d in _COURS.get((niveau, matiere, k), []): S.setdefault(d["source"], []).append(d)
    part = lambda s: 1 if s.startswith("Manuels/") else 2 if s.startswith("Fiches de le") else 0
    # le cours de l'École numérique d'abord ; sinon le manuel ; sinon la fiche du professeur
    g = min((part(s) for s in S), default=None); choix = [s for s in S if part(s) == g]
    if g == 0: choix = [max(choix, key=lambda s: sum(len(d["texte"]) for d in S[s]))]
    L, scan = [], g == 1
    for s in choix:
        D = sorted(S[s], key=lambda d: d["id"]); T = []
        if any(d["type"] == "cours" for d in D): D = [d for d in D if d["type"] == "cours"]  # V80 : pas deux fois le même cours
        for d in D:
            t = re.sub(r"^\[Cours : [^\n]*, partie \d+ sur \d+\]\s*", "", d["texte"])
            if re.match(r"\s*\[[^\]]*(lu automatiquement|reconnaissance de caract)[^\]]*\]", t): scan = True; t = re.sub(r"^\s*\[[^\]]*\]\s*", "", t)
            T.append(t)
        L += _coller(T) + [""]
    R = []
    for l in L:
        l = re.sub(r"\s+", " ", l).strip()
        if not l or _ENTETE.match(l): continue
        if len(R) < 5 and (_CLASSE.match(l) or E.txt(l, 40).lower().replace("é", "e").replace("-", " ") in (matiere.lower().replace("é", "e").replace("-", " "), "mathematiques", "histoire", "geographie")): continue
        if _TITRE.match(l): R.append("# " + l); continue
        # une phrase coupée par la mise en page est recollée
        if R and not R[-1].startswith("# ") and len(R[-1]) > 45 and not re.search(r"[.:;?!»]$", R[-1]) and re.match(r"[a-zà-ÿ(,«]", l) and not _MATHS.search(l + R[-1]): R[-1] += " " + l
        else: R.append(l)
    r = None
    if sum(len(l) for l in R) >= 300: r = {"t": R, "scan": scan, "maths": bool(_MATHS.search("".join(R))) or matiere in ("Mathématiques", "Physique-Chimie")}; r["h"] = empreinte(r["t"]); r["o"] = len(gzip.compress("\n".join(R).encode("utf8"), 6))
    _FAIT[c] = r; return r
def lecon(u, i):
    n, s = E.niveau_de(u), E.serie_de(u)
    for m in MP.LECONS.get(n, {}):
        for x in MP.lecons(n, m, s):
            if x["id"] == i:
                t = texte_lecon(n, m, x)
                return (200, {"id": i, "matiere": m, "titre": x["t"], **t}) if t else (404, {"error": "Le texte de cette leçon n’est pas encore dans Jetson AI."})
    return 404, {"error": "Leçon introuvable."}
def liste_lecons(u):
    """Toutes les leçons lisibles de la classe. « auto » : la leçon en cours et la suivante, gardées d'office dans le téléphone."""
    n, s = E.niveau_de(u), E.serie_de(u); R = []
    for m in E.matieres_de(u):
        if m not in MP.LECONS.get(n, {}): continue
        e = MP.etat(u[0], n, m, s); auto = set()
        for f, k in e["marques"].items():
            L = [x["id"] for x in e["L"] if x["f"] == f]
            if k["lecon"] in L: j = L.index(k["lecon"]); auto |= set(L[j:j + 2])
        for x in e["L"]:
            t = texte_lecon(n, m, x)
            if t: R.append({"id": x["id"], "matiere": m, "fil": x["f"], "titre": x["t"], "h": t["h"], "o": t["o"], "auto": 1 if x["id"] in auto else 0, "faite": 1 if x["id"] in e["faites"] else 0})
    return R

# ---------------- Séances préparées d'avance ----------------
def preparer(u):
    """{"date|créneau": séance avec corrigés}. Une séance déjà commencée est donnée telle quelle ; les autres sont préparées une seule fois, et refaites si l'élève a avancé dans ses leçons."""
    n, s = E.niveau_de(u), E.serie_de(u); auj = E.maintenant().date(); C = [x for x in E.creneaux(u[0]) if x["type"] == "etude"]; O, vus, etats = {}, {}, {}
    for k in range(JOURS):
        d = auj + datetime.timedelta(days=k); R = MC.liste(u[0], d, d); J = d.isoformat()
        for x in sorted((R if any(r["blanc"] for r in R) else [c for c in C if c["jour"] == d.weekday()] + R), key=lambda x: x["debut"]):
            m, cr = x["matiere"], x["id"]
            if x.get("blanc"): continue           # l'examen blanc est composé par Jetson AI : il demande le réseau
            r = E.sql("select %s from edt_seances where uid=? and jour=? and creneau=?" % E.CH, (u[0], J, cr)).fetchone() if k == 0 else None
            if r:
                q = E.seance_json(r); dd = json.loads(r[4]); q["exos"] = [dict(a, r=b["r"], ref=b["ref"]) for a, b in zip(q["exos"], dd["exos"])]; O[J + "|" + str(cr)] = q; continue
            if m not in etats:
                e = MP.etat(u[0], n, m, s); f = CA.cahier(u, m)[0] if CA.fiche(u[0]) else next(iter(e["marques"]), e["fils"][0]); etats[m] = (f, empreinte([n, s, f, sorted(e["faites"]), {a: [b["lecon"], b["partie"]] for a, b in e["marques"].items()}])); vus[m] = E.vus_de(u[0], m)
            f, sig = etats[m]; cle = "%s|%s|%s|%s" % (J, cr, sig, empreinte(m)[:4])
            q = E.sql("select data from edt_hors where uid=? and cle=?", (u[0], cle)).fetchone()
            if q: dd = json.loads(q[0])
            else:
                dd = MP.fabriquer(u[0], n, m, s, f, E.BANQUE, vus[m], "h|%s|%s" % (u[0], cle), cr < 0)
                if CA.fiche(u[0]): dd["cand"] = CA.pour_seance(u, m)[1]
                E.sql("insert or replace into edt_hors(uid,cle,jour,creneau,matiere,data,cree) values(?,?,?,?,?,?,?)", (u[0], cle, J, cr, m, json.dumps(dd, ensure_ascii=False), E.time.time()))
            vus[m] = vus[m] + [y["ref"] for y in dd["exos"]]
            O[J + "|" + str(cr)] = {"id": 0, "cle": cle, "jour": J, "creneau": cr, "matiere": m, "fini": False, "guide": dd.get("guide"), "marque": dd.get("marque"), **({"cand": dd["cand"]} if dd.get("cand") else {}), "blanc": None, "exos": [{"lecon": y["lecon"], "genre": y.get("genre", ""), "d": y["d"], "q": y["q"], "r": y["r"], "ref": y["ref"]} for y in dd["exos"]]}
    E.sql("delete from edt_hors where uid=? and jour<?", (u[0], (auj - datetime.timedelta(days=21)).isoformat()))
    return O
def sac(u, h=""):
    T = E.tableau(u); S = preparer(u); L = liste_lecons(u); B = BI.ecran(u)
    fixe = {k: v for k, v in T.items() if k not in ("heure", "due")}; e = empreinte([fixe, S, L, B])
    if h == e: return {"pareil": 1, "h": e}
    return {"h": e, "uid": u[0], "prenom": E.prenom(u[4], u[3]) if len(u) > 4 else "", "fait": T["aujourdhui"] + "T" + T["heure"], "tableau": T, "seances": S, "lecons": L, "bilan": B}

def synchroniser(u, c):
    """Ce que l'élève a fait sans réseau. Rejouer deux fois le même envoi ne change rien."""
    n = E.maintenant(); t0 = E.time.time(); J = n.date().isoformat(); vieux = (n.date() - datetime.timedelta(days=21)).isoformat(); pris, semaines = 0, set()
    S = c.get("seances"); A = c.get("agenda")
    for x in (S if isinstance(S, list) else [])[:60]:
        if not isinstance(x, dict): continue
        try: deb, fin = float(x.get("debut") or 0), float(x.get("fin") or 0)
        except Exception: continue
        if not (0 <= deb < 1e11 and 0 <= fin < 1e11): continue
        if x.get("id"):                      # séance commencée avec le réseau, terminée sans
            r = E.sql("select jour from edt_seances where id=? and uid=? and fin=0", (E.ent(x["id"]), u[0])).fetchone()
            if r and fin: E.sql("update edt_seances set fin=? where id=? and uid=? and fin=0", (min(fin, t0), E.ent(x["id"]), u[0])); pris += 1; semaines.add(r[0])
            continue
        r = E.sql("select jour,creneau,matiere,data from edt_hors where uid=? and cle=?", (u[0], E.txt(x.get("cle"), 80))).fetchone()
        if not r or not vieux <= r[0] <= J: continue
        j0 = datetime.datetime.fromisoformat(r[0]).replace(tzinfo=datetime.timezone.utc).timestamp(); deb = min(max(deb, j0), t0); fin = min(max(fin, deb), t0) if fin else 0
        d = json.loads(r[3]); P = {E.txt(p, 200) for p in (x.get("pasvu") if isinstance(x.get("pasvu"), list) else [])[:5]}
        for y in d["exos"]:                  # « On n'a pas encore vu ça »
            if y["ref"] in P: E.sql("insert or replace into edt_pasvu(uid,ref,toujours) values(?,?,?)", (u[0], y["ref"], 1 if y.get("genre", "revision") == "revision" else 0))
        d["exos"] = [y for y in d["exos"] if y["ref"] not in P]
        e = E.sql("select id,fin from edt_seances where uid=? and jour=? and creneau=?", (u[0], r[0], r[1])).fetchone()
        if e:
            if fin and not e[1]: E.sql("update edt_seances set fin=? where id=?", (fin, e[0])); pris += 1
        else: E.sql("insert into edt_seances(uid,jour,creneau,matiere,data,debut,fin) values(?,?,?,?,?,?,?)", (u[0], r[0], r[1], r[2], json.dumps(d, ensure_ascii=False), deb, fin)); pris += 1
        semaines.add(r[0])
    for x in (A if isinstance(A, list) else [])[:60]:
        if isinstance(x, dict): E.sql("update edt_agenda set fait=? where id=? and uid=?", (1 if x.get("fait") else 0, E.ent(x.get("id")), u[0]))
    for j in semaines: BI.refaire(u, j)      # le bilan d'une semaine passée compte aussi ce qui a été fait sans réseau
    return 200, {"ok": True, "recues": pris}

# ---------------- Service worker : même fichier /sw.js, avec une règle de plus placée devant ----------------
SW_AVANT = """/* Jetson AI A12 : si le réseau ne répond pas en 4 secondes, on ouvre la page gardée dans le téléphone */
self.addEventListener('fetch',e=>{const r=e.request,u=new URL(r.url);if(r.method!=='GET'||u.origin!==location.origin||!(u.pathname==='/'||u.pathname==='/emploi-du-temps.js'||u.pathname==='/candidat-libre.js'))return;e.stopImmediatePropagation();
const k=u.pathname,net=fetch(r).then(x=>{if(x.ok&&!x.redirected){const y=x.clone();e.waitUntil(caches.open(V).then(c=>c.put(k,y)))}return x});
e.respondWith(caches.match(k).then(m=>m?new Promise(ok=>{const t=setTimeout(()=>ok(m.clone()),k==='/'?4000:1500);net.then(x=>{clearTimeout(t);ok(x)},()=>{clearTimeout(t);ok(m.clone())})}):net));e.waitUntil(net.catch(()=>{}))});
"""
_JS = {}
_FICHIERS = {}
def fichier_js(h, f):
    """emploi-du-temps.js : compressé, et retéléchargé seulement s'il a changé (moins de mégas)."""
    _JS = _FICHIERS.setdefault(f.name, {}); k = f.stat().st_mtime_ns
    if _JS.get("k") != k: b = f.read_bytes(); _JS.update(k=k, raw=b, gz=gzip.compress(b, 6), etag='"%s"' % hashlib.sha1(b).hexdigest()[:16])
    gz = "gzip" in (h.headers.get("Accept-Encoding") or ""); b = _JS["gz"] if gz else _JS["raw"]; pareil = h.headers.get("If-None-Match") == _JS["etag"]
    h.send_response(304 if pareil else 200)
    for a, v in (("Content-Type", "application/javascript; charset=utf-8"), ("ETag", _JS["etag"]), ("Cache-Control", "no-cache"), ("Vary", "Accept-Encoding"), ("X-Content-Type-Options", "nosniff")): h.send_header(a, v)
    if not pareil:
        if gz: h.send_header("Content-Encoding", "gzip")
        h.send_header("Content-Length", str(len(b)))
    h.end_headers()
    if not pareil: h.wfile.write(b)
def leger(h, data):
    """Réponse compressée pour les gros envois."""
    b = json.dumps(data, ensure_ascii=False).encode("utf8")
    if len(b) > 1500 and "gzip" in (h.headers.get("Accept-Encoding") or ""): return h.envoyer(200, gzip.compress(b, 6), "application/json; charset=utf-8", None, {"Content-Encoding": "gzip", "Vary": "Accept-Encoding"})
    return h.envoyer(200, b)
