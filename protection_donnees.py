# -*- coding: utf-8 -*-
"""Jetson AI – ajout A22 : une copie chiffrée de toutes les données, en dehors de Render.
Les sauvegardes de l'application restent sur le même disque que les données : si le disque est effacé, tout part ensemble. Ici :
- toutes les 5 minutes s'il y a du nouveau, dans la minute qui suit un paiement validé, et quand Render arrête l'application, une copie chiffrée part dans un dépôt GitHub PRIVÉ, à part ;
- au démarrage, si la base est vide (disque effacé), la dernière bonne copie est remise toute seule, avant que quelqu'un puisse se connecter ;
- une base vide n'est jamais envoyée, et la copie qui a le plus de comptes n'est jamais effacée.
Trois variables à mettre dans Render : SAUVEGARDE_DEPOT (compte/depot), SAUVEGARDE_JETON (jeton GitHub limité à ce dépôt), SAUVEGARDE_CODE (phrase de 12 caractères au moins, à garder aussi ailleurs).
Les copies sont des fichiers attachés à une « release » : elles ne créent aucun commit, donc ne relancent aucun déploiement."""
import hashlib, io, json, os, re, secrets, signal, sqlite3, sys, threading, time, urllib.error, urllib.parse, urllib.request, zipfile
G = None
DEPOT, JETON, CODE = (os.environ.get(k, "").strip() for k in ("SAUVEGARDE_DEPOT", "SAUVEGARDE_JETON", "SAUVEGARDE_CODE"))
API = os.environ.get("SAUVEGARDE_API", "https://api.github.com").rstrip("/")
ETIQUETTE, PAUSE, RECENTES, JOURS = "sauvegardes-jetson", 300, 12, 14
DEVOIRS_MAX = 40 * 1024 * 1024     # les PDF de devoirs les plus récents, jusqu'à 40 Mo
SECRETS = ("secret.key", "vapid.pem", "sms.secret")
NOM = re.compile(r"^jetson-(\d{4}-\d{2}-\d{2})T(\d{6})-u(\d+)\.jsb$")
ETAT = {"envoi": 0, "nom": "", "erreur": "", "alerte": ""}
VER = threading.Lock()

class Souci(Exception): pass
def reglee():
    """'' si tout est réglé, sinon ce qui manque."""
    if not (DEPOT or JETON or CODE): return "La copie en dehors de Render n’est pas encore réglée."
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", DEPOT): return "SAUVEGARDE_DEPOT doit s’écrire compte/depot."
    if not JETON: return "Il manque SAUVEGARDE_JETON."
    if len(CODE) < 12: return "SAUVEGARDE_CODE doit avoir 12 caractères au moins."
    try: import cryptography.hazmat.primitives.ciphers.aead
    except Exception: return "La bibliothèque « cryptography » manque : sans elle, la copie ne peut pas être chiffrée, donc rien n’est envoyé."
    return ""

# ---------------- Chiffrement ----------------
def _cle(sel): return hashlib.scrypt(CODE.encode(), salt=sel, n=2 ** 14, r=8, p=1, dklen=32)
def chiffrer(b):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    s, n = secrets.token_bytes(16), secrets.token_bytes(12); return b"JSB1" + s + n + AESGCM(_cle(s)).encrypt(n, b, b"JSB1")
def dechiffrer(b):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    if b[:4] != b"JSB1": raise Souci("Ce fichier n’est pas une copie de Jetson AI.")
    try: return AESGCM(_cle(b[4:20])).decrypt(b[20:32], b[32:], b"JSB1")
    except Exception: raise Souci("Impossible d’ouvrir la copie : SAUVEGARDE_CODE n’est pas le même que le jour de l’envoi, ou le fichier est abîmé.")

# ---------------- GitHub ----------------
class _Suivre(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, url):      # le jeton ne part jamais vers un autre site
        r = super().redirect_request(req, fp, code, msg, headers, url)
        if r is not None and urllib.parse.urlparse(url).netloc != urllib.parse.urlparse(req.full_url).netloc: r.remove_header("Authorization")
        return r
def appel(methode, url, corps=None, genre="application/json", brut=False, delai=60):
    if not url.startswith("http"): url = API + url
    r = urllib.request.Request(url, data=corps, method=methode, headers={"Authorization": "Bearer " + JETON, "User-Agent": "Jetson-AI", "X-GitHub-Api-Version": "2022-11-28", "Accept": "application/octet-stream" if brut else "application/vnd.github+json"})
    if corps is not None: r.add_header("Content-Type", genre)
    try:
        with urllib.request.build_opener(_Suivre).open(r, timeout=delai) as f: b = f.read()
    except urllib.error.HTTPError as e:
        if e.code == 404 and methode == "GET": return None
        raise Souci({401: "GitHub refuse le jeton : il est faux ou expiré.", 403: "Le jeton n’a pas le droit d’écrire dans ce dépôt (droit « Contents : Read and write »).", 404: "Dépôt introuvable, ou le jeton n’y a pas accès.",
                     422: "GitHub refuse : le dépôt est peut-être vide. Ajoute-lui un fichier README."}.get(e.code, "GitHub répond une erreur %d." % e.code))
    except (urllib.error.URLError, OSError): raise Souci("GitHub ne répond pas pour le moment.")
    return b if brut else json.loads(b or b"null")
def livraison(creer=True):
    d = appel("GET", "/repos/%s" % DEPOT)
    if not d: raise Souci("Dépôt introuvable, ou le jeton n’y a pas accès.")
    if not d.get("private"): raise Souci("Ce dépôt est PUBLIC. Rends-le privé : je n’envoie rien dans un dépôt public.")
    r = appel("GET", "/repos/%s/releases/tags/%s" % (DEPOT, ETIQUETTE))
    if not r and creer: r = appel("POST", "/repos/%s/releases" % DEPOT, json.dumps({"tag_name": ETIQUETTE, "name": "Sauvegardes Jetson AI (chiffrées)", "body": "Copies automatiques. Ne pas supprimer.", "prerelease": True}).encode())
    return r
def copies(r):
    """[(date, heure, comptes, nom, id, octets)], de la plus récente à la plus ancienne."""
    if not r: return []
    L, p = [], 1
    while True:
        A = appel("GET", "/repos/%s/releases/%s/assets?per_page=100&page=%d" % (DEPOT, r["id"], p)) or []
        for a in A:
            m = NOM.match(a.get("name", ""))
            if m and a.get("state", "uploaded") == "uploaded": L.append((m[1], m[2], int(m[3]), a["name"], a["id"], a.get("size", 0)))
        if len(A) < 100: return sorted(L, reverse=True)
        p += 1
def a_effacer(L):
    """Garde les plus récentes, une par jour pendant 14 jours, et toujours celle qui a le plus de comptes."""
    garde = {x[3] for x in L[:RECENTES]}; J = {}
    for x in L: J.setdefault(x[0], x[3])
    garde |= {J[j] for j in sorted(J, reverse=True)[:JOURS]}
    if L: garde.add(max(L, key=lambda x: (x[2], x[0], x[1]))[3])
    return [x for x in L if x[3] not in garde]

# ---------------- Envoyer ----------------
def comptes(): return G["sql"]("select count(*) from users").fetchone()[0]
def paquet():
    D = G["DATA"]; tmp = D / ("tmp-copie-%d.db" % os.getpid()); out = io.BytesIO(); oublies = 0
    try:
        G["_copie_base"](tmp)
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(tmp, "jetson.db")
            for n in SECRETS:
                if (D / n).exists(): z.write(D / n, n)
            reste = DEVOIRS_MAX
            for f in sorted((D / "devoirs").glob("*.pdf"), key=lambda f: -f.stat().st_mtime):
                t = f.stat().st_size
                if t > reste: oublies += 1; continue
                reste -= t; z.write(f, "devoirs/" + f.name)
    finally:
        try: tmp.unlink()
        except Exception: pass
    return out.getvalue(), oublies
def envoyer():
    s = reglee()
    if s: raise Souci(s)
    with VER:
        n = comptes()
        if not n: raise Souci("Il n’y a aucun compte dans l’application : je n’envoie jamais une base vide.")
        r = livraison(); b, oublies = paquet(); b = chiffrer(b); nom = time.strftime("jetson-%Y-%m-%dT%H%M%S", time.gmtime()) + "-u%d.jsb" % n
        a = appel("POST", r["upload_url"].split("{")[0] + "?name=" + nom, b, "application/octet-stream", delai=300)
        if a.get("size") != len(b):
            try: appel("DELETE", "/repos/%s/releases/assets/%s" % (DEPOT, a["id"]))
            except (Souci, KeyError): pass
            raise Souci("La copie est arrivée incomplète. Je réessaie bientôt.")
        L = copies(r); m = max((x[2] for x in L), default=n)
        ETAT.update(envoi=time.time(), nom=nom, erreur="", alerte="Attention : l’application a %d comptes, mais une ancienne copie en a %d. Des comptes ont peut-être été perdus. Cette ancienne copie est gardée." % (n, m) if n < m * .7 else "")
        for x in a_effacer(L):
            try: appel("DELETE", "/repos/%s/releases/assets/%s" % (DEPOT, x[4]))
            except Souci: pass
        noter(envoi=ETAT["envoi"], nom=nom, devoirs_oublies=oublies); return nom

# ---------------- Relire et remettre ----------------
def ouvrir(x):
    """Télécharge, déchiffre et contrôle une copie. Renvoie (contenu, nombre de comptes)."""
    b = appel("GET", "/repos/%s/releases/assets/%s" % (DEPOT, x[4]), brut=True, delai=300)
    if b is None: raise Souci("Cette copie n’existe plus.")
    z = zipfile.ZipFile(io.BytesIO(dechiffrer(b))); tmp = G["DATA"] / ("tmp-controle-%d.db" % os.getpid())
    try:
        tmp.write_bytes(z.read("jetson.db")); d = sqlite3.connect(str(tmp))
        try:
            if d.execute("pragma integrity_check").fetchone()[0] != "ok": raise Souci("Cette copie est abîmée.")
            n = d.execute("select count(*) from users").fetchone()[0]
        finally: d.close()
        if "secret.key" not in z.namelist(): raise Souci("Il manque la clé des comptes dans cette copie.")
    except sqlite3.Error: raise Souci("Cette copie est abîmée.")
    finally:
        try: tmp.unlink()
        except Exception: pass
    return z, n
def remettre(z, efface=False):
    """Remplace les données par celles de la copie, puis relance le serveur."""
    D = G["DATA"]; (D / "devoirs").mkdir(exist_ok=True)
    for n in z.namelist():
        if n in SECRETS or re.fullmatch(r"devoirs/\d+\.pdf", n): (D / (n + ".part")).write_bytes(z.read(n)); os.replace(D / (n + ".part"), D / n)
    (D / "jetson.db.part").write_bytes(z.read("jetson.db"))
    G["VERROU"].acquire()          # plus aucune écriture jusqu'au redémarrage
    G["DB"].close()
    for s in ("-wal", "-shm", "-journal"):
        try: os.unlink(str(D / "jetson.db") + s)
        except OSError: pass
    os.replace(D / "jetson.db.part", D / "jetson.db"); noter(remise=time.time(), **({"efface": time.time()} if efface else {}))
    sys.stdout.flush(); sys.stderr.flush(); os.environ["JETSON_REMISE"] = "1"; os.execv(sys.executable, [sys.executable] + sys.argv)
def au_demarrage(essais=4, pause=8):
    """Base vide + copie disponible = le disque a été effacé : on remet la dernière bonne copie."""
    noter_demarrage()
    if reglee() or comptes() or os.environ.get("JETSON_REMISE") == "1": return
    for k in range(essais):
        try:
            L = copies(livraison(False))
            if not L: print("Jetson AI : première installation, aucune copie à remettre.", flush=True); return
            m = max(x[2] for x in L); B = [x for x in L if x[2] >= m * .7] + [x for x in L if x[2] < m * .7]
            for x in B:
                try: z, n = ouvrir(x)
                except Souci as e:
                    ETAT["erreur"] = str(e); print("Jetson AI : copie %s refusée : %s" % (x[3], e), flush=True); continue
                if n: print("Jetson AI : la base était vide. Je remets la copie %s (%d comptes)." % (x[3], n), flush=True); remettre(z, True)
            ETAT["alerte"] = "La base est vide et aucune copie n’a pu être ouverte. Vérifie SAUVEGARDE_CODE, puis redémarre."; print("Jetson AI : ATTENTION, " + ETAT["alerte"], flush=True); return
        except Souci as e: ETAT["erreur"] = str(e)
        if k < essais - 1: time.sleep(pause)
    ETAT["alerte"] = "La base est vide et je n’ai pas pu joindre les copies au démarrage. Redémarre l’application dans quelques minutes."; print("Jetson AI : ATTENTION, %s (%s)" % (ETAT["alerte"], ETAT["erreur"]), flush=True)

# ---------------- Suivi : ce stockage survit-il aux déploiements ? ----------------
def carnet():
    try: return json.loads((G["DATA"] / "protection.json").read_text(encoding="utf8"))
    except Exception: return {}
def noter(**k):
    C = carnet(); C.update(k)
    try: (G["DATA"] / "protection.json").write_text(json.dumps(C, ensure_ascii=False), encoding="utf8")
    except Exception: pass
def noter_demarrage():
    C = carnet(); v = os.environ.get("RENDER_GIT_COMMIT", "")[:12]; V = C.get("versions", [])
    if v and v not in V: V = (V + [v])[-20:]
    noter(debut=C.get("debut") or time.time(), versions=V, demarrages=C.get("demarrages", 0) + 1); ETAT.update(envoi=C.get("envoi", 0), nom=C.get("nom", ""))
def veiller():
    vu, payes, echec = -1, None, 0
    while True:
        time.sleep(60)
        try:
            if reglee(): continue
            c, p = G["DB"].total_changes, G["sql"]("select count(*),coalesce(max(id),0) from paiements where statut='valide'").fetchone(); t = time.time()
            if payes is None: payes = p
            urgent = p != payes
            if (t - ETAT["envoi"] >= PAUSE and c != vu or urgent) and t - echec >= 300 and comptes(): envoyer(); ETAT["vu"] = vu = c; payes, echec = p, 0
        except Souci as e:
            echec = time.time()
            if ETAT["erreur"] != str(e): print("Jetson AI : copie non envoyée : %s" % e, flush=True)
            ETAT["erreur"] = str(e)
        except Exception as e: echec = time.time(); ETAT["erreur"] = "Erreur : %s" % type(e).__name__; print("Jetson AI : copie non envoyée :", repr(e)[:200], flush=True)

def a_l_arret():
    """Render envoie un signal avant d'arrêter ou de remplacer l'application, et laisse environ 30 secondes : on envoie une dernière copie."""
    if reglee(): return
    def fin(*_):
        def der():
            try:
                if comptes() and G["DB"].total_changes != ETAT.get("vu"): print("Jetson AI : arrêt, dernière copie envoyée : %s" % envoyer(), flush=True)
            except Exception as e: print("Jetson AI : arrêt, dernière copie non envoyée :", e, flush=True)
        t = threading.Thread(target=der, daemon=True); t.start(); t.join(25); os._exit(0)
    try: signal.signal(signal.SIGTERM, fin)
    except ValueError: pass

# ---------------- Page de l'administratrice : /admin-donnees ----------------
def etat():
    C = carnet(); V = C.get("versions", [])
    return {"manque": reglee(), "depot": DEPOT, "comptes": comptes(), "envoi": ETAT["envoi"], "nom": ETAT["nom"], "erreur": ETAT["erreur"], "alerte": ETAT["alerte"], "debut": C.get("debut", 0), "deploiements": len(V), "demarrages": C.get("demarrages", 0), "remise": C.get("remise", 0), "efface": C.get("efface", 0), "devoirs_oublies": C.get("devoirs_oublies", 0)}
def admin(c, ip):
    e = G["admin_auth"](c, ip)
    if e: return e
    op = c.get("op") or "etat"
    try:
        if op == "etat": return 200, etat()
        if op == "envoyer": n = envoyer(); G["_log_admin"](ip, "copie", n); return 200, dict(etat(), message="Copie envoyée.")
        s = reglee()
        if s: raise Souci(s)
        L = copies(livraison(False))
        if op == "liste": return 200, dict(etat(), copies=[{"nom": x[3], "date": x[0], "heure": x[1][:2] + "h" + x[1][2:4], "comptes": x[2], "ko": x[5] // 1024} for x in L])
        x = next((x for x in L if x[3] == c.get("nom")), None) if c.get("nom") else (L or [None])[0]
        if not x: raise Souci("Aucune copie pour le moment.")
        if op == "tester": z, n = ouvrir(x); return 200, dict(etat(), message="La copie du %s à %s s’ouvre bien : %d comptes, %d fichiers. Elle peut servir." % (x[0], x[1][:2] + "h" + x[1][2:4], n, len(z.namelist())))
        if op == "remettre":
            if c.get("confirme") != "REMETTRE": raise Souci("Écris REMETTRE pour confirmer.")
            z, n = ouvrir(x)
            if comptes(): envoyer()        # on garde d'abord ce qui est là maintenant
            G["_log_admin"](ip, "copie-remise", x[3]); threading.Timer(1.5, remettre, (z,)).start(); return 200, {"message": "Je remets cette copie (%d comptes). L’application redémarre : attends une minute, puis recharge la page." % n}
    except Souci as e: ETAT["erreur"] = str(e); return 400, {"error": str(e)}
    return 404, {"error": "Opération inconnue."}
def lien_admin(g):
    """Ajoute à la page d'administration, au moment de l'envoyer, un lien vers cette page. Le fichier admin.html n'est pas modifié."""
    H = g["H"]; envoyer0 = H.envoyer
    def envoyer_page(self, code, data, ctype="application/json; charset=utf-8", *a, **k):
        if code == 200 and ctype.startswith("text/html") and self.command == "GET" and self.path.split("?")[0] == g["ADMIN_PATH"] and isinstance(data, bytes) and b"</body>" in data:
            i = data.rindex(b"</body>"); data = data[:i] + LIEN.encode("utf8") + data[i:]
        return envoyer0(self, code, data, ctype, *a, **k)
    H.envoyer = envoyer_page
LIEN = r"""<a id="pdl" href="/admin-donnees" style="position:fixed;right:12px;bottom:12px;z-index:50;background:#128048;color:#fff;padding:11px 14px;border-radius:12px;font:600 14px system-ui;text-decoration:none;box-shadow:0 2px 8px rgba(0,0,0,.25)">🛡️ Protection des données</a><script>
(function(){var f0=window.fetch,vu=0;window.fetch=function(u,o){var p=f0.apply(this,arguments);try{if(!vu&&/\/api\/admin\/(api|stats)/.test(String(u))&&o&&/"code":"[^"]/.test(o.body)){var c=JSON.parse(o.body).code;p.then(function(r){if(!r.ok||vu)return;vu=1;f0('/api/admin/donnees',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:c})}).then(function(r){return r.json()}).then(function(j){if(j.manque||j.alerte||!j.envoi||(j.erreur&&Date.now()/1000-j.envoi>7200)){var a=document.getElementById('pdl');a.style.background='#b3261e';a.textContent='⚠️ Données à protéger'}}).catch(function(){})},function(){})}}catch(e){}return p}})();</script>"""
PAGE = """<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Protection des données – Jetson AI</title><style>
body{margin:0;background:#f3f7f4;color:#10231a;font:16px/1.5 system-ui,Arial,sans-serif}main{max-width:680px;margin:0 auto;padding:20px 16px 60px}h1{font-size:24px;margin:6px 0 14px}h2{font-size:18px;margin:0 0 8px}.b{background:#fff;border:1px solid #cfe0d6;border-radius:14px;padding:16px;margin:0 0 14px}.r{border-left:6px solid #b3261e}.v{border-left:6px solid #128048}.o{border-left:6px solid #f28000}
button{min-height:44px;border:0;border-radius:12px;padding:0 16px;font:600 16px system-ui;background:#128048;color:#fff;cursor:pointer;margin:4px 6px 4px 0}button.s{background:#fff;color:#10231a;border:1px solid #9fb8aa}button:disabled{opacity:.5}input{min-height:44px;width:100%;box-sizing:border-box;border:1px solid #9fb8aa;border-radius:10px;padding:0 12px;font-size:16px}p{margin:6px 0}small,.m{color:#4a6256}code{background:#eef4f0;padding:1px 5px;border-radius:5px;overflow-wrap:anywhere}ol{padding-left:20px}li{margin:6px 0}.l{display:flex;flex-wrap:wrap;gap:4px 12px;justify-content:space-between;align-items:center;border-top:1px solid #dfe9e3;padding:8px 0}</style></head><body><main><h1>Protection des données</h1><div id="z"><form class="b" id="f"><label>Ton code administrateur<input type="password" id="c" autocomplete="current-password" required></label><p><button>Ouvrir</button></p><p id="e" role="alert"></p></form></div></main><script>
(function(){var C='',Z=document.getElementById('z');function E(s){var d=document.createElement('i');d.textContent=s==null?'':s;return d.innerHTML}
function api(o){o.code=C;return fetch('/api/admin/donnees',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)}).then(function(r){return r.json().then(function(j){return{ok:r.ok,j:j}})}).catch(function(){return{ok:false,j:{error:'Pas de connexion. Réessaie.'}}})}
function D(t){return t?new Date(t*1000).toLocaleString('fr-FR',{day:'numeric',month:'long',year:'numeric',hour:'2-digit',minute:'2-digit'}):'jamais'}
function vue(j,m,err){var vieux=!j.envoi||Date.now()/1000-j.envoi>86400;Z.innerHTML='<p id="m" role="status" aria-live="polite">'+(m?'<b>'+E(m)+'</b>':'')+(err?'<b style="color:#b3261e">'+E(err)+'</b>':'')+'</p>'+(j.alerte?'<div class="b r"><b>⚠️ '+E(j.alerte)+'</b></div>':'')+
'<div class="b '+(j.manque?'r':vieux?'o':'v')+'"><h2>1. Copie en dehors de Render</h2>'+(j.manque?'<p><b>❌ '+E(j.manque)+'</b></p><p>Si Render efface le disque, tout est perdu.</p>':'<p><b>'+(vieux?'⚠️ Dernière copie : ':'✅ Dernière copie : ')+E(D(j.envoi))+'</b></p><p class="m">Dépôt privé : '+E(j.depot)+'. Une copie part toutes les 5 minutes s’il y a du nouveau, juste après chaque paiement validé, et quand Render arrête l’application.</p>'+(j.erreur?'<p style="color:#b3261e">Dernier souci : '+E(j.erreur)+'</p>':'')+(j.devoirs_oublies?'<p class="m">'+j.devoirs_oublies+' anciens PDF de devoirs ne sont pas dans la copie (trop lourds).</p>':'')+'<button data-o="envoyer">Envoyer une copie maintenant</button><button class="s" data-o="tester">Vérifier la dernière copie</button><button class="s" data-o="liste">Voir les copies</button>')+'</div>'+
'<div class="b '+(j.efface?'r':j.deploiements>1?'v':'o')+'"><h2>2. Disque de Render</h2>'+(j.efface?'<p><b>❌ Le disque a été effacé : Render ne garde pas tes données.</b></p><p>La dernière copie a été remise toute seule. Mais ce qui est fait entre deux copies peut se perdre. La vraie solution est un disque permanent sur Render (offre payante).</p>':j.deploiements>1?'<p><b>✅ Tes données ont déjà traversé '+(j.deploiements-1)+' nouveau'+(j.deploiements>2?'x':'')+' déploiement'+(j.deploiements>2?'s':'')+'.</b></p>':'<p><b>⏳ Pas encore prouvé.</b> Je le saurai après ton prochain déploiement.</p>')+'<p class="m">Ce stockage existe depuis le '+E(D(j.debut))+' ('+j.demarrages+' démarrage'+(j.demarrages>1?'s':'')+'). Il contient '+j.comptes+' compte'+(j.comptes>1?'s':'')+'.'+(j.remise?' Une copie a été remise le '+E(D(j.remise))+'.':'')+'</p></div>'+
(j.copies?'<div class="b"><h2>Les copies</h2>'+j.copies.map(function(c){return'<div class="l"><span>'+E(c.date)+' à '+E(c.heure)+' · <b>'+c.comptes+' comptes</b> <small>('+c.ko+' Ko)</small></span><span><button class="s" data-o="tester" data-n="'+E(c.nom)+'">Vérifier</button><button class="s" data-r="'+E(c.nom)+'">Remettre</button></span></div>'}).join('')+'</div>':'')+
(j.manque?'<div class="b"><h2>Comment régler (10 minutes, une seule fois)</h2><ol><li>Sur GitHub, crée un <b>nouveau dépôt privé</b>, par exemple <code>jetson-sauvegardes</code>. Coche « Add a README file ». N’utilise pas le dépôt de l’application.</li><li>Sur GitHub : Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token. Choisis <b>seulement ce dépôt</b>, puis le droit <b>Contents : Read and write</b>. Mets la durée la plus longue et note la date de fin.</li><li>Sur Render, dans Environment, ajoute :<br><code>SAUVEGARDE_DEPOT</code> = ton-compte/jetson-sauvegardes<br><code>SAUVEGARDE_JETON</code> = le jeton GitHub<br><code>SAUVEGARDE_CODE</code> = une longue phrase à toi</li><li><b>Écris SAUVEGARDE_CODE dans un cahier.</b> Sans cette phrase, personne ne peut ouvrir les copies, même pas toi.</li><li>Reviens ici et appuie sur « Envoyer une copie maintenant », puis « Vérifier la dernière copie ».</li></ol></div>':'')}
var J={};function faire(o,b){if(b){b.disabled=true;b.textContent='Un instant…'}return api(o).then(function(x){if(x.ok&&x.j.comptes!=null)J=x.j;if(x.ok&&x.j.comptes==null){Z.innerHTML='<div class="b v"><b>'+E(x.j.message)+'</b></div>';return}vue(J,x.ok?x.j.message:'',x.ok?'':x.j.error);scrollTo(0,0)})}
document.getElementById('f').onsubmit=function(e){e.preventDefault();C=document.getElementById('c').value;api({op:'etat'}).then(function(x){if(!x.ok){document.getElementById('e').textContent=x.j.pas_configure?'Crée d’abord ton code dans la page d’administration.':x.j.error;return}J=x.j;vue(J)})};
Z.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;if(b.dataset.o)faire({op:b.dataset.o,nom:b.dataset.n},b);else if(b.dataset.r){var t=prompt('Remettre cette copie remplace TOUTES les données actuelles. Une copie de maintenant est envoyée avant. Écris REMETTRE pour confirmer.');if(t)faire({op:'remettre',nom:b.dataset.r,confirme:t.trim()},b)}})})();
</script></body></html>"""
