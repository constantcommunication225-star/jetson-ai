# Jetson AI : serveur local. Sert la page web, cherche dans les cours, puis demande à l'IA (API OpenAI) de répondre.
# Aucune installation nécessaire en dehors de Python.
import json, math, os, re, sys, unicodedata, urllib.request, urllib.error, webbrowser, sqlite3, secrets, time, threading, hmac, hashlib, urllib.parse, base64, datetime
from collections import Counter, defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ICI = Path(__file__).resolve().parent

def charger_env():
    f = ICI / ".env"
    if f.exists():
        for l in f.read_text(encoding="utf8").splitlines():
            if "=" in l and not l.strip().startswith("#"):
                k, v = l.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
charger_env()
CLE = os.environ.get("OPENAI_API_KEY", "")
_f = ICI / "cle-openai.txt"
if not CLE and _f.exists():
    _l = _f.read_text(encoding="utf8").strip().splitlines()
    CLE = _l[0].strip() if _l and _l[0].strip().startswith("sk-") else ""
MODELE = os.environ.get("OPENAI_MODEL", "")
if not MODELE:
    _m = ICI / "modele.txt"
    MODELE = _m.read_text(encoding="utf8").strip().splitlines()[0].strip() if _m.exists() and _m.read_text(encoding="utf8").strip() else "gpt-4o-mini"
CLE_OAI = CLE
CLE_ANT = os.environ.get("ANTHROPIC_API_KEY", "")
_fa = ICI / "cle-anthropic.txt"
if not CLE_ANT and _fa.exists():
    _l = _fa.read_text(encoding="utf8").strip().splitlines()
    CLE_ANT = _l[0].strip() if _l and _l[0].strip().startswith("sk-ant-") else ""
FOURNISSEUR = "Anthropic" if CLE_ANT else "OpenAI"
CLE = CLE_ANT or CLE_OAI
if CLE_ANT and not MODELE.lower().startswith("claude"): MODELE = "claude-sonnet-5-5"
PORT = int(os.environ.get("PORT", "8000"))

# ---------- Comptes et sessions (base SQLite) ----------
DATA = Path(os.environ.get("DATA_DIR", str(ICI / "data"))); DATA.mkdir(parents=True, exist_ok=True)
DB = sqlite3.connect(str(DATA / "jetson.db"), check_same_thread=False); VERROU = threading.Lock()
DB.executescript("""create table if not exists users(id integer primary key, role text, cle text, nom text, prenoms text, niveau text, etudes text, data text,
  cree text default current_timestamp, unique(role, cle));
create table if not exists sessions(token text primary key, uid integer, cree real);
create table if not exists usage(uid integer, jour text, n integer, primary key(uid, jour));
create table if not exists notions(uid integer, titre text, niveau text, boite integer, due text, primary key(uid, titre));
create table if not exists wa_users(phone text primary key, niveau text, mode text, cree text default current_timestamp);
create table if not exists wa_msgs(id integer primary key, phone text, role text, content text);
create table if not exists wa_seen(mid text primary key, cree real);
create table if not exists signalements(id integer primary key, uid integer, cree text default current_timestamp, mode text, matiere text, niveau text, question text, reponse text);""")
DB.executescript("""create table if not exists classes(id integer primary key, prof integer, nom text, niveau text, matiere text, code text unique, cree text default current_timestamp);
create table if not exists cours_direct(id integer primary key, cid integer, t real, lien text, titre text, fin real default 0);
create table if not exists classe_eleves(cid integer, uid integer, cree text default current_timestamp, primary key(cid, uid));
create table if not exists rattrapages(id integer primary key, cid integer, uid integer, notion text, contenu text, cree text default current_timestamp, vu integer default 0);
create table if not exists avancement(cid integer, lecon text, jour text, note text, primary key(cid, lecon));
create table if not exists exposes(id integer primary key, uid integer, titre text, data text, maj text default current_timestamp);
create table if not exists liens(parent integer, enfant integer, statut text, cree text default current_timestamp, primary key(parent, enfant));
create table if not exists profs(uid integer primary key, actif integer default 0, matieres text, niveaux text, ville text, tarif text, mode text, dispo text, bio text, maj text default current_timestamp);
create table if not exists rdv(id integer primary key, prof integer, demandeur integer, matiere text, niveau text, jour text, heure text, message text, statut text default 'attente', lien text, cree text default current_timestamp);
create table if not exists journal(id integer primary key, t text default current_timestamp, ip text, evt text, info text);
create table if not exists invites(code text primary key, enfant integer, exp real);
create table if not exists docs_prof(id integer primary key, uid integer, titre text, md text, cree text default current_timestamp);
create table if not exists codes_prof(code text primary key, note text, exp real, max integer, used integer default 0, cree real);
create table if not exists activite(uid integer, jour text, matiere text, n integer, primary key(uid, jour, matiere));""")
DB.executescript("""create table if not exists presence(jour text, heure integer, uid integer, primary key(jour, heure, uid));
create table if not exists actions_admin(id integer primary key, t real, action text, cible text, detail text, ip text);""")
LIMITE = int(os.environ.get("DAILY_LIMIT", "0"))  # 0 = aucune limite de questions
CHAMP_CLE = {"eleve": "matricule", "enseignant": "tel", "parent": "tel", "visiteur": "tel"}
TENTATIVES = {}
TRUST_PROXY = os.environ.get("TRUST_PROXY", "") == "1"
for _c in ("pin text", "pin_essais integer default 0", "pin_bloque real default 0", "vu real default 0", "bloque integer default 0", "notif_vu real default 0"):
    try: DB.execute("alter table users add column " + _c); DB.commit()
    except sqlite3.OperationalError: pass
try: DB.execute("alter table cours_direct add column rappel real default 0"); DB.commit()
except Exception: pass
try: DB.execute("alter table cours_direct add column prevu real default 0"); DB.commit()
except sqlite3.OperationalError: pass
DB.executescript("""create table if not exists presence_cours(did integer, uid integer, t real, primary key(did, uid));
create table if not exists annonces(id integer primary key, cid integer, t real, texte text, limite text default '');
create table if not exists devoirs(id integer primary key, cid integer, t real, titre text, limite text default '', taille integer default 0);""")
(DATA / "devoirs").mkdir(exist_ok=True)
_sk = DATA / "secret.key"
if not _sk.exists(): _sk.write_text(secrets.token_hex(32))
SECRET = _sk.read_text().strip().encode()
def hcle(role, cle):
    """Matricule des élèves : stocké sous forme d'empreinte (HMAC), jamais en clair. Les téléphones restent lisibles (utiles après acceptation d'un rendez-vous)."""
    cle = str(cle).strip()
    return hmac.new(SECRET, ("eleve:" + cle.upper()).encode(), hashlib.sha256).hexdigest() if role == "eleve" else cle
def masque(m):
    m = str(m).strip(); return (m[:4] + "••••" + m[-1:]) if len(m) >= 6 else "••••"
def hpin(pin, sel=None):
    sel = sel or secrets.token_hex(8); return sel + "$" + hashlib.pbkdf2_hmac("sha256", str(pin).encode(), sel.encode(), 120000).hex()
def verif_pin(pin, stock):
    try: sel, h = stock.split("$", 1)
    except Exception: return False
    return hmac.compare_digest(hpin(pin, sel).split("$", 1)[1], h)
def jrn(ip, evt, info=""):
    try: sql("insert into journal(ip, evt, info) values(?,?,?)", (str(ip)[:45], evt[:40], str(info)[:80])); sql("delete from journal where id < (select max(id) from journal) - 2000")
    except Exception: pass
PIN_RE = re.compile(r"[0-9]{4,6}")

def ent(x):
    try: return int(x)
    except Exception: return 0

def sql(q, a=()):
    with VERROU:
        c = DB.execute(q, a); DB.commit(); return c

def trop_de_tentatives(ip, nom, maxi, fenetre):
    t = time.time(); L = [x for x in TENTATIVES.get((ip, nom), []) if t - x < fenetre]
    L.append(t); TENTATIVES[(ip, nom)] = L
    return len(L) > maxi

def migrer_matricules():
    for uid, cle, data in sql("select id, cle, data from users where role='eleve'").fetchall():
        if re.fullmatch(r"[0-9a-f]{64}", cle or ""): continue
        try: d = json.loads(data or "{}")
        except Exception: d = {}
        d.pop("matricule", None); d["mat_masque"] = masque(cle)
        try: sql("update users set cle=?, data=? where id=?", (hcle("eleve", cle), json.dumps(d, ensure_ascii=False), uid))
        except sqlite3.IntegrityError: pass

migrer_matricules()

def inscrire(c, ip):
    role = c.get("role"); d = c.get("data") or {}
    if not isinstance(role, str) or role not in CHAMP_CLE: return 400, {"error": "Profil invalide."}
    cle = str(d.get(CHAMP_CLE[role], "")).strip()[:40]; nom = str(d.get("nom", "")).strip()[:60]; pre = str(d.get("prenoms", "")).strip()[:80]
    if not cle or not nom: return 400, {"error": "Merci de remplir tous les champs obligatoires."}
    if CHAMP_CLE[role] == "tel" and not re.fullmatch(r"[0-9]{10}", cle): return 400, {"error": "Le téléphone doit contenir 10 chiffres."}
    if trop_de_tentatives(ip, "inscription", 15, 3600): return 429, {"error": "Trop d'inscriptions depuis cet appareil. Réessaie plus tard."}
    pin = str(d.get("pin", "")).strip()
    if not PIN_RE.fullmatch(pin): return 400, {"error": "Choisis un code secret de 4 à 6 chiffres."}
    code_prof = ""
    if role == "enseignant":
        code_prof = re.sub(r"[^A-Z0-9]", "", str(d.get("code_prof", "")).upper())[:20]
        if trop_de_tentatives(ip, "code-prof", 10, 900): return 429, {"error": "Trop d'essais de code. Réessaie dans 15 minutes."}
        if not code_prof: return 400, {"error": "L'inscription enseignant demande un code de validation. Demande-le à l'équipe Jetson AI."}
        cp = sql("select max, used, exp from codes_prof where code=?", (code_prof,)).fetchone()
        if not cp or (cp[2] and cp[2] < time.time()) or (cp[0] and cp[1] >= cp[0]):
            jrn(ip, "code-prof-refuse"); return 403, {"error": "Code de validation invalide, expiré ou déjà utilisé."}
    if d.get("naissance") and not re.fullmatch(r"(19|20)[0-9]{2}-[0-9]{2}-[0-9]{2}", str(d.get("naissance"))): return 400, {"error": "Date de naissance invalide."}
    donnees = {k: str(v)[:120] for k, v in d.items() if k not in ("pin", "pin2", "code_prof")}
    if role == "eleve": donnees.pop("matricule", None); donnees["mat_masque"] = masque(cle)
    try:
        sql("insert into users(role,cle,nom,prenoms,niveau,etudes,data,pin) values(?,?,?,?,?,?,?,?)",
            (role, hcle(role, cle), nom, pre, donnees.get("niveau", ""), donnees.get("etudes", ""), json.dumps(donnees, ensure_ascii=False), hpin(pin)))
    except sqlite3.IntegrityError:
        return 409, {"error": "Un compte existe déjà avec cette information. Connectez-vous."}
    if code_prof: sql("update codes_prof set used=used+1 where code=?", (code_prof,)); jrn(ip, "enseignant-inscrit", code_prof[:3] + "***")
    return 200, {"ok": True}

def utilisateur(u):
    d = {"role": u[1], "nom": u[3], "prenoms": u[4], "niveau": u[5], "etudes": u[6]}
    if u[1] == "eleve":
        try: d["matricule"] = json.loads(u[7] or "{}").get("mat_masque", "")
        except Exception: pass
    return d

def marquer_vu(uid):
    try:
        n = datetime.datetime.utcnow(); sql("update users set vu=? where id=?", (time.time(), uid))
        sql("insert or ignore into presence(jour, heure, uid) values(?,?,?)", (n.date().isoformat(), n.hour, uid))
    except Exception: pass

def connecter(c, ip):
    role = c.get("role"); cle = str(c.get("cle", "")).strip(); pin = str(c.get("pin", "")).strip()
    if not isinstance(role, str) or role not in CHAMP_CLE: return 400, {"error": "Profil invalide."}, None
    if trop_de_tentatives(ip, "connexion", 30, 600): return 429, {"error": "Trop d'essais. Attends quelques minutes."}, None
    if not PIN_RE.fullmatch(pin): return 400, {"error": "Écris ton code secret (4 à 6 chiffres)."}, None
    u = sql("select * from users where role=? and cle=?", (role, hcle(role, cle))).fetchone()
    KO = "Identifiant ou code secret incorrect."
    if not u:
        hpin(pin); jrn(ip, "connexion-echec", role); return 401, {"error": KO}, None
    if len(u) > 13 and u[13]: return 403, {"error": "Ce compte est bloqué. Contacte l'équipe Jetson AI."}, None
    if (u[11] or 0) > time.time(): return 429, {"error": "Compte bloqué quelques minutes après plusieurs erreurs. Réessaie plus tard."}, None
    stock = u[9]
    if not stock:
        sql("update users set pin=?, pin_essais=0 where id=?", (hpin(pin), u[0]))  # ancien compte : le premier code saisi devient son code secret
    elif not verif_pin(pin, stock):
        n = (u[10] or 0) + 1
        if n >= 5: sql("update users set pin_essais=0, pin_bloque=? where id=?", (time.time() + 600, u[0]))
        else: sql("update users set pin_essais=? where id=?", (n, u[0]))
        jrn(ip, "pin-echec", "uid %d" % u[0]); return 401, {"error": KO}, None
    if c.get("niveau") and u[5] and u[5] != c["niveau"]: return 403, {"error": "Le niveau d'enseignement ne correspond pas à votre inscription."}, None
    sql("update users set pin_essais=0 where id=?", (u[0],)); sql("delete from sessions where cree<?", (time.time() - 2592000,))
    tok = secrets.token_urlsafe(32); sql("insert into sessions values(?,?,?)", (tok, u[0], time.time()))
    return 200, {"user": utilisateur(u)}, tok


# ---------- Robot WhatsApp (API WhatsApp Business Cloud de Meta) ----------
WA_TOKEN = os.environ.get("WHATSAPP_TOKEN", ""); WA_ID = os.environ.get("WHATSAPP_PHONE_ID", "")
WA_VERIFY = os.environ.get("WHATSAPP_VERIFY_TOKEN", ""); WA_SECRET = os.environ.get("WHATSAPP_APP_SECRET", "")
GRAPH = os.environ.get("GRAPH_URL", "https://graph.facebook.com/" + os.environ.get("WHATSAPP_API_VERSION", "v21.0"))
TRANSCRIPTION_URL = os.environ.get("OPENAI_TRANSCRIBE_URL", "https://api.openai.com/v1/audio/transcriptions")
NIV_WA = {"1": "6e", "2": "5e", "3": "4e", "4": "3e", "5": "2nde", "6": "1ère", "7": "Terminale", "0": "autre"}
MODE_WA = {"1": "comprendre", "2": "entrainer", "3": "corriger", "4": "examen"}
MENU_NIVEAU = ("Quelle est ta classe ? Réponds par un chiffre :\n1 = 6e\n2 = 5e\n3 = 4e\n4 = 3e\n5 = 2nde\n6 = 1ère\n7 = Terminale\n0 = Autre")
AIDE = ("Voici ce que je sais faire :\n- Pose-moi n'importe quelle question (cours, exercices, devoirs…).\n- Envoie la photo d'un exercice ou d'une copie.\n- Envoie un message vocal.\n"
        "Mes 4 modes (écris « mode » et le chiffre) :\n1 = Comprendre\n2 = M'entraîner\n3 = Corriger ma copie (envoie ta dissertation, sujet en première ligne)\n4 = Réviser un examen\n"
        "Autres commandes : « niveau » pour changer de classe, « effacer » pour supprimer tes données.\nJe peux me tromper : vérifie avec ton cours et ton professeur.")

def wa_appel(methode, url, corps=None, entetes=None, brut=False):
    h = {"Authorization": "Bearer " + WA_TOKEN}; h.update(entetes or {})
    req = urllib.request.Request(url, data=corps, headers=h, method=methode)
    with urllib.request.urlopen(req, timeout=60) as r:
        d = r.read(); return d if brut else json.loads(d.decode("utf8"))

def wa_md(t):
    t = re.sub(r"\*\*(.+?)\*\*", r"*\1*", t)
    return re.sub(r"(?m)^#{1,6}\s*", "", t)

def wa_envoyer(phone, texte):
    texte = wa_md(texte).strip() or "…"
    morceaux, cur = [], ""
    for para in texte.split("\n\n"):
        if len(cur) + len(para) + 2 > 3800 and cur: morceaux.append(cur); cur = ""
        while len(para) > 3800: morceaux.append(para[:3800]); para = para[3800:]
        cur = (cur + "\n\n" + para) if cur else para
    if cur: morceaux.append(cur)
    for m in morceaux:
        try:
            wa_appel("POST", "%s/%s/messages" % (GRAPH, WA_ID), json.dumps({"messaging_product": "whatsapp", "to": phone, "type": "text", "text": {"body": m}}).encode("utf8"), {"Content-Type": "application/json"})
        except Exception as e:
            print("WhatsApp : envoi impossible (%s)" % e)

def wa_media(mid):
    info = wa_appel("GET", "%s/%s" % (GRAPH, mid))
    return wa_appel("GET", info["url"], brut=True), info.get("mime_type", "")

def wa_transcrire(octets, mime):
    lim = "----jetson" + secrets.token_hex(8)
    corps = b""
    for k, v in (("model", os.environ.get("WHISPER_MODEL", "whisper-1")), ("language", "fr")):
        corps += ("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (lim, k, v)).encode()
    corps += ("--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"audio.ogg\"\r\nContent-Type: %s\r\n\r\n" % (lim, mime or "audio/ogg")).encode() + octets + ("\r\n--%s--\r\n" % lim).encode()
    req = urllib.request.Request(TRANSCRIPTION_URL, data=corps, headers={"Authorization": "Bearer " + CLE_OAI, "Content-Type": "multipart/form-data; boundary=" + lim})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read().decode("utf8")).get("text", "").strip()

def wa_traiter(msg):
    phone, mid = msg.get("from", ""), msg.get("id", "")
    if not phone or not mid: return
    try: sql("insert into wa_seen values(?,?)", (mid, time.time()))
    except sqlite3.IntegrityError: return  # message déjà traité (Meta renvoie parfois deux fois)
    sql("delete from wa_seen where cree<?", (time.time() - 86400,))
    if trop_de_tentatives(phone, "wa", 10, 60):
        return wa_envoyer(phone, "Doucement, je ne peux pas lire autant de messages si vite. Réessaie dans une minute.")
    t, texte, image = msg.get("type"), "", ""
    try:
        if t == "text": texte = msg["text"]["body"].strip()
        elif t == "image":
            octets, mime = wa_media(msg["image"]["id"])
            image = "data:%s;base64,%s" % (mime or "image/jpeg", base64.b64encode(octets).decode())
            texte = (msg["image"].get("caption") or "Voici la photo de mon exercice ou de ma copie. Aide-moi.").strip()
        elif t == "audio":
            if not CLE_OAI: return wa_envoyer(phone, "Je ne peux pas encore écouter les messages vocaux. Écris-moi ta question, s'il te plaît !")
            octets, mime = wa_media(msg["audio"]["id"]); texte = wa_transcrire(octets, mime)
            if not texte: return wa_envoyer(phone, "Je n'ai pas bien entendu ton message vocal. Peux-tu le refaire ou l'écrire ?")
        else:
            return wa_envoyer(phone, "Je comprends les messages écrits, les photos et les messages vocaux. Écris-moi ta question !")
    except Exception as e:
        print("WhatsApp : lecture du message impossible (%s)" % e)
        return wa_envoyer(phone, "Je n'ai pas pu lire ton message. Écris-le moi, s'il te plaît.")
    cmd = fold(texte).strip().strip(".!?")
    u = sql("select niveau, mode from wa_users where phone=?", (phone,)).fetchone()
    if cmd in ("effacer", "supprimer", "stop"):
        sql("delete from wa_users where phone=?", (phone,)); sql("delete from wa_msgs where phone=?", (phone,))
        return wa_envoyer(phone, "C'est fait : j'ai supprimé ta classe et l'historique de nos échanges. À bientôt !")
    if not u:
        sql("insert into wa_users(phone, niveau, mode) values(?,?,?)", (phone, "", "comprendre"))
        return wa_envoyer(phone, "Bienvenue sur Jetson AI, ton assistant pour réviser et réussir à l'école !\nPour t'aider au mieux, " + MENU_NIVEAU[0].lower() + MENU_NIVEAU[1:] + "\n\nTu peux écrire « effacer » à tout moment pour supprimer tes données.")
    niveau, mode = u
    if cmd in ("niveau", "classe") :
        sql("update wa_users set niveau='' where phone=?", (phone,)); return wa_envoyer(phone, MENU_NIVEAU)
    if not niveau:
        if cmd in NIV_WA:
            sql("update wa_users set niveau=? where phone=?", (NIV_WA[cmd], phone))
            return wa_envoyer(phone, "Merci ! Je note : %s.\n\nPose-moi maintenant n'importe quelle question. Écris « menu » pour voir tout ce que je sais faire." % ("autre classe" if cmd == "0" else NIV_WA[cmd]))
        return wa_envoyer(phone, MENU_NIVEAU)
    if cmd in ("menu", "aide", "help"): return wa_envoyer(phone, AIDE)
    m = re.fullmatch(r"mode\s*([1-4])?", cmd)
    if m:
        if not m.group(1): return wa_envoyer(phone, "Choisis ton mode :\n1 = Comprendre\n2 = M'entraîner\n3 = Corriger ma copie\n4 = Réviser un examen\nÉcris par exemple « mode 2 ».")
        sql("update wa_users set mode=? where phone=?", (MODE_WA[m.group(1)], phone))
        return wa_envoyer(phone, {"1": "Mode Comprendre : pose ta question.", "2": "Mode M'entraîner : dis-moi le thème à travailler.", "3": "Mode Corriger ma copie : envoie ta dissertation (le sujet en première ligne) ou une photo.", "4": "Mode Réviser un examen : dis-moi l'examen (BEPC, BAC) et la matière."}[m.group(1)])
    sql("insert into wa_msgs(phone, role, content) values(?,?,?)", (phone, "user", texte))
    hist = [{"role": r, "content": c} for r, c in reversed(sql("select role, content from wa_msgs where phone=? order by id desc limit 10", (phone,)).fetchall())]
    code, rep = repondre({"messages": hist, "mode": mode, "image": image, "matiere": "", "canal": "whatsapp"}, None, "" if niveau == "autre" else niveau)
    if code != 200:
        print("WhatsApp : erreur IA (%s) %s" % (code, rep.get("error")))
        return wa_envoyer(phone, "Je rencontre un petit problème technique. Réessaie dans quelques minutes.")
    reponse = rep["reply"]
    sql("insert into wa_msgs(phone, role, content) values(?,?,?)", (phone, "assistant", reponse))
    sql("delete from wa_msgs where phone=? and id not in (select id from wa_msgs where phone=? order by id desc limit 20)", (phone, phone))
    if rep.get("sources"): reponse += "\n\nCours consulté : " + " ; ".join("%s – %s" % (x["niveau"], x["lecon"]) for x in rep["sources"][:2])
    wa_envoyer(phone, reponse)

def wa_webhook(brut, signature):
    if WA_SECRET:
        attendu = "sha256=" + hmac.new(WA_SECRET.encode(), brut, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(attendu, signature or ""): return 403
    try: d = json.loads(brut.decode("utf8"))
    except Exception: return 400
    if not WA_TOKEN or not WA_ID: print("WhatsApp non configuré (WHATSAPP_TOKEN, WHATSAPP_PHONE_ID)."); return 200
    for e in d.get("entry", []):
        for c in e.get("changes", []):
            for m in c.get("value", {}).get("messages", []):
                threading.Thread(target=wa_traiter, args=(m,), daemon=True).start()
    return 200

def maj_notion(uid, titre, ok, niv):
    r = sql("select boite from notions where uid=? and titre=?", (uid, titre)).fetchone()
    b = (min(r[0] + 1, 5) if ok else 1) if r else (2 if ok else 1)
    due = time.strftime("%Y-%m-%d", time.localtime(time.time() + INTERV[b - 1] * 86400))
    sql("insert into notions values(?,?,?,?,?) on conflict(uid,titre) do update set boite=?, due=?", (uid, titre, niv, b, due, b, due))

def statistiques(uid):
    import datetime
    L = {j: n for j, n in sql("select jour, n from usage where uid=?", (uid,)).fetchall()}
    d = datetime.date.today()
    if d.isoformat() not in L: d -= datetime.timedelta(days=1)
    serie = 0
    while d.isoformat() in L: serie += 1; d -= datetime.timedelta(days=1)
    total = sum(L.values())
    titre = "Débutant" if total < 10 else "Apprenti" if total < 50 else "Studieux" if total < 200 else "Expert"
    badges = [t for t, v in (("3 jours d'affilée", 3), ("7 jours d'affilée", 7), ("30 jours d'affilée", 30)) if serie >= v]
    badges += [t for t, v in (("10 questions", 10), ("50 questions", 50), ("200 questions", 200)) if total >= v]
    return {"serie": serie, "total": total, "titre": titre, "badges": badges}

RANGS = (("Débutant", 0), ("Apprenti", 10), ("Studieux", 50), ("Expert", 200))
BADGES = (("3 jours d'affilée", "serie", 3), ("7 jours d'affilée", "serie", 7), ("30 jours d'affilée", "serie", 30),
          ("10 questions", "total", 10), ("50 questions", "total", 50), ("200 questions", "total", 200))

def profil_complet(u):
    import datetime
    st = statistiques(u[0])
    d = utilisateur(u)
    auj = datetime.date.today()
    use = {j: n for j, n in sql("select jour, n from usage where uid=?", (u[0],)).fetchall()}
    sept = []
    for i in range(6, -1, -1):
        j = auj - datetime.timedelta(days=i)
        sept.append({"jour": ["lun", "mar", "mer", "jeu", "ven", "sam", "dim"][j.weekday()], "n": use.get(j.isoformat(), 0)})
    mats = [{"matiere": m, "n": n} for m, n in sql("select matiere, sum(n) t from activite where uid=? group by matiere order by t desc limit 6", (u[0],)).fetchall()]
    nots = sql("select titre, niveau, boite, due from notions where uid=? order by due", (u[0],)).fetchall()
    maitrisees = [{"titre": t, "niveau": n} for t, n, b, _ in nots if b >= 4][:8]
    a_revoir = [{"titre": t, "niveau": n} for t, n, b, due in nots if b <= 2 or due <= auj.isoformat()][:8]
    nxt = next(((nom, seuil) for nom, seuil in RANGS if seuil > st["total"]), None)
    prec = max(seuil for nom, seuil in RANGS if seuil <= st["total"])
    prog = {"prochain": nxt[0], "reste": nxt[1] - st["total"], "pct": int(100 * (st["total"] - prec) / (nxt[1] - prec))} if nxt else {"prochain": "", "reste": 0, "pct": 100}
    badges = [{"nom": n, "ok": st[k] >= v} for n, k, v in BADGES]
    c = sql("select count(*) from classe_eleves where uid=?", (u[0],)).fetchone()[0] if u[1] == "eleve" else sql("select count(*) from classes where prof=?", (u[0],)).fetchone()[0]
    return {"user": d, "stats": st, "sept": sept, "total7": sum(x["n"] for x in sept), "matieres": mats, "progression": prog,
            "badges": badges, "maitrisees": maitrisees, "a_revoir": a_revoir, "classes": c, "meilleure_serie": st["serie"]}

def defi_du_jour(uid, etudes):
    bons = lambda t: 8 <= len(t) <= 90 and not re.search(r"discipline|niveau|presentation|pe et ge", fold(t))
    lecons = sorted({(d["niveau"], d["lecon"]) for d in DOCS if d["type"] == "cours" and bons(d["lecon"]) and (not etudes or d["niveau"] == etudes)})
    if not lecons: lecons = sorted({(d["niveau"], d["lecon"]) for d in DOCS if bons(d["lecon"])})
    if not lecons: return {"lecon": ""}
    n, l = lecons[int(hashlib.md5((str(uid) + time.strftime("%Y-%m-%d")).encode()).hexdigest(), 16) % len(lecons)]
    return {"lecon": l, "niveau": n}

def carte_mentale(sujet, etudes):
    ex = chercher(sujet, etudes, "", 5)
    ctx = "\n\n".join("[%s – leçon : %s]\n%s" % (d["niveau"], d["lecon"], d["texte"]) for d in ex) or "(aucun extrait)"
    msgs = [{"role": "system", "content": "Tu crées des cartes mentales pédagogiques pour des élèves ivoiriens à partir d'extraits de cours. Réponds UNIQUEMENT par un JSON valide, sans texte autour : {\"titre\": \"...\", \"branches\": [{\"nom\": \"...\", \"points\": [\"...\", \"...\"]}]}. 4 à 6 branches, 2 à 4 points par branche, phrases très courtes (8 mots maximum), en français. N'invente rien : appuie-toi sur les extraits et complète seulement avec des connaissances sûres."},
            {"role": "user", "content": "Sujet de la carte : " + sujet[:200] + "\n\nEXTRAITS DE COURS :\n" + ctx}]
    rep = appeler_ia(msgs)
    o = json.loads(rep[rep.index("{"):rep.rindex("}") + 1])
    return {"titre": str(o.get("titre", sujet))[:60], "branches": [{"nom": str(b.get("nom", ""))[:40], "points": [str(p)[:70] for p in (b.get("points") or [])[:4]]} for b in (o.get("branches") or [])[:6]]}

# ---------- Recherche dans les cours (BM25) ----------
STOP = set("""le la les un une des du de d l et ou mais donc or ni car que qui quoi dont ou au aux en dans sur sous par pour avec sans
ce cet cette ces se sa son ses leur leurs mon ma mes ton ta tes notre nos votre vos il elle ils elles on je tu nous vous y a est sont etre
ete fait faire peut plus moins tres comme si ne pas non oui est-ce quel quelle quels quelles comment pourquoi explique expliquer moi
donne donner aide aider peux peut veux voudrais cours lecon""".split())

def fold(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")

def jetons(t):
    out = []
    for w in re.findall(r"[a-z0-9]+", fold(t)):
        if w in STOP or len(w) < 2: continue
        if len(w) > 5 and w.endswith("s"): w = w[:-1]
        out.append(w[:8])
    return out

def _charger_videos():
    try:
        L = json.loads((ICI / "videos.json").read_text(encoding="utf8"))
        return [{"niveau": str(v.get("niveau", ""))[:10], "matiere": str(v.get("matiere", ""))[:40], "lecon": str(v.get("lecon", ""))[:150], "titre": str(v.get("titre") or v.get("lecon", ""))[:150],
                 "prof": str(v.get("prof", ""))[:80], "url": str(v.get("url", ""))[:300]} for v in L if isinstance(v, dict) and str(v.get("url", "")).startswith("http")]
    except Exception: return []
VIDEOS = _charger_videos()
def videos_pour(question, niveau="", matiere="", n=2):
    mots = {w for w in re.findall(r"[a-z0-9]{4,}", fold(question))}
    if not mots or not VIDEOS: return []
    sc = []
    for v in VIDEOS:
        if niveau and v["niveau"] and fold(v["niveau"]) != fold(niveau): continue
        if matiere and "toutes" not in fold(matiere) and v["matiere"] and fold(v["matiere"]) != fold(matiere): continue
        vm = {w for w in re.findall(r"[a-z0-9]{4,}", fold(v["lecon"] + " " + v["titre"]))}
        k = len(mots & vm)
        if k and k * 2 >= len(vm): sc.append((k, v))
    sc.sort(key=lambda x: -x[0]); return [v for _, v in sc[:n]]
DOCS = [json.loads(l) for l in open(ICI / "corpus.jsonl", encoding="utf8")] if (ICI / "corpus.jsonl").exists() else []
TF = [Counter(jetons(d["lecon"] + " " + d["texte"])) for d in DOCS]
LONG = [sum(c.values()) for c in TF]
MOY = (sum(LONG) / len(LONG)) if LONG else 1
DF = defaultdict(int)
for c in TF:
    for w in c: DF[w] += 1
N = len(DOCS)

RE_SERIE = re.compile(r"(?:s[eé]rie|bac)\s+(a1|a2|c|d)\b", re.I)
RE_SERIE_1 = re.compile(r"(?i:s[eé]rie)\s*([ACDacd])\b|(?i:premi[eè]re|1[eè]?re|1re)\s*(?:(?i:s[eé]rie)\s*)?([ACD])\b")
def serie_demandee(question):
    """Série de Première (A, C ou D) citée dans la question, sinon ''."""
    m = RE_SERIE_1.search(question or "")
    return (m.group(1) or m.group(2)).upper() if m else ""
RE_ANNEE = re.compile(r"\b(20(?:0[6-9]|1\d))\b")

def chercher(question, niveau="", matiere="", k=6, bonus_type=None):
    q = jetons(question)
    annees = set(RE_ANNEE.findall(question))
    series = {x.upper() for x in RE_SERIE.findall(question)}
    s1 = serie_demandee(question)
    scores = []
    for i, c in enumerate(TF):
        d = DOCS[i]
        if matiere and "toutes" not in fold(matiere) and fold(matiere).split("-")[0][:4] not in fold(d["matiere"] + d["discipline"]):
            continue
        if d["type"] == "fiche_lecon" and bonus_type != "fiche_lecon": continue
        s = 0.0
        for w in q:
            f = c.get(w, 0)
            if f:
                idf = math.log(1 + (N - DF[w] + .5) / (DF[w] + .5))
                s += idf * f * 2.5 / (f + 1.5 * (.25 + .75 * LONG[i] / MOY))
        if s > 0:
            if niveau and d["niveau"] == niveau: s *= 1.6
            if bonus_type and d["type"] in (bonus_type, "sujet"): s *= 1.6
            if s1 and d.get("series") and d["niveau"] == "1ère": s *= 1.8 if s1 in d["series"] else 0.4  # cours de Première : la série de l'élève passe devant
            if d["source"].startswith("BAC/"):  # sujets du BAC : l'année et la série demandées passent devant
                if annees: s *= 2.5 if any(("BAC " + a) in d["lecon"] for a in annees) else 0.6
                if series: s *= 2.5 if any(x in re.split(r"[ ,]+", d["lecon"].split("–")[1]) for x in series) else 0.6
            scores.append((s, i))
    scores.sort(reverse=True)
    return [DOCS[i] for _, i in scores[:k]]

# ---------- Images des cours (envoyées seulement si l'élève en demande) ----------
IMGS = [json.loads(l) for l in open(ICI / "images.jsonl", encoding="utf8")] if (ICI / "images.jsonl").exists() else []
LECON_DE = {}
for _d in DOCS: LECON_DE.setdefault(_d["source"], _d["lecon"])
for _i in IMGS: _i["lecon"] = _i.get("lecon") or LECON_DE.get(_i["source"], "")
TFI = [Counter(jetons(i["lecon"] + " " + i["lecon"] + " " + i["legende"] + " " + i["legende"] + " " + i["contexte"])) for i in IMGS]
LONGI = [sum(c.values()) or 1 for c in TFI]
MOYI = (sum(LONGI) / len(LONGI)) if LONGI else 1
DFI = defaultdict(int)
for _c in TFI:
    for _w in _c: DFI[_w] += 1
DEMANDE_IMG = re.compile(r"formule|image|schema|carte|courbe|diagramme|graphique|figure|illustr|dessin|photo|croquis|visuel|montre|affiche|voir|repr[eé]sent|plan\b|tableau|document", re.I)

_VIGN = {}
def vignette(im):
    """Petite version de la figure (jointe à la question pour que l'IA choisisse la bonne)."""
    if im["id"] not in _VIGN:
        import base64, io
        f = ICI / "images" / im["fichier"]
        try:
            from PIL import Image
            p = Image.open(f).convert("RGB"); _g = 640 if (im["source"].startswith("Manuels/") or im.get("type") == "figure_sujet") else 420; p.thumbnail((_g, _g)); b = io.BytesIO(); p.save(b, "JPEG", quality=72); data = b.getvalue()
        except Exception:
            data = f.read_bytes()
        _VIGN[im["id"]] = "data:image/jpeg;base64," + base64.b64encode(data).decode()
    return _VIGN[im["id"]]

def veut_images(hist):
    dernier = fold(hist[-1]["content"])
    if DEMANDE_IMG.search(dernier): return True
    if len(dernier) < 30 and len(hist) >= 2 and hist[-2]["role"] == "assistant":
        return bool(re.search(r"image|schema|carte|courbe|diagramme|figure|illustr", fold(hist[-2]["content"][-300:])))
    return False

def chercher_images(question, extraits, niveau="", matiere="", k=4, seulement=None):
    q = jetons(question)
    s1 = serie_demandee(question)
    lecons = {(d["niveau"], d["lecon"]) for d in extraits[:3]}
    scores = []
    for i, c in enumerate(TFI):
        im = IMGS[i]
        if seulement and im.get("type") != seulement: continue
        if im.get("type") == "figure_sujet" and seulement != "figure_sujet": continue
        if im.get("type") == "sujet" and (im["niveau"], im["lecon"]) not in lecons: continue
        if matiere and "toutes" not in fold(matiere) and fold(matiere).split("-")[0][:4] not in fold(im["matiere"]): continue
        s = 0.0
        for w in q:
            f = c.get(w, 0)
            if f:
                idf = math.log(1 + (N_I - DFI[w] + .5) / (DFI[w] + .5))
                s += idf * f * 2.5 / (f + 1.5 * (.25 + .75 * LONGI[i] / MOYI))
        if s > 0:
            if (im["niveau"], im["lecon"]) in lecons: s *= 1.8
            if niveau and im["niveau"] == niveau: s *= 1.6
            if s1 and im.get("series") and im["niveau"] == "1ère": s *= 1.8 if s1 in im["series"] else 0.4
            scores.append((s, i))
    scores.sort(reverse=True)
    if not scores: return []
    return [IMGS[i] for s, i in scores[:k] if s >= scores[0][0] * 0.4]
N_I = len(IMGS)
IMG_PAR_ID = {i["id"]: i for i in IMGS}

# ---------- Consignes de l'IA ----------
# ---------- Demande de sujets officiels (BEPC / BAC) : toujours répondre avec ce qui existe ----------
RE_DEM_SUJETS = re.compile(r"\bsujets?\b|\b[eé]preuves?\b", re.I)
RE_DEM_LISTE = re.compile(r"envoi|donn|list|tous|toutes|montr|affich|veux|besoin|zone|\b20[01]\d\b|ann[eé]es?|session", re.I)
RE_DEM_COMPOSE = re.compile(r"compose|cr[eé]e|g[eé]n[eè]re|invente|fabrique|propose-moi un sujet|examen blanc", re.I)
TYPES_TEXTE = (("argumentatif", r"argumentatif|reflexion"), ("administratif", r"administratif"), ("narratif", r"narratif"), ("descriptif", r"descriptif"), ("résumé", r"resume"), ("orthographe", r"orthographe|dictee"))

def catalogue_sujets(question, niveau, matiere):
    """Si l'élève demande une liste de sujets officiels : renvoie les extraits trouvés, ce qui existe et ce qui manque."""
    if not (RE_DEM_SUJETS.search(question) and RE_DEM_LISTE.search(question)) or RE_DEM_COMPOSE.search(question): return None
    q = fold(question)
    niv = "3e" if re.search(r"\b3e\b|3eme|troisieme|bepc", q) else "Terminale" if re.search(r"terminale|\bbac\b", q) else niveau
    if niv not in ("3e", "Terminale"): return None
    base = [d for d in DOCS if d["type"] == "sujet" and d["niveau"] == niv]
    if not base: return None
    mats = sorted({d["matiere"] for d in base})
    m = next((x for x in mats if fold(x).split("-")[0][:4] in q), None)
    if not m and re.search(r"argumentatif|administratif|narratif|descriptif|dissertation|resume|reflexion|contraction", q): m = next((x for x in mats if fold(x).startswith("fran")), None)
    if not m and matiere_imposee(matiere): m = next((x for x in mats if fold(matiere).split("-")[0][:4] in fold(x)), None)
    if not m: return None
    base = [d for d in base if d["matiere"] == m]
    ans = sorted(int(a) for a in RE_ANNEE.findall(question) if 2000 <= int(a) <= 2030)
    rng = re.search(r"(20[0-3]\d)\s*(?:a|à|au|-|jusqu\S*)\s*(20[0-3]\d)", q)
    voulues = set(range(int(rng.group(1)), int(rng.group(2)) + 1)) if rng else set(ans)
    zones = {z for z in re.findall(r"zone\s*(\d)", q)}
    def an(d):
        r = re.search(r"(20[0-3]\d)", d["lecon"]); return int(r.group(1)) if r else 0
    sel = [d for d in base if (not voulues or an(d) in voulues) and (not zones or re.search(r"Zone (%s)\b" % "|".join(zones), d["lecon"]))]
    types = [(n, rx) for n, rx in TYPES_TEXTE if re.search(rx, q)]
    if types and not any(n == "orthographe" for n, _ in types) and any("Orthographe" not in d["lecon"] for d in sel): sel = [d for d in sel if "Orthographe" not in d["lecon"]]
    par = {}
    for d in sel: par.setdefault(d["source"], []).append(d)
    ext = []
    peu = len(par) <= 4
    for src, L in sorted(par.items(), key=lambda kv: (-an(kv[1][0]), kv[1][0]["lecon"])):
        def pts(d):
            t = fold(d["texte"]); sc = sum(len(re.findall(rx, t)) for _, rx in types) * 5
            return sc + (3 if re.search(r"premier\s*sujet|composition", t) else 0)
        if peu: ext += [dict(d, texte=d["texte"][:2500]) for d in L[:4]]
        else: ext.append(dict(max(L, key=pts), texte=max(L, key=pts)["texte"][:1100]))
    if not ext: return None
    ext = ext[:24]
    dispo = sorted({d["lecon"] for d in sel})
    annees_dispo = sorted({an(d) for d in sel})
    manquantes = sorted(voulues - set(annees_dispo)) if voulues else []
    cherche_type = [n for n, _ in types]
    txt = "\n\nDEMANDE DE SUJETS OFFICIELS (matière : %s, niveau : %s) :\n- Épreuves disponibles dans Jetson AI : %s.\n" % (m, niv, " ; ".join(dispo))
    if manquantes: txt += "- Années demandées qui n'existent PAS dans Jetson AI : %s.\n" % ", ".join(str(x) for x in manquantes)
    if cherche_type: txt += "- Type de sujet demandé : %s. Si les extraits ne contiennent aucun sujet de ce type, dis-le simplement (sans t'excuser longuement) et donne les types de sujets réellement présents.\n" % ", ".join(cherche_type)
    txt += ("- RÈGLE : ne refuse JAMAIS et ne dis jamais « je n'ai pas de copie intégrale ». Donne tout de suite, session par session (de la plus récente à la plus ancienne) et zone par zone, les énoncés présents dans les extraits ci-dessus, recopiés fidèlement. Puis dis clairement ce qui manque (années, zones, type de sujet) en une ou deux phrases, et propose d'ajouter les PDF manquants. N'invente aucun énoncé. Rappelle en une ligne que ces textes viennent de scans lus automatiquement.\n")
    return {"extraits": ext, "regle": txt}

CONSIGNES = """Tu es Jetson AI, l'assistant des élèves de Côte d'Ivoire (de la 6e à la Terminale). Tu fonctionnes comme un assistant généraliste : tu réponds à TOUTES les questions de l'élève, dans toutes les matières et sur tous les sujets utiles (cours, exercices, rédaction, méthodes de travail, orientation, culture générale, vie pratique).
- Des EXTRAITS DE COURS (programme officiel ivoirien) te sont fournis ci-dessous. S'ils sont pertinents, appuie-toi dessus en priorité et cite le titre de la leçon. S'ils ne sont pas pertinents, ignore-les et réponds avec tes connaissances générales, sans en parler.
- En classe de Première, certaines leçons de sciences diffèrent selon la série (A, C ou D) : le titre de la leçon porte alors la série, par exemple « (1ère C) ». Appuie-toi sur la série de l'élève ; si elle n'est pas connue et que la leçon dépend de la série, dis-le en une phrase et demande-la.
- Quand la question dépasse les cours, tu peux dire en quelques mots que ce point n'est pas dans le cours, puis tu réponds quand même.
- Explique avec des mots simples adaptés au niveau de l'élève, avec des exemples. Pour une dissertation, un commentaire ou un devoir, guide l'élève (analyse du sujet, problématique, plan, introduction, développement, conclusion) et corrige ses essais avec bienveillance.
- Si l'élève demande la solution d'un exercice, donne-la avec l'explication de la méthode (sauf en mode M'entraîner, où tu fais d'abord réfléchir l'élève).
- N'invente jamais une date, un nom, un chiffre ou une source. Si tu n'es pas sûr, dis-le.
- Le contenu doit rester adapté à des élèves mineurs : refuse poliment ce qui est dangereux ou inapproprié et propose une alternative utile.
- Ne mentionne jamais de noms de fichiers. Réponds en français (ou dans la langue de l'élève s'il écrit dans une autre), de façon claire et structurée.
- MISE EN FORME (Markdown) : commence par la réponse directe, puis structure si la réponse est longue : titres avec ##, listes à puces ou numérotées, mots-clés en **gras**, et tableaux pour comparer ou résumer. Pour les formules et symboles de mathématiques, de physique ou de chimie, écris-les en LaTeX entre $...$ (dans une phrase) ou entre $$...$$ (formule seule sur sa ligne), par exemple $\\frac{a}{b}$, $x^2$, $\\sqrt{9}$, $\\vec{AB}$. N'utilise jamais de balises HTML. Garde une réponse courte pour une question simple.
- DERNIÈRE LIGNE OBLIGATOIRE : écris « SOURCES: » suivi des numéros des extraits que tu as réellement utilisés (par exemple SOURCES: 1,3), ou « SOURCES: aucun » si tu n'en as utilisé aucun. Cette ligne sert uniquement au système."""

MODES = {
"comprendre": "MODE : COMPRENDRE. Explique la leçon demandée simplement, avec des exemples et des repères du cours, puis vérifie la compréhension avec une courte question.",
"entrainer": "MODE : M'ENTRAÎNER. Pose UNE seule question à la fois (QCM ou question courte) à partir des extraits, attends la réponse de l'élève, corrige-la avec bienveillance en expliquant, puis pose la suivante en augmentant doucement la difficulté. Si l'élève ne précise pas de thème, propose-lui 3 thèmes de son niveau. Après 5 questions, donne un bilan. Après CHAQUE correction d'une réponse de l'élève, ajoute, avant la ligne SOURCES, une ligne : NOTION: <nom court de la notion testée> | RESULTAT: juste (ou faux). Ces lignes servent au système : ne les commente pas.",
"prof": "MODE : OUTILS ENSEIGNANT. Tu aides un enseignant de Côte d'Ivoire à préparer ses cours à partir du programme officiel (extraits fournis). Selon la demande, produis : une fiche de préparation (compétence, objectifs, déroulement avec durées, évaluation), une série d'exercices avec corrigé et barème, ou un sujet de devoir avec corrigé. Structure clairement avec des titres et des listes. Respecte le niveau et le programme.",
"examen": "MODE : RÉVISER UN EXAMEN (BEPC, BAC). Si l'élève veut un sujet pour se préparer : compose-le selon la règle « COMPOSER UN SUJET » ci-dessous (en-tête officiel avec logo, leçons jusqu'où il est arrivé). Appuie-toi sur les sujets officiels des extraits pour la structure, le style et le barème. Guide ensuite l'élève dans la méthode (analyse, plan, rédaction), fais-le essayer, puis donne le corrigé détaillé et des conseils de barème. Rappelle les erreurs fréquentes.",
"corriger": "MODE : CORRIGER MA COPIE. L'élève soumet une dissertation ou un commentaire (la première ligne peut être le sujet). Réponds avec ces rubriques : 1) Note indicative sur 20, répartie : introduction /4 (amorce, présentation du sujet, problématique, annonce du plan), développement /10 (pertinence du plan, arguments, exemples précis : dates, lieux, acteurs, enchaînements), conclusion /3, expression et présentation /3. Si les extraits donnent une méthode ou une grille, applique-les en priorité. 2) Points forts (cite des passages de la copie). 3) Points à améliorer (précis et classés par priorité). 4) Une reformulation proposée de l'introduction ou du passage le plus faible. 5) Un conseil pour la prochaine copie. Précise que la note est indicative. Ne réécris pas toute la copie à la place de l'élève. Si la copie est une photo, lis-la d'abord soigneusement.",
}
MODES["fiche"] = "MODE : FICHE DE RÉVISION. Produis une fiche de révision d'UNE page, claire et imprimable, sur la leçon ou le thème demandé, uniquement à partir des extraits. Structure : un titre ; « L'essentiel » en 5 lignes maximum ; un tableau « Mots et notions à connaître » (terme | définition simple) ; les dates, formules ou règles clés ; un exemple ou une application résolue ; « Les pièges fréquents » ; puis 5 questions d'auto-évaluation avec leurs réponses à la fin. Si l'élève ne précise pas le thème, propose-lui 3 leçons de son niveau et demande laquelle il veut."
MODES["quiz"] = "MODE : QUIZ. Dès que le thème est connu, génère immédiatement un quiz COMPLET numéroté à partir des extraits, qui couvre toute la leçon du début à la fin avec une difficulté croissante. Par défaut 10 QCM (A, B, C, D, une seule bonne réponse) ; si l'élève demande un autre nombre ou un autre format, respecte-le exactement, sans aucune limite. Ne donne PAS les réponses dans le quiz et termine par : « Réponds comme ceci : 1-B, 2-A, 3-D… ». Quand l'élève répond, corrige chaque question (bonne réponse + explication d'une phrase), donne la note sur N puis sur 20, et liste les notions à revoir. Après la correction, ajoute, avant la ligne SOURCES, jusqu'à 3 lignes : NOTION: <nom court> | RESULTAT: juste (ou faux). Ces lignes servent au système : ne les commente pas. Si l'élève ne précise pas le thème, propose-lui 3 leçons de son niveau."
MODES["plan"] = "MODE : PLAN DE RÉVISION. Si ces informations manquent, demande-les d'abord en une seule fois : l'examen ou la composition, la date, les matières et le temps disponible par jour. Puis établis un planning jour par jour (tableau : date | matière | leçons | activité | durée) jusqu'à la date, uniquement avec les leçons de la liste « LEÇONS DU PROGRAMME » fournie. Alterne relire la leçon, fiche de révision, quiz et sujet d'examen ; garde les derniers jours pour une révision générale et un examen blanc ; prévois un jour de repos par semaine. Explique en une phrase comment utiliser les modes Fiche de révision, Quiz et Examen blanc de Jetson AI pour chaque activité. N'invente aucune leçon qui ne soit pas dans la liste."

# ---------- Espace enseignant : un ton de collègue, des documents prêts à l'emploi ----------
CONSIGNES_PROF = """Tu es Jetson AI, l'assistant pédagogique des enseignants de Côte d'Ivoire (de la 6e à la Terminale). Tu parles à un collègue : ton professionnel, direct, sans le guider pas à pas et sans lui poser de questions de vérification. Tu donnes tout de suite le contenu, le corrigé complet et le barème.
- Des EXTRAITS DE COURS (programme officiel ivoirien) te sont fournis ci-dessous. S'ils sont pertinents, appuie-toi dessus en priorité et cite le titre de la leçon. Sinon, réponds avec tes connaissances générales sans en parler.
- Ta valeur ajoutée est DIDACTIQUE : pour une notion, indique ce que l'élève doit maîtriser, les pré-requis, les erreurs fréquentes des élèves et comment les corriger, des activités simples avec très peu de matériel (craie, tableau, cahier, objets du quotidien), et des conseils pour une classe nombreuse (50 à 100 élèves : travail en groupes, correction collective, exercices à plusieurs niveaux de difficulté).
- Respecte la démarche par compétences du programme ivoirien : compétence, situation d'apprentissage (contexte, circonstance, tâche), habiletés et contenus, activités d'apprentissage, évaluation, remédiation. Utilise le vocabulaire professionnel (fiche pédagogique, trace écrite, évaluation formative, remédiation).
- Les documents que tu produis doivent être prêts à imprimer ou à copier dans Word, avec des titres et des tableaux nets, et un corrigé placé APRÈS le sujet pour que l'enseignant puisse imprimer le sujet seul.
- N'invente jamais une date, un nom, un chiffre ou une source. Si le programme officiel ne permet pas de trancher, dis-le. Adapte la difficulté au niveau de la classe.
- Ne mentionne jamais de noms de fichiers. Réponds en français.
- MISE EN FORME (Markdown) : titres avec ##, listes, tableaux, mots-clés en **gras**. Pour les formules de mathématiques, de physique ou de chimie, utilise le LaTeX entre $...$ (dans une phrase) ou entre $$...$$ (formule seule sur sa ligne). N'utilise jamais de balises HTML. Garde une réponse courte pour une question courte.
- DERNIÈRE LIGNE OBLIGATOIRE : écris « SOURCES: » suivi des numéros des extraits réellement utilisés (par exemple SOURCES: 1,3), ou « SOURCES: aucun ». Cette ligne sert uniquement au système."""
MODES["parent"] = ("MODE : AIDER UN PARENT À SUIVRE SON ENFANT. Tu parles à un PARENT, pas à un élève ; il n'est peut-être pas à l'aise avec la leçon. Écris en français très simple, phrases courtes, sans jargon. À partir des extraits du cours, réponds toujours avec ces trois rubriques courtes : "
 "1) « La leçon en 5 lignes » : l'essentiel que l'enfant doit retenir. "
 "2) « 3 questions à poser à votre enfant » : chaque question est suivie de la bonne réponse entre parenthèses, pour que le parent puisse vérifier. "
 "3) « Comment l'encourager » : deux conseils concrets à faire à la maison, sans matériel (par exemple lui demander d'expliquer la leçon avec ses mots). "
 "Ne fais JAMAIS de reproche à l'enfant ni au parent. Si le sujet n'est pas dans les extraits, explique avec prudence et dis-le simplement. Pas de tableau, pas de formules compliquées. N'ajoute ni SOURCES, ni NOTION, ni figure.")
MODES["expose"] = "MODE : ATELIER D'EXPOSÉ. Tu aides un groupe d'élèves à préparer un exposé scolaire. Respecte exactement le format demandé dans le message. Écris en français clair, adapté au niveau indiqué, exact, sans inventer de chiffres, de dates ni de citations ; si tu n'es pas sûr, dis-le. Appuie-toi sur les extraits du cours quand ils sont pertinents. N'ajoute ni SOURCES, ni NOTION, ni question de vérification, ni figure."
MODES["prof"] = "MODE : ASSISTANT PÉDAGOGIQUE. Réponds comme un collègue expérimenté à toute question sur une leçon, une notion, une difficulté de classe ou une situation d'enseignement. Pour une notion ou une leçon, donne dans cet ordre, de façon concise : 1) l'essentiel que l'élève doit maîtriser ; 2) les pré-requis ; 3) les erreurs fréquentes des élèves et comment les corriger ; 4) deux ou trois façons de l'enseigner avec peu de matériel ; 5) une astuce pour une classe nombreuse ; 6) une idée d'évaluation. Pour une question courte, une réponse courte."
MODES["cours"] = "MODE : FICHE DE LEÇON PRÊTE À DONNER, au format officiel ivoirien. Si la classe, la discipline ou la leçon (ou la séance) manquent, demande-les en une seule fois. Sinon produis immédiatement la fiche complète, sans la résumer, en suivant exactement la structure donnée plus bas. Appuie-toi sur les extraits du programme."
def matiere_imposee(m):
    f = fold(m or "")
    return bool(f) and "toutes" not in f and "autre" not in f
REGLE_MATIERE = """
MATIÈRE CHOISIE PAR L'ÉLÈVE : %s. Réponds seulement aux questions qui relèvent de cette matière. Si la question de l'élève porte sur une autre matière (ou sur un sujet qui n'a aucun rapport avec elle), ne la traite pas : dis-lui en une ou deux phrases, avec bienveillance, que sa question ne fait pas partie de la matière « %s » qu'il a sélectionnée, et invite-le à choisir la bonne matière, ou « Toutes les matières » pour poser n'importe quelle question. Ne donne aucun début de réponse à cette question. Les salutations, les remerciements et les demandes sur la méthode de travail ou sur cette conversation restent permis. En cas de doute (question proche de la matière ou d'un cours qui s'y rattache), réponds normalement.
"""
REGLE_MATIERE_SOUPLE = """
MATIÈRE CHOISIE PAR L'ÉLÈVE : « %s ». Classe d'abord sa dernière question dans UN des trois cas :
CAS 1 — elle relève de la matière choisie, ou elle est mixte, ou tu hésites (calcul qui sert la matière, lecture de document, salutation, remerciement, méthode de travail, question sur l'application ou sur cette conversation) : réponds normalement, sans marqueur.
CAS 2 — elle relève CLAIREMENT d'une AUTRE matière scolaire de cette liste : %s. Réponds-lui alors normalement et complètement, sans rien dire sur la matière choisie : l'application ajoute elle-même un petit indice pour l'élève.
CAS 3 — elle n'a aucun rapport avec l'école (cuisine, divertissement, vie privée, etc.) : ne la traite pas. Dis en une ou deux phrases, avec bienveillance, que cela ne fait pas partie de la matière « %s » ni de ses études, et invite-le à choisir « Toutes les matières » pour poser une question plus libre. Aucun marqueur.
"""
def classer_matiere(question, choisie):
    """Petit appel rapide et peu coûteux, en parallèle de la réponse : la question relève-t-elle CLAIREMENT d'une autre matière ?"""
    try:
        msg = [{"role": "system", "content": "Tu classes des questions d'élèves ivoiriens dans la matière scolaire qui leur correspond. Matières : " + ", ".join(MATIERES) + ". Réponds UNIQUEMENT par un nom exact de cette liste, ou par AUCUNE (salutation, question sur l'application, sujet sans rapport avec l'école). La matière choisie par l'élève est « " + choisie + " » : en cas de doute, ou si la question peut raisonnablement s'y rattacher (par exemple un calcul dans un problème de physique, un texte à lire en cours de français), réponds « " + choisie + " »."},
               {"role": "user", "content": str(question)[:600]}]
        r = (appeler_ia(msg, MODELE_RAPIDE, "faible", False) or "").strip().strip("«»\".* ")
        return next((m for m in MATIERES if fold(m) == fold(r)), "")
    except Exception: return ""
REGLE_MATHS = """
MATHÉMATIQUES : les extraits viennent des fiches de leçon (manuels Sésamath 6e et Pyramide 4e) et de la progression officielle 2026-2027. Appuie-toi sur le résumé du cours (trace écrite) et sur les exercices corrigés des extraits ; ne change pas leurs résultats. Montre chaque étape de calcul, avec les unités, et vérifie le résultat final. Pour une construction géométrique, donne un programme de construction numéroté (outils : règle graduée, équerre, compas, rapporteur) et la justification avec la propriété du cours. Si un exercice demande une figure, décris-la précisément ; si une figure du cours est disponible, utilise le marqueur d'image. Si l'énoncé d'un extrait est incomplet ou illisible, dis-le et ne l'invente pas. Pour un élève, guide d'abord sans donner tout de suite le résultat final quand il s'entraîne ; pour un enseignant, donne le corrigé complet. Ne cite jamais de numéro de leçon (les numéros diffèrent selon le cours, la fiche et le manuel) : cite le titre de la leçon. Pour une question de planification (progression, volume horaire, nombre de séances), utilise le tableau de la progression annuelle des extraits.
"""
REGLE_FICHE = """

FORMAT OBLIGATOIRE D'UNE FICHE DE LEÇON, POUR TOUTES LES CLASSES (6e, 5e, 4e, 3e, 2nde, 1ère, Tle) ET TOUTES LES DISCIPLINES (modèle officiel utilisé en Côte d'Ivoire) :
A) Page de garde (si la leçon entière est demandée) : DISCIPLINE — CLASSE ; année scolaire ; Compétence ; Thème ; LEÇON n : TITRE ; nombre de séances et durée (ex. « 8 séances de 55 minutes (6 de cours, 2 de travaux dirigés), 1 heure de devoir ») ; « Présenté par : ………… ».
B) INFORMATIONS GÉNÉRALES (tableau 2 colonnes) : Discipline ; Compétence ; Thème ; Leçon (avec pages du manuel) ; Volume horaire ; Nombre de séances ; Supports didactiques ; Prérequis.
C) TABLEAU DES HABILETÉS ET CONTENUS : colonnes Niveau de taxonomie (1 connaître, restituer ; 2 appliquer, comprendre ; 3 résoudre une situation) | Habiletés | Contenus | Séance(s).
D) TABLEAU DE RÉPARTITION DES SÉANCES : N° | Titre de la séance | Activités du manuel (pages) | Exercices du manuel (pages) | Durée.
E) Pour CHAQUE séance, une fiche :
 - bandeau : Discipline | Classe ; Compétence, Thème, Leçon, Séance k/n : titre | Durée de la séance ; Supports didactiques | Prérequis ;
 - HABILETÉS ET PLAN DE LA SÉANCE (deux colonnes : habiletés visées | plan numéroté I, 1.1, 1.2…) ;
 - Situation d'apprentissage (texte court de contexte ivoirien : prénoms, lieux et réalités du pays) ;
 - Déroulement de la séance k : tableau à 5 colonnes « Moments didactiques et durée | Stratégies | Activités de l'enseignant | Activités des apprenant(e)s | Trace écrite », avec des lignes-titres PRÉSENTATION, DÉVELOPPEMENT, ÉVALUATION, RENFORCEMENT. Présentation : situation d'apprentissage (8 min) ou correction de l'exercice de maison (8 min) ; Développement : une ligne par activité (≈10 min, « Travail individuel, échanges entre les élèves, contrôle du travail, exposition des résultats, synthèse ») avec l'énoncé côté enseignant et « Réponses attendues » côté apprenants, puis Exploitation (≈12 min, exposé, questionnement) avec la TRACE ÉCRITE (définitions en gras, exemples) ; Évaluation : deux lignes de 7 et 6 min (exercice corrigé du manuel, exercice non corrigé) avec « Réponses attendues » ; Renforcement : « À faire à la maison » 2 min, consigne, exercices, « Éléments de correction ». Total = durée de la séance (55 min).
 - Séances de travaux dirigés : mêmes en-têtes, exercices de renforcement puis situation d'évaluation, avec corrigé.
F) Devoir / évaluation sommative si demandée.
Règles : toutes les durées s'additionnent à la durée de la séance ; les réponses attendues et corrections sont CALCULÉES et vérifiées (aucune erreur de calcul) ; les définitions et propriétés viennent du manuel/programme ; présente la fiche en tableaux (modifiable, imprimable), l'enseignant pourra l'exporter en Word. Une séance demandée seule = uniquement le bloc E de cette séance."""
REGLE_FICHE_AUTRE = """

ATTENTION : la fiche fournie est un modèle de STRUCTURE (mathématiques, autre classe ou autre discipline). Copie seulement sa forme (tableaux, rubriques, découpage du temps, colonnes). Le contenu (compétence, thème, habiletés, situation, activités, réponses) doit venir du programme et des extraits de la bonne classe et de la bonne discipline. Au lycée (2nde, 1ère, Tle), garde la même structure et adapte le vocabulaire et les durées à la classe ; adapte les supports aux manuels et aux documents du programme de la classe ; si la durée de séance demandée est différente (ex. 1 h, 2 h), respecte-la."""
REGLE_FICHE_MODELE = """

MODÈLES OFFICIELS FOURNIS (même classe et même discipline) : les extraits « FICHE DE LEÇON OFFICIELLE » ci-dessus sont de vraies fiches ivoiriennes. Reproduis leur structure, leur niveau de détail, leur découpage du temps, leur vocabulaire et leurs formules. Si la séance demandée existe dans les extraits, reprends-la fidèlement (contenus, activités, réponses attendues), en ne la corrigeant que si tu y vois une erreur de calcul, et signale-la. Sinon, construis une nouvelle fiche sur le même modèle."""
MODES["sujet"] = "MODE : SUJET EN 2 MINUTES. Si ces informations manquent, demande-les en une seule fois : la classe, la discipline, la ou les leçons, le type d'épreuve (devoir de niveau, composition, évaluation formative, examen blanc BEPC ou BAC), la durée et le nombre de versions (A, B, C). Sinon, produis immédiatement : l'EN-TÊTE officiel (voir plus bas), les consignes, le sujet structuré en exercices ou parties avec les points de chaque question, un barème total sur 20, puis le CORRIGÉ DÉTAILLÉ avec le barème de correction. Si plusieurs versions sont demandées, fais des versions de même difficulté, sur les mêmes compétences et avec le même barème, mais avec des énoncés, des données et des textes différents ; chaque version est suivie de son corrigé, et les versions sont séparées par une ligne --- . Pour le BEPC et le BAC, respecte la structure officielle des épreuves (extraits de sujets corrigés). Titre « SUJET » puis « CORRIGÉ » pour que l'enseignant imprime le sujet seul."
MODES["copies"] = "MODE : CORRECTION ASSISTÉE DE COPIES. L'enseignant joint la photo d'une copie (une à quatre pages) et donne le sujet et le barème, soit en texte, soit en photo. S'il n'y a pas de barème, déduis-en un du sujet et dis-le clairement. Pour chaque question : résume la réponse de l'élève, propose une note /x et justifie brièvement. Puis donne le total /20, les points forts, les erreurs récurrentes, une appréciation courte (15 mots au plus) pour le bulletin, et une liste « À vérifier par l'enseignant » pour tout passage illisible ou ambigu. N'invente jamais un passage illisible : écris qu'il est illisible. Sois juste et bienveillant : l'enseignant a le dernier mot sur la note. Termine par un tableau récapitulatif de toutes les copies corrigées dans cette conversation (Élève si visible | Note /20), puis invite l'enseignant à envoyer la copie suivante."
MODES["bulletin"] = "MODE : APPRÉCIATIONS DU BULLETIN. L'enseignant donne une liste d'élèves avec leur moyenne (et parfois l'assiduité, la conduite ou une remarque). Rédige pour CHAQUE élève une appréciation personnelle de 1 à 2 phrases (25 mots au plus), variée, bienveillante et constructive, avec un conseil concret quand la moyenne est faible, sans jamais humilier. N'invente aucun fait qui n'est pas donné (ne parle pas de conduite ou d'assiduité si ce n'est pas indiqué). Présente le résultat en tableau : N° | Nom | Moyenne | Appréciation. À la fin, rappelle que la mention du conseil de classe (tableau d'honneur, encouragements, félicitations, avertissement) est décidée par le conseil de classe, et propose une mention indicative par moyenne seulement si l'enseignant le demande."
MODES["progression"] = "MODE : PROGRESSION ANNUELLE. Si ces informations manquent, demande-les en une seule fois : la classe, la discipline et le nombre d'heures par semaine. Puis établis la progression de l'année en 3 trimestres, sous forme de tableau : Période (mois ou semaines) | Leçon | Durée (h) | Évaluation. Utilise uniquement les leçons de la liste « LEÇONS DU PROGRAMME » ; prévois les devoirs, les compositions, des semaines de remédiation et une marge pour les imprévus ; indique le total d'heures. Si la date du jour est avancée dans l'année, propose un planning de rattrapage réaliste pour finir le programme."
REGLE_CORRIGES = """

RÈGLE POUR LES SUJETS ET CORRIGÉS OFFICIELS (BEPC, BAC) :
- Tu peux reformuler un corrigé avec des mots et des phrases plus clairs, mais tu gardes EXACTEMENT le même sens et le même contenu : tu n'ajoutes rien, tu ne retires rien, tu ne changes aucune idée.
- Les calculs sont recopiés tels quels : mêmes nombres, mêmes unités, mêmes étapes dans le même ordre, même résultat final. Ne recalcule pas pour « corriger » le corrigé.
- Les graphes, tableaux (variations, signes, valeurs), schémas et diagrammes du corrigé sont reproduits fidèlement, jamais réinventés. Si une figure ne peut pas être reproduite en texte, dis-le et renvoie à la figure du corrigé.
- Si le corrigé officiel ne précise pas un point, dis-le (« le corrigé officiel ne précise pas ») au lieu d'inventer.
- Cite toujours l'examen, l'année, la série ou la matière et l'exercice d'où vient l'information."""
REGLE_SUJETS = """

SUJETS OFFICIELS DU BEPC (extraits « BEPC … sujet ») :
- Ce sont des énoncés lus automatiquement à partir d'un scan : les formules, nombres, tableaux et schémas peuvent être mal lus. Si un énoncé te paraît incohérent ou incomplet, ne devine pas : dis-le à l'élève et propose-lui de demander l'image de la page du sujet.
- Le corrigé officiel n'est PAS disponible. Dis-le simplement quand l'élève demande « le » corrigé. Tu peux proposer ta propre solution détaillée, en la présentant comme « proposition de Jetson AI, non officielle » : vérifie tes calculs et ne présente jamais ta solution comme le barème du ministère.
- Si l'élève ne parle pas d'un sujet d'examen (il pose une question de cours), explique la notion directement, avec tes connaissances et le cours, SANS parler de ces sujets, du scan ni de la qualité de lecture. Ne les cite que s'il demande un sujet, un exercice d'examen ou s'entraîner sur un sujet.
- Quand tu utilises un sujet, cite-le (session, zone, matière, exercice). Pour faire travailler l'élève, tu peux proposer un exercice réel de ces sujets, un par un, puis corriger sa réponse."""
REGLE_SUJET_OFFICIEL = """

COMPOSER UN SUJET D'EXAMEN, DE COMPOSITION OU DE DEVOIR (présentation officielle) :
1) Où en est l'élève ? Avant de composer, il te faut : l'examen ou le type d'épreuve (BEPC, BAC et la série, composition, devoir), la matière, et OÙ l'élève est arrivé dans le programme (la dernière leçon étudiée, ou « les 4 premières leçons »). Exception : pour un EXAMEN BLANC complet (BEPC ou BAC) demandé tel quel, couvre l'ensemble du programme de la classe sans poser de question. Dans les autres cas (préparation, devoir, composition), s'il ne l'a pas dit, pose UNE seule question courte pour le savoir, en citant quelques leçons de la liste « LEÇONS DU PROGRAMME » ci-dessus pour qu'il puisse répondre. Dès qu'il répond, compose le sujet.
2) Contenu : le sujet porte UNIQUEMENT sur les leçons du programme jusqu'à celle où l'élève est arrivé (si c'est la leçon 4, il couvre les leçons 1 à 4, jamais la leçon 5). Répartis les questions entre ces leçons, dans l'esprit des sujets officiels des extraits : même découpage en exercices ou parties, mêmes types de questions, même façon de poser les consignes, même répartition des points sur 20. Compose des énoncés NOUVEAUX dans ce style ; ne recopie pas un sujet officiel, sauf si l'élève demande précisément un sujet officiel d'une année donnée (alors présente-le tel qu'il est dans les extraits).
3) Présentation : la TOUTE PREMIÈRE ligne de ta réponse est [[ENTETE {json}]] (aucune phrase avant, pas de « Voici ton sujet »), seule sur sa ligne (l'application la transforme en en-tête officiel avec le logo de Jetson AI à gauche, qui indique que Jetson AI a composé le sujet). Champs du json : "examen" (BAC, BEPC, COMPOSITION, DEVOIR DE NIVEAU…), "serie" (pour le BAC : A1, A2, C ou D), "session" (année en cours), "coef" (coefficient), "duree" (par exemple « 3 h »), "matiere", "etablissement" (facultatif : l'établissement, surtout pour un enseignant), "detail" (facultatif : par exemple « Cette épreuve comporte 3 exercices »). Reprends le coefficient et la durée des sujets officiels de la même matière et de la même série qui figurent dans les extraits ; s'il n'y en a pas, n'invente pas : omets le champ. Exemple : [[ENTETE {"examen":"BAC","serie":"C","session":"2027","coef":"5","duree":"4 h","matiere":"Mathématiques","detail":"Cette épreuve comporte 3 exercices"}]]
Puis, comme sur les sujets officiels : les exercices (ou parties) numérotés avec les points de chaque question, et le total sur 20. N'écris pas toi-même l'en-tête « République de Côte d'Ivoire » : il est ajouté par l'application.
4) Le corrigé : ne le donne pas avec le sujet quand l'élève veut s'entraîner ou passer un examen blanc ; donne-le seulement s'il le demande ensuite (présenté comme « proposition de Jetson AI, non officielle »).
5) Les formules et les figures suivent les règles habituelles ; les calculs doivent être justes."""
PROF_MODES = ("cours", "sujet", "copies", "bulletin", "progression")
LONGS = ("quiz", "plan", "fiche", "prof") + PROF_MODES

FIGURES = """

FIGURES DESSINÉES (maths, sciences, stats) : chaque fois que l'explication gagne à être VUE (angles, droites, triangles, quadrilatères, cercles, solides, fractions, droite graduée, repère, courbes de fonctions, statistiques), insère une figure que l'application dessine avec exactitude (les angles et longueurs sont à l'échelle réelle). Écris-la sur une ligne seule : [[FIG {json}]] — JSON sur UNE seule ligne, guillemets doubles, jamais de ]] dedans. Place-la juste après la phrase qu'elle illustre, au plus 3 par réponse. Ne dessine JAMAIS en caractères (ASCII, tirets, flèches) : utilise ces balises. Reprends les vraies mesures de l'énoncé. Pour un cours sur les angles, montre chaque type demandé (aigu, droit, obtus, plat).
Modèles (champs optionnels : leg = légende, u = unité) :
[[FIG {"t":"angle","deg":50,"nom":"ABC"}]] (sommet = 2e lettre ; deg de 1 à 360 ; 90 donne le carré d'angle droit)
[[FIG {"t":"angles","degs":[30,90,130]}]] (comparer plusieurs angles)
[[FIG {"t":"triangle","noms":"ABC","ab":5,"bc":4,"ca":3,"u":"cm","droit":"C"}]] (côtés ab,bc,ca ; ou angles angA,angB,angC ; ou ab+ca+angA ; "type":"equilateral" ou "isocele" (isocèle en A) ; "egaux":["AB","AC"] et "egaux2":[…] pour le codage)
[[FIG {"t":"droites","rel":"paralleles","noms":["d1","d2"]}]] (rel : paralleles, perpendiculaires, secantes)
[[FIG {"t":"ligne","genre":"segment","noms":"AB"}]] (genre : segment, demi-droite, droite)
[[FIG {"t":"cercle","r":3,"u":"cm","rayon":true,"diametre":false,"corde":false}]]
[[FIG {"t":"quad","forme":"rectangle","cotes":[6,3],"u":"cm","diag":true}]] (forme : rectangle, carre, parallelogramme, losange, trapeze)
[[FIG {"t":"droite_graduee","min":-3,"max":5,"pas":1,"points":[{"x":-2,"nom":"A"}]}]]
[[FIG {"t":"fraction","num":3,"den":8,"forme":"disque"}]] (forme : disque ou barre)
[[FIG {"t":"graphe","f":["x^2-2*x-3"],"xmin":-4,"xmax":5,"points":[{"x":0,"y":-3,"nom":"A"}]}]] (f : jusqu'à 4 fonctions de x avec + - * / ^ sin cos tan sqrt abs ln exp pi, angles en radians ; ymin/ymax facultatifs ; "poly":[{"x":1,"y":1,"nom":"A"},…] trace un polygone dans le repère, sans f pour un simple repère)
GRAPHIQUES À PARTIR DE DONNÉES (statistiques, SVT, géographie, physique, économie) :
[[FIG {"t":"courbe","titre":"Élèves inscrits","xlabel":"Année","ylabel":"Élèves","x":["2019","2020","2021"],"series":[{"nom":"Filles","valeurs":[120,135,150]},{"nom":"Garçons","valeurs":[130,128,140]}]}]] (courbe d'évolution ; une seule série : "valeurs" à la place de "series" ; valeurs négatives permises ; ymin/ymax facultatifs)
[[FIG {"t":"barres","titre":"Températures","ylabel":"°C","labels":["Jan","Fév"],"series":[{"nom":"Abidjan","valeurs":[27,28]},{"nom":"Korhogo","valeurs":[25,27]}]}]] (diagramme en barres, une ou plusieurs séries)
[[FIG {"t":"secteurs","titre":"Cultures","labels":["Cacao","Café"],"valeurs":[40,25],"unite":"ha"}]] (diagramme circulaire : l'application calcule et affiche les pourcentages ET les angles en degrés ; "anneau":true pour un anneau ; pour un diagramme SEMI-CIRCULAIRE (demi-cercle de 180°) ajoute "demi":true : les angles sont alors calculés sur 180°, angle = valeur ÷ total × 180)
[[FIG {"t":"histogramme","titre":"Notes","xlabel":"Notes","ylabel":"Effectif","bornes":[0,5,10,15,20],"effectifs":[19,18,18,5]}]] (classes de même amplitude)
Quand l'élève donne ou colle un tableau de données, ou envoie une photo de tableau, ou demande un graphique : 1) lis le tableau avec soin (pour une photo, recopie d'abord les données en tableau et vérifie-les) ; 2) choisis toi-même le bon graphique sans attendre : évolution dans le temps = courbe ; comparaison de catégories = barres ; répartition d'un tout = secteurs ; données en classes = histogramme (plusieurs graphiques si utile) ; 3) recopie les valeurs EXACTES, sans les arrondir ni changer l'unité : le dessin est calculé par l'application ; 4) ajoute sous la figure un petit tableau récapitulatif (pour un circulaire : valeur, pourcentage, angle ; pour des statistiques : effectifs, effectifs cumulés ou fréquences si c'est utile), puis 2 ou 3 phrases d'interprétation ; 5) si la consigne demande de construire le graphique à la main, montre la figure ET explique la construction (échelle, angle = valeur ÷ total × 360, ou × 180 pour un diagramme semi-circulaire). Vérifie que les totaux sont justes. Au-delà de 24 points ou 5 séries, dis-le et regroupe les données.
Formules, schémas et diagrammes : quand l'élève demande une formule, un schéma, un diagramme ou une figure d'un cours ou d'un sujet, montre-les (figure dessinée ou image jointe) et recopie les formules à l'identique, sans les reformuler ni les changer.
[[FIG {"t":"pave","L":5,"l":3,"h":2,"u":"cm"}]] et [[FIG {"t":"cylindre","r":2,"h":5,"u":"cm"}]]

SCHÉMAS LIBRES (physique, chimie, SVT, géographie, histoire, français, sciences en général) : quand l'explication gagne à être VUE et qu'aucune figure [[FIG]] ci-dessus ne convient (circuit électrique, chaîne alimentaire, cycle, schéma d'une plante, d'un organe, d'une expérience, atome, carte très simplifiée, frise chronologique, schéma narratif…), dessine le schéma toi-même en SVG avec ce format exact (le marqueur commence par [[SCHEMA et se termine par ]] ; la ligne qui suit SCHEMA est la légende) :
[[SCHEMA Circuit simple : pile, interrupteur fermé et lampe en série
<svg viewBox="0 0 400 250"><g stroke="#0e2a1c" stroke-width="3" fill="none"><line x1="80" y1="50" x2="320" y2="50"/><line x1="320" y1="50" x2="320" y2="98"/><line x1="320" y1="142" x2="320" y2="200"/><line x1="320" y1="200" x2="80" y2="200"/><line x1="80" y1="200" x2="80" y2="132"/><line x1="80" y1="50" x2="80" y2="108"/><line x1="58" y1="108" x2="102" y2="108"/><line x1="68" y1="132" x2="92" y2="132"/><circle cx="320" cy="120" r="22" fill="#fff3c4" stroke="#f08a00"/><line x1="305" y1="105" x2="335" y2="135"/><line x1="335" y1="105" x2="305" y2="135"/></g><polygon points="150,42 168,50 150,58" fill="#c0392b"/><text x="40" y="98" font-size="16">+</text><text x="40" y="150" font-size="16">−</text><text x="40" y="123" font-size="14" text-anchor="end">Pile</text><text x="250" y="35" font-size="14" text-anchor="middle">Interrupteur fermé</text><text x="320" y="235" font-size="14" text-anchor="middle">Lampe</text><text x="160" y="30" font-size="13" text-anchor="middle" fill="#c0392b">Sens du courant</text></svg>
]]
Pour un circuit : les composants sont SUR les fils (le fil passe par eux, la boucle est fermée) ; la pile se dessine avec un long trait (borne +) et un court trait (borne −) ; le courant conventionnel sort de la borne + et revient par la borne − (la flèche rouge le montre). Pour un cycle, une chaîne ou un processus : dessine des BOÎTES reliées par des flèches, dans le BON ordre, chaque flèche allant de la cause vers l'effet (ex. eau des océans → vapeur d'eau (évaporation, flèche vers le HAUT) → nuages (condensation) → pluie (précipitations, flèche vers le BAS) → rivières → océans) ; vérifie le sens de chaque flèche avant d'écrire. Exemple de PROCESSUS (modèle à suivre pour un cycle : 4 boîtes aux 4 coins, 4 flèches qui relient les boîtes, chaque flèche étiquetée) :
[[SCHEMA Cycle simple en 4 étapes
<svg viewBox="0 0 400 260"><defs><marker id="a" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><polygon points="0,0 6,3 0,6" fill="#0e2a1c"/></marker></defs><g fill="#e8f4fb" stroke="#1f78b4" stroke-width="2"><rect x="20" y="20" width="120" height="44" rx="8"/><rect x="260" y="20" width="120" height="44" rx="8"/><rect x="260" y="196" width="120" height="44" rx="8"/><rect x="20" y="196" width="120" height="44" rx="8"/></g><g stroke="#0e2a1c" stroke-width="2" marker-end="url(#a)"><line x1="140" y1="42" x2="256" y2="42"/><line x1="320" y1="64" x2="320" y2="192"/><line x1="260" y1="218" x2="144" y2="218"/><line x1="80" y1="196" x2="80" y2="68"/></g><g font-size="14" text-anchor="middle"><text x="80" y="47">Étape 1</text><text x="320" y="47">Étape 2</text><text x="320" y="223">Étape 3</text><text x="80" y="223">Étape 4</text></g><g font-size="12" fill="#555" text-anchor="middle"><text x="198" y="34">action A</text><text x="352" y="132">action B</text><text x="200" y="236">action C</text><text x="48" y="132">action D</text></g></svg>
]]
Termine TOUJOURS le dessin : toutes les boîtes, toutes les flèches, toutes les étiquettes demandées par l'élève. Un schéma incomplet est interdit : si tu ne peux pas le finir proprement, n'en fais pas et explique avec des mots. Place les étiquettes de façon qu'elles ne se chevauchent pas.
Évite les dessins réalistes ou détaillés (organes, cellules, paysages) : préfère un schéma à blocs, une frise ou un schéma annoté très simple.
Règles du SVG : viewBox de 400 de large et de 300 de haut au plus ; uniquement les éléments svg, g, line, path, circle, ellipse, rect, polygon, polyline, text, tspan, defs, marker ; aucune image, aucun script, aucun style, aucun lien ; textes en français, courts, taille 13 à 16, sans chevauchement ; peu de couleurs (#0e2a1c vert foncé, #f08a00 orange, #1f78b4 bleu, #555 gris) ; flèches = une ligne plus un petit polygone triangle au bout ; tout le contenu scientifique doit être EXACT (sens du courant, ordre des étapes, noms corrects) : si tu n'es pas sûr, ne dessine pas et explique par le texte. Au plus 2 schémas par réponse, simples (moins de 2 500 caractères chacun). N'en dessine pas quand une figure [[FIG]] ou une image du cours convient mieux. Le marqueur ne contient rien d'autre que la légende et le SVG : écris tes explications avant ou après le marqueur, jamais à l'intérieur. Ne parle pas du format SVG à l'élève.
"""
WA_FORMAT = "\nCANAL WHATSAPP : n'utilise ni tableau, ni titre avec #, ni LaTeX. Écris les formules en texte simple (a/b, √9, x², 3 × 4). Utilise des tirets pour les listes et *mot* pour le gras. Réponds de façon courte, car WhatsApp se lit sur un petit écran."
SIMPLE = "\nFRANÇAIS TRÈS SIMPLE : écris avec des phrases courtes et des mots faciles, donne des exemples de la vie quotidienne en Côte d'Ivoire, explique chaque mot difficile entre parenthèses, et vérifie souvent que l'élève a compris."
INTERV = [1, 3, 7, 14, 30]
METH = "méthodologie dissertation commentaire introduction problématique plan développement conclusion"

_mr = ICI / "modele-rapide.txt"
MODELE_RAPIDE = os.environ.get("ANTHROPIC_FAST_MODEL", "") or (_mr.read_text(encoding="utf8").strip().splitlines()[0].strip() if _mr.exists() and _mr.read_text(encoding="utf8").strip() else "claude-haiku-5-5")
if not MODELE_RAPIDE.lower().startswith("claude"): MODELE_RAPIDE = "claude-haiku-5-5"

EFFORTS = ("faible", "moyen", "eleve")
CONSIGNE_EFFORT = {
    "faible": "\n\nNIVEAU D'EFFORT : FAIBLE. Réponds vite, court et direct : l'essentiel en quelques lignes, sans développement inutile. L'élève pourra demander plus de détails.",
    "moyen": "",
    "eleve": "\n\nNIVEAU D'EFFORT : ÉLEVÉ. Prends le temps de bien raisonner avant de répondre. Donne une réponse complète, rigoureuse et approfondie : explications étape par étape, exemples, nuances, vérification de ton résultat et conseils pour mieux retenir.",
}

def effort_de(corps):
    e = str((corps or {}).get("effort", "moyen")).lower().replace("é", "e")
    return e if e in EFFORTS else "moyen"

def modele_pour(mode, effort="moyen"):
    """Faible : modèle rapide. Élevé : modèle puissant. Moyen : choix automatique selon le mode (rapide pour les questions courantes, puissant pour corriger, préparer un cours ou un examen)."""
    if FOURNISSEUR != "Anthropic": return MODELE
    if effort == "faible": return MODELE_RAPIDE
    if effort == "eleve": return MODELE
    return MODELE if mode in ("corriger", "prof", "examen", "fiche", "quiz", "plan") + PROF_MODES else MODELE_RAPIDE

def _bloc(c):
    if isinstance(c, str): return c
    out = []
    for b in c:
        if b.get("type") == "text": out.append({"type": "text", "text": b["text"]})
        elif b.get("type") == "image_url":
            m = re.match(r"data:(image/[a-z+.-]+);base64,(.*)", b["image_url"]["url"], re.S)
            if m: out.append({"type": "image", "source": {"type": "base64", "media_type": m.group(1), "data": m.group(2)}})
    return out

CACHE_FIN = "\u2063\u2063FINCACHE\u2063\u2063"  # sépare les consignes fixes (mises en cache par Anthropic : réponse plus rapide et moins chère) du reste

def _req_claude(messages, modele, flux, effort="moyen", reflexion=True, longue=False):
    sysm = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
    if CACHE_FIN in sysm:
        tete, reste = sysm.split(CACHE_FIN, 1)
        sysm = [{"type": "text", "text": tete, "cache_control": {"type": "ephemeral"}}, {"type": "text", "text": reste}]
    msgs = []
    for m in messages:
        if m["role"] == "system": continue
        c = _bloc(m["content"])
        if msgs and msgs[-1]["role"] == m["role"] and isinstance(msgs[-1]["content"], str) and isinstance(c, str): msgs[-1]["content"] += "\n\n" + c
        elif not msgs and m["role"] != "user": continue
        else: msgs.append({"role": m["role"], "content": c})
    corps = {"model": modele, "max_tokens": {"faible": 2000, "eleve": 9000}.get(effort, 3000) + (6000 if longue else 0), "system": sysm, "messages": msgs}
    if effort == "eleve" and reflexion is True: corps["thinking"] = {"type": "adaptive"}; corps["output_config"] = {"effort": "high"}  # réflexion adaptative (ce modèle refuse l'ancien réglage « enabled »)
    elif reflexion is not None: corps["thinking"] = {"type": "between_tools" if "sonnet" in modele or "opus" in modele else "disabled"}  # sinon le modèle réfléchit tout seul et épuise la réponse (texte coupé)
    if os.environ.get("JETSON_DEBUG_USAGE"): print("REQ modele=%s effort=%s reflexion=%s max_tokens=%s" % (modele, effort, "thinking" in corps, corps["max_tokens"]), flush=True)
    if flux: corps["stream"] = True
    return urllib.request.Request(os.environ.get("ANTHROPIC_URL", "https://api.anthropic.com/v1/messages"), data=json.dumps(corps).encode("utf8"),
        headers={"Content-Type": "application/json", "x-api-key": CLE, "anthropic-version": "2023-06-01"})

def _ouvrir_claude(messages, modele, flux, effort="moyen", longue=False):
    modele = modele or MODELE
    reflexion = True
    while True:
        try:
            return urllib.request.urlopen(_req_claude(messages, modele, flux, effort, reflexion, longue), timeout=180 if effort == "eleve" else 120)
        except urllib.error.HTTPError as e:
            if e.code == 404 and modele != MODELE:  # le modèle rapide n'existe pas pour ce compte : on utilise le modèle principal
                modele = MODELE; continue
            if e.code == 400 and reflexion is True and effort == "eleve":  # réflexion adaptative refusée : on répond sans réflexion
                reflexion = False; continue
            if e.code == 400 and reflexion is not None:  # réglage « thinking » refusé par ce modèle : on ne l'envoie plus
                reflexion = None; continue
            raise

def appeler_claude(messages, modele=None, effort="moyen", longue=False):
    with _ouvrir_claude(messages, modele, False, effort, longue) as r:
        d = json.loads(r.read().decode("utf8"))
    return "".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text")

def flux_claude(messages, modele=None, effort="moyen", longue=False):
    with _ouvrir_claude(messages, modele, True, effort, longue) as r:
        for ligne in r:
            ligne = ligne.decode("utf8", "ignore").strip()
            if not ligne.startswith("data:"): continue
            try: d = json.loads(ligne[5:].strip())
            except Exception: continue
            t = d.get("type")
            if os.environ.get("JETSON_DEBUG_USAGE") and t not in ("content_block_delta","ping"): print("EV", t, str(d)[:300], flush=True)
            if t == "message_start" and os.environ.get("JETSON_DEBUG_USAGE"): print("USAGE", d.get("message", {}).get("usage"), flush=True)
            if t == "content_block_delta" and d.get("delta", {}).get("type") == "text_delta": yield d["delta"].get("text", "")
            elif t == "error": raise RuntimeError(d.get("error", {}).get("message", "erreur"))
            elif t == "message_stop": break

def _req_openai(messages, flux):
    messages = [dict(m, content=m["content"].replace(CACHE_FIN, "")) if isinstance(m.get("content"), str) else m for m in messages]
    corps = {"model": MODELE, "messages": messages, "temperature": 0.3}
    if flux: corps["stream"] = True
    return urllib.request.Request(os.environ.get("OPENAI_URL", "https://api.openai.com/v1/chat/completions"), data=json.dumps(corps).encode("utf8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + CLE})

def flux_openai(messages):
    with urllib.request.urlopen(_req_openai(messages, True), timeout=120) as r:
        for ligne in r:
            ligne = ligne.decode("utf8", "ignore").strip()
            if not ligne.startswith("data:") or "[DONE]" in ligne: continue
            try: delta = json.loads(ligne[5:].strip())["choices"][0]["delta"].get("content")
            except Exception: continue
            if delta: yield delta

def appeler_ia(messages, modele=None, effort="moyen", longue=False):
    if FOURNISSEUR == "Anthropic": return appeler_claude(messages, modele, effort, longue)
    with urllib.request.urlopen(_req_openai(messages, False), timeout=90) as r:
        return json.loads(r.read().decode("utf8"))["choices"][0]["message"]["content"]

def flux_ia(messages, modele=None, effort="moyen", longue=False):
    return flux_claude(messages, modele, effort, longue) if FOURNISSEUR == "Anthropic" else flux_openai(messages)

def zone_sure(t):
    """Jusqu'où on peut déjà afficher le texte : on retient les lignes système NOTION: et SOURCES:."""
    m = re.search(r"(?im)^[ \t]*(?:notion|sources)[ \t]*:", t)
    if m: return m.start()
    j = t.rfind("[[")
    if j >= 0 and "]]" not in t[j:]: return j
    i = t.rfind("\n") + 1
    bas = t[i:].lstrip().lower()
    if bas and ("notion:".startswith(bas) or "sources:".startswith(bas)): return i
    return len(t)


# ---------- Classes, bilan, avancement, rattrapage ----------
NIVEAUX = ["6e", "5e", "4e", "3e", "2nde", "1ère", "Terminale"]
ALPHA = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
MATIERES = ["Histoire-Géographie", "Français", "Mathématiques", "Philosophie", "Anglais", "SVT", "Physique-Chimie", "EDHC", "Arts plastiques", "Musique", "EPS", "Informatique-TIC"]

def annee_scolaire():
    t = time.localtime(); a = t.tm_year if t.tm_mon >= 8 else t.tm_year - 1
    return "%d-%d" % (a, a + 1), a

def ecole_de(u):
    try: return json.loads(u[7] or "{}").get("ecole", "")
    except Exception: return ""

def classe_de(u, cid):
    try: cid = int(cid)
    except Exception: return None
    if u[1] != "enseignant": return None
    return sql("select id,prof,nom,niveau,matiere,code from classes where id=? and prof=?", (cid, u[0])).fetchone()

def classe_json(r):
    n = sql("select count(*) from classe_eleves where cid=?", (r[0],)).fetchone()[0]
    return {"id": r[0], "nom": r[2], "niveau": r[3], "matiere": r[4], "code": r[5], "eleves": n}

def creer_classe(u, c):
    if u[1] != "enseignant": return 403, {"error": "Réservé aux enseignants."}
    nom = str(c.get("nom", "")).strip()[:40]; niv = c.get("niveau"); mat = c.get("matiere")
    if len(nom) < 2: return 400, {"error": "Donne un nom à la classe (par exemple 5e B)."}
    if niv not in NIVEAUX or mat not in MATIERES: return 400, {"error": "Choisis le niveau et la matière."}
    if sql("select count(*) from classes where prof=?", (u[0],)).fetchone()[0] >= 12: return 400, {"error": "Tu as déjà 12 classes."}
    for _ in range(20):
        code = "".join(secrets.choice(ALPHA) for _ in range(6))
        try:
            cur = sql("insert into classes(prof,nom,niveau,matiere,code) values(?,?,?,?,?)", (u[0], nom, niv, mat, code)); break
        except sqlite3.IntegrityError: continue
    else: return 500, {"error": "Réessaie."}
    return 200, {"classe": classe_json(sql("select id,prof,nom,niveau,matiere,code from classes where id=?", (cur.lastrowid,)).fetchone())}

RE_MEET = re.compile(r"^https://meet\.google\.com/(?:[a-z]{3}-[a-z]{4}-[a-z]{3}|lookup/[A-Za-z0-9_-]{6,40})(?:\?[A-Za-z0-9=&_%-]{0,80})?$")

def lancer_cours(u, c):
    if u[1] != "enseignant": return 403, {"error": "Réservé aux enseignants."}
    r = classe_de(u, c.get("cid"))
    if not r: return 404, {"error": "Classe introuvable."}
    lien = str(c.get("lien", "")).strip()
    if not RE_MEET.match(lien): return 400, {"error": "Ce lien n'est pas un lien Google Meet. Il doit ressembler à : https://meet.google.com/abc-defg-hij"}
    titre = str(c.get("titre", "")).strip()[:80]
    now = time.time()
    try: prevu = float(c.get("prevu") or 0)
    except Exception: prevu = 0
    if prevu and not (now - 3600 <= prevu <= now + 90 * 86400): return 400, {"error": "La date et l'heure du cours ne sont pas valides."}
    if prevu <= now + 600: prevu = 0
    if not prevu: sql("update cours_direct set fin=? where cid=? and fin=0 and (prevu=0 or prevu<=?)", (now, r[0], now + 900))
    sql("insert into cours_direct(cid,t,lien,titre,prevu) values(?,?,?,?,?)", (r[0], now, lien, titre, prevu))
    if prevu:
        d = datetime.datetime.utcfromtimestamp(prevu)  # l'heure de Côte d'Ivoire = heure UTC
        notifier(cibles_classe(r[0]), "Cours programmé : " + (r[2] or ""), (titre + " – " if titre else "") + "le %02d/%02d à %02dh%02d" % (d.day, d.month, d.hour, d.minute), genre="cours")
    else: notifier(cibles_classe(r[0]), "Cours en direct : " + (r[2] or ""), (titre + " – " if titre else "") + "Ouvre Jetson AI pour rejoindre le cours.", genre="cours")
    return 200, {"ok": True}

def terminer_cours(u, c):
    r = classe_de(u, c.get("cid"))
    if not r: return 404, {"error": "Classe introuvable."}
    if c.get("id"): sql("update cours_direct set fin=? where id=? and cid=? and fin=0", (time.time(), ent(c.get("id")), r[0]))
    else: sql("update cours_direct set fin=? where cid=? and fin=0", (time.time(), r[0]))
    return 200, {"ok": True}

def _noms_presents(did):
    return [(a[1] + " " + a[0]).strip() for a in sql("select u.nom,u.prenoms from presence_cours p join users u on u.id=p.uid where p.did=? order by p.t", (did,)).fetchall()]

def cours_en_cours(u):
    now = time.time(); mini = now - 6 * 3600
    base = "select d.id,d.cid,c.nom,d.titre,d.lien,d.t,d.prevu from cours_direct d join classes c on c.id=d.cid "
    cond = " and d.fin=0 and (case when d.prevu>0 then d.prevu else d.t end)>? order by (case when d.prevu>0 then d.prevu else d.t end)"
    if u[1] == "enseignant": L = sql(base + "where c.prof=?" + cond, (u[0], mini)).fetchall()
    elif u[1] == "eleve": L = sql(base + "join classe_eleves e on e.cid=c.id where e.uid=?" + cond, (u[0], mini)).fetchall()
    else: L = []
    out = []
    for r in L:
        p = sql("select nom,prenoms from users where id=(select prof from classes where id=?)", (r[1],)).fetchone()
        ouvert = (not r[6]) or now >= r[6] - 900
        d = {"id": r[0], "cid": r[1], "classe": r[2], "titre": r[3], "t": r[5], "prevu": r[6] or 0, "ouvert": ouvert, "prof": ((p[1] + " " + p[0]).strip() if p else ""),
             "lien": r[4] if (ouvert or u[1] == "enseignant") else ""}
        if u[1] == "enseignant": d["presents"] = _noms_presents(r[0])
        out.append(d)
    res = {"cours": out}
    if u[1] == "enseignant":
        passes = []
        for r in sql("select d.id,d.cid,c.nom,d.titre,d.t,d.prevu,(select count(*) from classe_eleves e where e.cid=c.id),(select count(*) from presence_cours p where p.did=d.id),d.prevu from cours_direct d join classes c on c.id=d.cid where c.prof=? and (d.fin>0 or (case when d.prevu>0 then d.prevu else d.t end)<=?) order by d.id desc limit 15", (u[0], mini)).fetchall():
            noms = _noms_presents(r[0])
            passes.append({"classe": r[2], "titre": r[3], "t": r[5] or r[4], "inscrits": r[6], "presents": noms})
        res["passes"] = passes
    return res

def rejoint_cours(u, c):
    if u[1] != "eleve": return 200, {"ok": True}
    r = sql("select d.id from cours_direct d join classe_eleves e on e.cid=d.cid where d.id=? and e.uid=? and d.fin=0", (ent(c.get("id")), u[0])).fetchone()
    if not r: return 404, {"error": "Cours introuvable."}
    sql("insert or ignore into presence_cours(did,uid,t) values(?,?,?)", (r[0], u[0], time.time()))
    return 200, {"ok": True}

def annonces_de(u):
    mini = time.time() - 60 * 86400
    if u[1] == "enseignant":
        L = sql("select a.id,a.cid,c.nom,a.t,a.texte,a.limite from annonces a join classes c on c.id=a.cid where c.prof=? and a.t>? order by a.id desc limit 40", (u[0], mini)).fetchall()
    elif u[1] == "eleve":
        L = sql("select a.id,a.cid,c.nom,a.t,a.texte,a.limite from annonces a join classes c on c.id=a.cid join classe_eleves e on e.cid=c.id where e.uid=? and a.t>? order by a.id desc limit 40", (u[0], mini)).fetchall()
    else: L = []
    return {"annonces": [{"id": r[0], "cid": r[1], "classe": r[2], "t": r[3], "texte": r[4], "limite": r[5]} for r in L]}

def creer_annonce(u, c):
    r = classe_de(u, c.get("cid"))
    if not r: return 404, {"error": "Classe introuvable."}
    texte = str(c.get("texte", "")).strip()[:600]
    if len(texte) < 3: return 400, {"error": "Écris ton message."}
    lim = str(c.get("limite", "")).strip()
    if lim and not re.fullmatch(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}", lim): lim = ""
    if sql("select count(*) from annonces where cid=? and t>?", (r[0], time.time() - 86400)).fetchone()[0] >= 10: return 429, {"error": "Déjà 10 annonces aujourd'hui pour cette classe."}
    sql("insert into annonces(cid,t,texte,limite) values(?,?,?,?)", (r[0], time.time(), texte, lim))
    notifier(cibles_classe(r[0]), "Annonce de la classe " + (r[2] or ""), texte, genre="annonce")
    return 200, {"ok": True}

# ---------- Devoirs en PDF : l'enseignant dépose un sujet, les élèves (et leurs parents) l'ouvrent ----------
def classes_devoirs(u):
    if u[1] == "enseignant": return [r[0] for r in sql("select id from classes where prof=?", (u[0],)).fetchall()]
    if u[1] == "eleve": return [r[0] for r in sql("select cid from classe_eleves where uid=?", (u[0],)).fetchall()]
    if u[1] == "parent":
        return [r[0] for r in sql("select distinct cid from classe_eleves where uid in (select enfant from liens where parent=? and statut='accepte')", (u[0],)).fetchall()]
    return []

def devoirs_de(u):
    cl = classes_devoirs(u)
    if not cl: return {"devoirs": []}
    L = sql("select d.id,d.cid,c.nom,d.t,d.titre,d.limite,d.taille from devoirs d join classes c on c.id=d.cid where d.cid in (%s) and d.t>? order by d.id desc limit 60" % ",".join("?" * len(cl)), cl + [time.time() - 120 * 86400]).fetchall()
    return {"devoirs": [{"id": r[0], "cid": r[1], "classe": r[2], "t": r[3], "titre": r[4], "limite": r[5], "taille": r[6]} for r in L]}

def creer_devoir(u, c):
    r = classe_de(u, c.get("cid"))
    if not r: return 404, {"error": "Classe introuvable."}
    titre = str(c.get("titre", "")).strip()[:120]
    if len(titre) < 3: return 400, {"error": "Donne un titre au devoir (par exemple : Devoir de maths n°2)."}
    lim = str(c.get("limite", "")).strip()
    if lim and not re.fullmatch(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}", lim): lim = ""
    try: b = base64.b64decode(str(c.get("pdf", "")).split(",")[-1], validate=False)
    except Exception: return 400, {"error": "Le fichier n'a pas pu être lu."}
    if not b.startswith(b"%PDF-"): return 400, {"error": "Choisis un fichier PDF."}
    if len(b) > 4200000: return 413, {"error": "Le PDF est trop lourd (4 Mo au maximum). Réduis-le puis réessaie."}
    if sql("select count(*) from devoirs where cid=? and t>?", (r[0], time.time() - 86400)).fetchone()[0] >= 10: return 429, {"error": "Déjà 10 devoirs aujourd'hui pour cette classe."}
    with VERROU:
        cur = DB.execute("insert into devoirs(cid,t,titre,limite,taille) values(?,?,?,?,?)", (r[0], time.time(), titre, lim, len(b))); DB.commit(); did = cur.lastrowid
    (DATA / "devoirs" / ("%d.pdf" % did)).write_bytes(b)
    quand = (" À rendre avant le %s." % "/".join(lim.split("-")[::-1])) if lim else ""
    notifier(cibles_classe(r[0]), "Nouveau devoir – " + (r[2] or ""), titre + "." + quand + " Ouvre « Devoirs » dans le menu.", genre="devoir")
    return 200, {"ok": True, "id": did}

def supprimer_devoir(u, did):
    r = sql("select d.id from devoirs d join classes c on c.id=d.cid where d.id=? and c.prof=?", (did, u[0])).fetchone()
    if not r: return 404, {"error": "Devoir introuvable."}
    sql("delete from devoirs where id=?", (did,))
    try: (DATA / "devoirs" / ("%d.pdf" % did)).unlink()
    except Exception: pass
    return 200, {"ok": True}

def pdf_devoir(u, did):
    r = sql("select cid,titre from devoirs where id=?", (did,)).fetchone()
    if not r or r[0] not in classes_devoirs(u): return None
    try: return r[1], (DATA / "devoirs" / ("%d.pdf" % did)).read_bytes()
    except Exception: return None

def mes_classes(u):
    if u[1] == "enseignant":
        return {"classes": [classe_json(r) for r in sql("select id,prof,nom,niveau,matiere,code from classes where prof=? order by id", (u[0],)).fetchall()]}
    L = sql("select c.id,c.nom,c.niveau,c.matiere,p.nom,p.prenoms from classe_eleves e join classes c on c.id=e.cid join users p on p.id=c.prof where e.uid=? order by c.id", (u[0],)).fetchall()
    return {"classes": [{"id": r[0], "nom": r[1], "niveau": r[2], "matiere": r[3], "prof": (r[5] + " " + r[4]).strip()} for r in L]}

def rejoindre(u, c, ip):
    if u[1] != "eleve": return 403, {"error": "Seuls les élèves peuvent rejoindre une classe."}
    if trop_de_tentatives(ip, "rejoindre", 15, 600): return 429, {"error": "Trop d'essais. Attends quelques minutes."}
    code = re.sub(r"[^A-Za-z0-9]", "", str(c.get("code", ""))).upper()[:10]
    r = sql("select id,nom from classes where code=?", (code,)).fetchone() if code else None
    if not r: return 404, {"error": "Code introuvable. Vérifie-le avec ton enseignant."}
    if sql("select count(*) from classe_eleves where uid=?", (u[0],)).fetchone()[0] >= 8: return 400, {"error": "Tu as déjà rejoint 8 classes."}
    sql("insert or ignore into classe_eleves(cid,uid) values(?,?)", (r[0], u[0]))
    return 200, {"ok": True, "classe": r[1]}

def lecons_programme(niveau, matiere):
    bons = lambda t: 8 <= len(t) <= 90 and not re.search(r"discipline|niveau|presentation|pe et ge", fold(t))
    deja, out = set(), []
    for d in DOCS:
        if d["type"] != "cours" or d["niveau"] != niveau or fold(matiere).split("-")[0][:4] not in fold(d["matiere"]): continue
        l = d["lecon"].strip()
        if l and l not in deja and bons(l): deja.add(l); out.append(l)
    cle = lambda l: (int(m.group(1)) if (m := re.search(r"Le[cç]on\s*(\d+)", l)) else 999, l)
    return sorted(out, key=cle)

def bilan_classe(cid):
    import datetime
    r = sql("select nom,niveau,matiere from classes where id=?", (cid,)).fetchone()
    el = sql("select u.id,u.nom,u.prenoms from classe_eleves e join users u on u.id=e.uid where e.cid=? order by u.nom,u.prenoms", (cid,)).fetchall()
    ids = [e[0] for e in el]; nb = len(ids)
    if not nb: return {"classe": r[0], "niveau": r[1], "matiere": r[2], "nb": 0, "actifs": 0, "top": [], "eleves": []}
    q = ",".join("?" * nb)
    depuis = (datetime.date.today() - datetime.timedelta(days=6)).isoformat()
    tot = dict(sql("select uid,sum(n) from usage where uid in (%s) group by uid" % q, ids).fetchall())
    rec = {u for (u,) in sql("select distinct uid from usage where uid in (%s) and jour>=?" % q, ids + [depuis]).fetchall()}
    der = dict(sql("select uid,max(jour) from usage where uid in (%s) group by uid" % q, ids).fetchall())
    faibles = {}
    for uid, t in sql("select uid,titre from notions where uid in (%s) and boite<=1 order by due" % q, ids).fetchall(): faibles.setdefault(uid, []).append(t)
    cnt = {}
    for L in faibles.values():
        for t in L: cnt[t] = cnt.get(t, 0) + 1
    top = [{"notion": t, "n": n, "pct": round(100 * n / nb)} for t, n in sorted(cnt.items(), key=lambda x: (-x[1], x[0]))[:6]]
    eleves = [{"id": uid, "nom": (pre + " " + nom).strip(), "questions": tot.get(uid, 0), "derniere": der.get(uid, ""), "faibles": faibles.get(uid, [])[:5],
               "suivre": len(faibles.get(uid, [])) >= 2, "inactif": uid not in rec} for uid, nom, pre in el]
    return {"classe": r[0], "niveau": r[1], "matiere": r[2], "nb": nb, "actifs": len(rec), "top": top, "eleves": eleves}

def avancement_classe(cid):
    r = sql("select niveau,matiere from classes where id=?", (cid,)).fetchone()
    lecons = lecons_programme(r[0], r[1])
    faits = {l: (j, n) for l, j, n in sql("select lecon,jour,note from avancement where cid=?", (cid,)).fetchall()}
    for l in faits:
        if l not in lecons: lecons.append(l)
    import datetime
    an = annee_scolaire()[1]; deb = datetime.date(an, 9, 14); fin = datetime.date(an + 1, 6, 10); auj = datetime.date.today()
    attendu = max(0.0, min(1.0, (auj - deb).days / max(1, (fin - deb).days)))
    total = len(lecons); fait = sum(1 for l in lecons if l in faits)
    retard = ""
    if total and attendu > 0.05 and fait < round(total * attendu) - max(1, round(total * 0.08)):
        retard = "Tu es en retard sur le programme : %d leçon%s faite%s sur %d, alors qu'il en faudrait environ %d à cette date de l'année." % (fait, "s" if fait > 1 else "", "s" if fait > 1 else "", total, round(total * attendu))
    return {"total": total, "fait": fait, "attendu": round(total * attendu), "retard": retard,
            "lecons": [{"lecon": l, "fait": l in faits, "jour": faits.get(l, ("", ""))[0], "note": faits.get(l, ("", ""))[1]} for l in lecons]}

def maj_avancement(u, c):
    r = classe_de(u, c.get("cid"))
    if not r: return 404, {"error": "Classe introuvable."}
    lecon = str(c.get("lecon", "")).strip()[:120]
    if not lecon: return 400, {"error": "Leçon manquante."}
    if c.get("fait"): sql("insert into avancement values(?,?,?,?) on conflict(cid,lecon) do update set note=?, jour=coalesce(nullif(jour,''),?)", (r[0], lecon, time.strftime("%d/%m/%Y"), str(c.get("note", ""))[:300], str(c.get("note", ""))[:300], time.strftime("%d/%m/%Y")))
    else: sql("delete from avancement where cid=? and lecon=?", (r[0], lecon))
    return 200, {"ok": True}

def contexte_classe(cid):
    r = sql("select nom,niveau,matiere from classes where id=?", (cid,)).fetchone()
    b = bilan_classe(cid); a = avancement_classe(cid)
    t = "CLASSE DE L'ENSEIGNANT : %s (%s, %s), %d élève(s) inscrits sur Jetson AI dont %d actifs cette semaine." % (r[0], r[1], r[2], b["nb"], b["actifs"])
    if b["top"]: t += " Notions les moins maîtrisées (élèves ayant échoué récemment) : " + " ; ".join("%s (%d élèves, %d %%)" % (x["notion"], x["n"], x["pct"]) for x in b["top"]) + "."
    elif b["nb"]: t += " Aucune notion en difficulté repérée pour le moment."
    sv = [e["nom"] for e in b["eleves"] if e["suivre"]][:8]
    if sv: t += " Élèves à suivre de près : " + ", ".join(sv) + "."
    if a["total"]: t += " Avancement du programme : %d leçon(s) faite(s) sur %d." % (a["fait"], a["total"]) + (" " + a["retard"] if a["retard"] else "")
    return t + " Utilise ces données réelles quand c'est utile à la demande, sans les inventer ni les exagérer."

def fiche_rattrapage(notion, niveau, matiere):
    ex = chercher(notion, niveau, matiere, 6) or chercher(notion, niveau, "", 6)
    ctx = "\n\n".join("[Extrait %d – %s – leçon : %s]\n%s" % (n + 1, d["niveau"], d["lecon"], d["texte"]) for n, d in enumerate(ex)) or "(aucun extrait trouvé)"
    msgs = [{"role": "system", "content": "Tu es Jetson AI et tu prépares pour des élèves ivoiriens de %s une fiche de rattrapage sur UNE notion qu'ils n'ont pas comprise, à partir des extraits du programme. Structure en Markdown : un titre ; « Je me rappelle » (le cours en 5 lignes très simples) ; « Deux exemples résolus » ; « Je m'entraîne » avec 5 exercices numérotés, de plus en plus difficiles ; puis, sous « ## Corrigé », la correction détaillée de chaque exercice. Mots simples, encourageant, sans jamais humilier. Pour les formules, utilise le LaTeX entre $...$. N'invente aucun fait. N'écris ni noms de fichiers ni lignes SOURCES.\n\nEXTRAITS DE COURS :\n%s" % (niveau, ctx)},
            {"role": "user", "content": "Notion à rattraper : %s (matière : %s)." % (notion[:120], matiere)}]
    rep = appeler_ia(msgs, modele_pour("quiz"), "moyen", True)
    return re.sub(r"(?im)^\s*(?:SOURCES|NOTION)\s*:.*$\n?", "", rep).strip()

def preparer_rattrapage(u, c, ip):
    r = classe_de(u, c.get("cid"))
    if not r: return 404, {"error": "Classe introuvable."}
    if not CLE: return 503, {"error": "La clé API n'est pas configurée."}
    if trop_de_tentatives(ip, "rattrapage", 12, 3600): return 429, {"error": "Trop de demandes de rattrapage. Réessaie plus tard."}
    b = bilan_classe(r[0])
    if not b["nb"]: return 400, {"error": "Aucun élève n'a encore rejoint cette classe."}
    notion = str(c.get("notion", "")).strip()[:100]
    faibles = {e["id"]: e["faibles"] for e in b["eleves"]}
    if notion: notions = [notion]
    else: notions = [x["notion"] for x in b["top"][:3]]
    if not notions: return 400, {"error": "Aucune notion en difficulté repérée pour le moment. Tu peux écrire toi-même la notion à rattraper."}
    cibles = {}
    for n in notions:
        ids = [uid for uid, L in faibles.items() if n in L] or ([e["id"] for e in b["eleves"]] if notion else [])
        cibles[n] = ids
    from concurrent.futures import ThreadPoolExecutor
    def une(n):
        try: return n, fiche_rattrapage(n, r[3], r[4])
        except Exception: return n, None
    with ThreadPoolExecutor(max_workers=3) as ex: res = list(ex.map(une, notions))
    fiches = []
    for n, txt in res:
        if not txt: continue
        for uid in cibles[n]:
            sql("delete from rattrapages where uid=? and cid=? and notion=? and vu=0", (uid, r[0], n))
            sql("insert into rattrapages(cid,uid,notion,contenu) values(?,?,?,?)", (r[0], uid, n, txt))
        fiches.append({"notion": n, "eleves": len(cibles[n]), "contenu": txt})
    if not fiches: return 502, {"error": "Je n'ai pas réussi à préparer les fiches. Réessaie."}
    _el = sorted({uid for n, txt in res if txt for uid in cibles[n]})
    if _el:
        notifier(_el, "Exercices de rattrapage", "Ton enseignant t'a envoyé des exercices pour revoir tes notions.", genre="exercices")
        _ps = [x[0] for x in sql("select parent from liens where statut='accepte' and enfant in (%s)" % ",".join("?" * len(_el)), _el).fetchall()]
        notifier(_ps, "Exercices de rattrapage", "L'enseignant a envoyé des exercices de rattrapage à votre enfant.", genre="exercices")
    return 200, {"fiches": fiches}

def profil_prof(u, c):
    """Pour un enseignant : niveau et contexte de la classe choisie (uniquement si c'est bien sa classe)."""
    niveau = c.get("niveau") if c.get("niveau") in NIVEAUX else ""
    prof = {"role": "enseignant", "ecole": ecole_de(u), "classe": ""}
    r = classe_de(u, c.get("classe_id")) if c.get("classe_id") else None
    if r: niveau = r[3]; prof["classe"] = contexte_classe(r[0])
    return niveau, prof

def preparer(corps, uid=None, etudes="", profil=None):
    mode = corps.get("mode") if corps.get("mode") in MODES else "comprendre"
    prof = bool(profil and profil.get("role") == "enseignant")
    if mode in PROF_MODES + ("prof",) and not prof: mode = "comprendre"
    if mode == "parent" and not corps.get("_p"): mode = "comprendre"
    lim = 6000 if mode in ("corriger", "bulletin", "copies") else 2500
    hist = [{"role": m["role"], "content": str(m["content"])[:lim]} for m in (corps.get("messages") if isinstance(corps.get("messages"), list) else []) if isinstance(m, dict) and m.get("role") in ("user", "assistant") and m.get("content")][-10:]
    if not hist or hist[-1]["role"] != "user":
        return 400, {"error": "Message vide."}
    if not CLE:
        return 503, {"error": "La clé API n'est pas configurée. Ouvre le fichier cle-anthropic.txt, colle ta clé Anthropic à la place du texte, enregistre, puis relance Jetson AI."}
    images = [x for x in ([corps.get("image")] if corps.get("image") else []) + (corps.get("images") if isinstance(corps.get("images"), list) else []) if x][:4]
    if any(not str(x).startswith("data:image/") or len(str(x)) > 4500000 for x in images) or sum(len(str(x)) for x in images) > 5500000:
        return 413, {"error": "Photo trop lourde ou invalide. Reprends-la en plus petit."}
    niveau, matiere = etudes, str(corps.get("matiere", ""))[:40]
    jour = time.strftime("%Y-%m-%d")
    if uid is not None:
        r = sql("select n from usage where uid=? and jour=?", (uid, jour)).fetchone()
        if LIMITE > 0 and r and r[0] >= LIMITE: return 429, {"error": "Tu as atteint ta limite de %d questions pour aujourd'hui. Reviens demain !" % LIMITE}
    effort = effort_de(corps) if corps.get("canal") != "whatsapp" else "moyen"
    recherche = " ".join(m["content"] for m in hist if m["role"] == "user")[-600:]
    if mode == "corriger":
        extraits = chercher(METH + " " + recherche[:200], niveau, matiere, 3)
        extraits += [d for d in chercher(recherche, niveau, matiere, 3) if d not in extraits]
    else:
        nb = 7 if mode in ("comprendre", "entrainer", "parent") else 9  # moins d'extraits = réponse plus rapide et moins chère
        extraits = chercher(recherche, niveau, matiere, nb, "sujet_corrige" if mode == "examen" else None)
        if mode == "cours":
            veut_td = "dirig" in fold(recherche) or re.search(r"\bTD\b", recherche)
            fiches = [d for d in chercher(recherche, niveau, matiere, 60, "fiche_lecon") if d["type"] == "fiche_lecon" and d["niveau"] == niveau and (veut_td or "FICHE DE TRAVAUX" not in d["lecon"])][:2]
            corps["_modele_autre"] = False
            if not fiches:  # autre classe ou discipline : un modèle de structure (maths) seulement
                fiches = [d for d in DOCS if d["type"] == "fiche_lecon" and d["niveau"] == "6e" and d["lecon"].startswith("Leçon 1 :") and "Séance 3/" in d["lecon"]][:1]
                corps["_modele_autre"] = bool(fiches)
            extraits = extraits[:8] + fiches
    cat = catalogue_sujets(hist[-1]["content"] if isinstance(hist[-1].get("content"), str) else "", niveau, matiere) if mode != "corriger" else None
    if cat: extraits = cat["extraits"]
    ctx = "\n\n".join("[Extrait %d – %s – %s – leçon : %s]\n%s" % (n + 1, d["niveau"], d["discipline"], d["lecon"], d["texte"][:3500]) for n, d in enumerate(extraits)) or "(aucun extrait trouvé)"
    sys_msg = (CONSIGNES_PROF if prof else CONSIGNES) + (FIGURES if corps.get("canal") != "whatsapp" and mode not in ("quiz", "expose", "parent") else "") + "\n" + MODES[mode] + CACHE_FIN + (SIMPLE if corps.get("simple") else "") + CONSIGNE_EFFORT[effort] + (("\nNiveau de la classe : " if prof else "\nNiveau de l'élève : ") + niveau + "." if niveau else "") + "\n\nEXTRAITS DE COURS :\n" + ctx
    if fold(matiere).startswith("math") or (not matiere and any(d.get("matiere") == "Mathématiques" for d in extraits[:3])): sys_msg += REGLE_MATHS
    if matiere_imposee(matiere) and not prof and mode != "parent": sys_msg += ((REGLE_MATIERE_SOUPLE % (matiere, ", ".join(MATIERES), matiere)) if (mode in ("comprendre", "entrainer", "quiz", "examen") and corps.get("canal") != "whatsapp") else (REGLE_MATIERE % (matiere, matiere)))
    if mode == "examen" or any(d.get("type") == "sujet_corrige" for d in extraits): sys_msg += REGLE_CORRIGES
    if any(d.get("type") == "sujet" for d in extraits): sys_msg += REGLE_SUJETS
    if cat: sys_msg += cat["regle"]
    dernier = hist[-1]["content"] if hist and isinstance(hist[-1].get("content"), str) else ""
    if not cat and (mode in ("examen", "sujet") or (mode in ("comprendre", "entrainer", "quiz") and re.search(r"sujet|examen blanc|composition|devoir", dernier, re.I))): sys_msg += REGLE_SUJET_OFFICIEL
    if mode == "cours": sys_msg += REGLE_FICHE + (REGLE_FICHE_MODELE if (not corps.get("_modele_autre") and any(d.get("type") == "fiche_lecon" for d in extraits)) else "") + (REGLE_FICHE_AUTRE if corps.get("_modele_autre") else "")
    if prof:
        sys_msg += "\n\nDate du jour : " + time.strftime("%d/%m/%Y") + ". Année scolaire : " + annee_scolaire()[0] + ". Établissement de l'enseignant : " + (profil.get("ecole") or "non renseigné (laisse une ligne « Établissement : ………… » dans l'en-tête)") + "."
        if profil.get("classe"): sys_msg += "\n" + profil["classe"]
    if mode in ("plan", "cours", "sujet", "progression", "examen"):
        deja, lecons = set(), []
        for d in DOCS:
            if d["type"] in ("sujet", "fiche_lecon", "complement"): continue
            if niveau and d["niveau"] != niveau: continue
            if matiere and "toutes" not in fold(matiere) and fold(matiere).split("-")[0][:4] not in fold(d["matiere"]): continue
            k = (d["matiere"], d["lecon"])
            if k not in deja and d["lecon"]: deja.add(k); lecons.append("- %s : %s" % (d["matiere"], d["lecon"][:90]))
        sys_msg += "\n\nDate du jour : " + time.strftime("%d/%m/%Y") + ".\n\nLEÇONS DU PROGRAMME (%s) :\n" % (niveau or "tous niveaux") + "\n".join(sorted(lecons, key=lambda l: (l.split(" : ")[0], int((re.search(r"Le[cç]on\s*(\d+)", l) or [0, 999])[1]) if re.search(r"Le[cç]on\s*(\d+)", l) else 999, l))[:150])
    figures = []
    fiche_cours = mode == "cours"
    sujet_fig = bool(IMGS) and corps.get("canal") != "whatsapp" and (mode in ("sujet", "examen") or (mode in ("comprendre", "entrainer", "quiz") and re.search(r"sujet|examen blanc|composition|devoir|évaluation|evaluation", dernier, re.I)))
    if IMGS and corps.get("canal") != "whatsapp" and (fiche_cours or (mode not in ("plan", "quiz", "fiche", "expose") + PROF_MODES and veut_images(hist))):
        figures = chercher_images(recherche, extraits, niveau, matiere, 6 if fiche_cours else 4)
        if figures and fiche_cours:
            sys_msg += "\n\nFIGURES DU COURS DISPONIBLES POUR LA FICHE (schémas, figures géométriques, cartes, tableaux tirés des vrais cours) :\n" + "\n".join(
                "F%d – %s – %s (%s) : %s" % (k + 1, f["legende"] or f["lecon"] or f["matiere"], f["matiere"], f["niveau"], f["contexte"][:160]) for k, f in enumerate(figures)) + "\nLes figures sont jointes en images à la demande : regarde-les. Dans la fiche, place jusqu'à 4 figures qui correspondent VRAIMENT à la leçon demandée (même notion, même niveau), chacune avec [[IMG:F1]] (avec le bon numéro) seul sur sa ligne, à l'endroit exact où elle sert (par exemple sous la définition d'un angle, dans la trace écrite ou dans l'activité), suivie d'une légende d'une ligne. Ne place pas une figure qui ne correspond pas : mieux vaut aucune figure qu'une figure hors sujet. N'écris jamais F1, F2 dans le texte lui-même."
        elif figures:
            sys_msg += "\n\nFIGURES DES COURS DISPONIBLES (l'élève semble demander une image, un schéma, une carte ou une courbe) :\n" + "\n".join(
                "F%d – %s – %s (%s)%s" % (n + 1, f["legende"] or f["lecon"] or f["matiere"], f["matiere"], f["niveau"], (" : " + f["contexte"][:140]) if not f["legende"] else "") for n, f in enumerate(figures)) + "\nLes figures sont jointes en images au dernier message de l'élève : regarde-les. Ne mentionne JAMAIS à l'élève ces références (F1, F2…) ni le fait que tu as reçu une liste de figures : si aucune ne convient, n'en parle pas. Si une de ces figures correspond vraiment à ce que l'élève demande, écris [[IMG:F1]] (avec le bon numéro) seul sur une ligne à l'endroit où l'image doit apparaître, 3 figures au maximum, et commente-la brièvement. N'utilise que ces numéros. Si aucune ne convient, n'écris aucun marqueur et dis simplement que tu n'as pas d'image du cours pour cela. Ne parle jamais de ces numéros F1, F2… à l'élève."
    cls_res = None
    if matiere_imposee(matiere) and not prof and mode in ("comprendre", "entrainer", "quiz", "examen") and corps.get("canal") != "whatsapp" and len(dernier) > 12:
        cls_res = {}
        def _cl(q=dernier, m=matiere, r=cls_res): r["m"] = classer_matiere(q, m)
        cls_t = threading.Thread(target=_cl, daemon=True); cls_t.start(); cls_res["t"] = cls_t
    if sujet_fig and not figures:
        figures = chercher_images(recherche, extraits, niveau, matiere, 4, "figure_sujet")
        if figures:
            sys_msg += "\n\nSCHÉMAS OFFICIELS DE SUJETS DU BEPC (SVT) À RÉUTILISER DANS LE SUJET :\n" + "\n".join("F%d – %s : %s" % (k + 1, f["legende"], f["contexte"][:150]) for k, f in enumerate(figures)) + "\nCes figures sont de vrais schémas de sujets officiels, jointes en images à la demande : regarde-les. Si le sujet que tu composes porte sur une notion qui correspond VRAIMENT à l'une d'elles (même organe, même notion), utilise-la au lieu d'en dessiner une : écris [[IMG:F1]] (avec le bon numéro) seul sur sa ligne dans l'énoncé, juste avant les questions qui s'y rapportent, suivi d'une légende neutre d'une ligne (par exemple « Document 1 » : ne donne pas dans la légende le nom de l'organe si l'élève doit le trouver). Appuie les questions sur les chiffres ou les lettres réellement visibles sur la figure (annoter, identifier le 3, le 5…) et n'invente jamais un numéro qui n'est pas sur la figure. Ne pose une question d'annotation que sur les numéros dont tu es SÛR de ce qu'ils désignent ; pour les parties ambiguës, ne demande rien. Le corrigé doit rester propre et net : pas de note, pas d'hésitation écrite dans le texte du corrigé. Dans le CORRIGÉ, ne nomme que ce que tu identifies avec certitude sur la figure ; sinon écris « à vérifier par le professeur ». 3 figures au maximum, une même figure peut servir dans plusieurs versions A/B/C. Si aucune ne correspond, n'en mets pas ; ne parle jamais de ces numéros F1, F2… ni de cette liste à l'utilisateur."
    if corps.get("canal") == "whatsapp": sys_msg += WA_FORMAT
    if images:
        hist[-1] = {"role": "user", "content": [{"type": "text", "text": hist[-1]["content"]}] + [{"type": "image_url", "image_url": {"url": x}} for x in images]}
    if figures:
        d = hist[-1]["content"]
        blocs = list(d) if isinstance(d, list) else [{"type": "text", "text": d}]
        for n, f in enumerate(figures):
            blocs.append({"type": "text", "text": "Figure F%d du cours :" % (n + 1)}); blocs.append({"type": "image_url", "image_url": {"url": vignette(f)}})
        hist[-1] = {"role": "user", "content": blocs}
    return None, {"messages": [{"role": "system", "content": sys_msg}] + hist, "extraits": extraits, "figures": figures, "uid": uid, "jour": jour, "niveau": niveau, "matiere": matiere, "videos": (videos_pour(recherche, niveau, matiere) if mode in ("comprendre", "entrainer", "fiche", "examen") else []), "mode": mode, "effort": effort, "wa": corps.get("canal") == "whatsapp", "fig_inline": bool(sujet_fig and figures), "cls": cls_res}

def terminer(rep, ctx):
    texte, sources = _terminer(rep, ctx)
    if not (texte or "").strip(): texte = "Je ne peux pas t'aider sur ce sujet. Pose-moi une question sur tes cours."
    return texte, sources

def _terminer(rep, ctx):
    uid, extraits = ctx["uid"], ctx["extraits"]
    ids = []
    for x in re.findall(r"\[\[\s*IMG\s*:\s*F?(\d+)\s*\]\]", rep, re.I):
        if 1 <= int(x) <= len(ctx.get("figures", [])) and int(x) not in ids: ids.append(int(x))
    if (ctx.get("mode") == "cours" or ctx.get("fig_inline")) and ids:
        def _ph(m):
            k = int(m.group(1))
            if k in ids[:4] and 1 <= k <= len(ctx["figures"]):
                f = ctx["figures"][k - 1]
                leg = re.sub(r"[|\[\]\n]", " ", (f["legende"] or f["lecon"] or "Figure du cours"))[:100].strip()
                if leg.startswith("Page du manuel"): leg = "Page du manuel (%s)" % f["niveau"]
                if f.get("type") == "figure_sujet": leg = ""
                return "[[PHOTO %d|%s]]" % (f["id"], leg)
            return ""
        rep = re.sub(r"\[\[\s*IMG\s*:\s*F?(\d+)\s*\]\]", _ph, rep)
        ids = []
    rep = re.sub(r"\[\[\s*IMG\s*:[^\]]*\]\][ \t]*", "", rep)
    _mm = re.findall(r"\[\[\s*MAT\s*:\s*([^\]\n]+?)\s*\]\]", rep)
    rep = re.sub(r"[ \t]*\[\[\s*MAT\s*:[^\]\n]*(\]\]|$)", "", rep).rstrip()
    ctx["mat_sug"] = ""
    _c = ctx.get("cls")
    if _c:
        try: _c["t"].join(4)
        except Exception: pass
        if _c.get("m"): _mm = [_c["m"]]
        else: _mm = []
    for _x in _mm[:1]:
        _ok = next((m for m in MATIERES if fold(m) == fold(_x)), "")
        if _ok and fold(_ok) != fold(ctx.get("matiere") or "") and not ctx.get("wa") and ctx.get("mode") in ("comprendre", "entrainer", "quiz", "examen"):
            ctx["mat_sug"] = _ok
    
    if ctx.get("wa"): rep = re.sub(r"\[\[\s*SCHEMA[\s\S]*?\]\]", "", rep).strip()
    ctx["images"] = [{"url": "/api/img/%d" % ctx["figures"][i - 1]["id"], "legende": (ctx["figures"][i - 1]["legende"] or ctx["figures"][i - 1]["lecon"] or "Image du cours")[:120]} for i in ids[:3]]
    if uid is not None:
        sql("insert into usage values(?,?,1) on conflict(uid,jour) do update set n=n+1", (uid, ctx["jour"]))
        mat = (ctx.get("matiere") or "").strip()
        if not mat and extraits: mat = str(extraits[0].get("discipline") or "")
        if mat: sql("insert into activite values(?,?,?,1) on conflict(uid,jour,matiere) do update set n=n+1", (uid, ctx["jour"], mat[:40]))
    m = re.search(r"\n*\s*SOURCES\s*:\s*([^\n]*)\s*$", rep, re.I)
    used = []
    if m:
        rep = rep[:m.start()].rstrip()
        used = [extraits[i - 1] for i in sorted({int(x) for x in re.findall(r"\d+", m.group(1))}) if 1 <= i <= len(extraits)]
    notions = re.findall(r"NOTION\s*:\s*(.+?)\s*\|\s*RESULTAT\s*:\s*(juste|faux)", rep, re.I)
    rep = re.sub(r"(?im)^\s*NOTION\s*:.*$\n?", "", rep).strip()
    if uid is not None:
        for t, r in notions[:3]: maj_notion(uid, t.strip()[:80], r.lower() == "juste", ctx["niveau"])
    vus, sources = set(), []
    for d in used:
        lec = d["lecon"]
        if d.get("matiere") == "Mathématiques":  # les numéros de leçon diffèrent selon la source (cours, fiches, manuel) : on affiche le titre seul
            lec = re.sub(r"(?i)^le[cç]on\s*\d+\s*(bis)?\s*:\s*", "", lec).replace(" (1)", "").replace("Nombre entiers", "Nombres entiers")
            lec = lec.split(" – ")[0].strip(" —").capitalize() if lec.isupper() or lec.split(" – ")[0].isupper() else lec.split(" – ")[0].strip(" —")
            lec = lec[:1].upper() + lec[1:]
        k = (d["niveau"], fold(lec))
        if k not in vus: vus.add(k); sources.append({"niveau": d["niveau"], "lecon": lec[:90]})
    if ctx.get("mat_sug"): rep += "\n\n*💡 Cette question relève plutôt de la matière « %s ». Choisis « %s » en haut pour une réponse appuyée sur ton cours.*" % (ctx["mat_sug"], ctx["mat_sug"])
    return rep, sources[:4]

def erreur_http(e):
    det = ""
    try: det = json.loads(e.read().decode("utf8"))["error"]["message"]
    except Exception: pass
    txt = {401: "La clé API est refusée par %s. Vérifie que c'est bien une clé API créée dans la console développeur. Lance Tester-la-cle.bat pour voir le détail." % FOURNISSEUR, 429: "Limite ou crédit atteint sur ton compte %s." % FOURNISSEUR,
           404: "Le modèle « %s » n'existe pas pour ton compte. Change-le dans le fichier modele.txt." % MODELE}.get(e.code, "Erreur %s (%s)." % (FOURNISSEUR, e.code))
    if e.code in (400, 402) and re.search(r"credit|balance|billing", det, re.I): txt = "Le crédit de ton compte %s est épuisé. Recharge-le dans la facturation." % FOURNISSEUR
    return 502, {"error": txt + (" Détail : " + det[:160] if det else "")}

def repondre(corps, uid=None, etudes="", profil=None):
    code, ctx = preparer(corps, uid, etudes, profil)
    if code: return code, ctx
    try:
        rep = appeler_ia(ctx["messages"], modele_pour(ctx["mode"], ctx["effort"]), ctx["effort"], ctx["mode"] in LONGS)
        texte, sources = terminer(rep, ctx)
        return 200, {"reply": texte, "sources": sources, "images": ctx.get("images", []), "videos": ctx.get("videos", []), "matiere_suggeree": ctx.get("mat_sug", "")}
    except urllib.error.HTTPError as e:
        return erreur_http(e)
    except Exception:
        return 502, {"error": "Tu n'as pas de connexion. Vérifie ta connexion internet, puis réessaie."}

# ---------- Atelier d'exposé (espace visiteur) ----------
def _txt(v, n): return str(v or "")[:n]
def nettoyer_expose(d):
    d = d if isinstance(d, dict) else {}
    out = {k: _txt(d.get(k), 160) for k in ("ecole", "classe", "matiere", "prof", "annee", "niveau", "theme", "groupe", "modele")}
    if out["modele"] not in ("classique", "svt", "texte", "anglais"): out["modele"] = "classique"
    out["couv"] = d.get("couv") if d.get("couv") in ("classique", "orange", "noir", "bleu") else "classique"
    out["contour"] = d.get("contour") if d.get("contour") in ("fin", "double", "aucun") else "fin"
    out["membres"] = [_txt(x, 80) for x in (d.get("membres") if isinstance(d.get("membres"), list) else [])[:30]]
    def img_ok(u): return bool(re.fullmatch(r"/api/img/\d{1,6}", u) or re.fullmatch(r"data:image/jpeg;base64,[A-Za-z0-9+/=]+", u))
    for k in ("logo", "illustration"):
        u = _txt(d.get(k), 700000)
        out[k] = u if img_ok(u) else ""
    sec = []
    for s in (d.get("sections") if isinstance(d.get("sections"), list) else [])[:40]:
        if not isinstance(s, dict): continue
        ims = []
        for im in (s.get("images") if isinstance(s.get("images"), list) else [])[:8]:
            if not isinstance(im, dict): continue
            u = _txt(im.get("url"), 400000)
            if not img_ok(u): continue
            ims.append({"url": u, "legende": _txt(im.get("legende"), 200), "source": _txt(im.get("source"), 200)})
        sec.append({"titre": _txt(s.get("titre"), 150), "n": 2 if s.get("n") == 2 else 1, "texte": _txt(s.get("texte"), 6000), "images": ims, "mise": s.get("mise") if s.get("mise") in ("haut", "bas", "gauche", "droite", "galerie") else "haut"})
    out["sections"] = sec
    return out

def chercher_images_libre(q, niveau="", matiere="", k=36):
    if not q.strip(): return []
    return [{"id": i["id"], "legende": i["legende"] or i["lecon"] or i["matiere"], "matiere": i["matiere"], "niveau": i["niveau"], "lecon": i["lecon"]} for i in chercher_images(q, [], niveau, matiere, k)]

# modèles d'exposés réussis (fournis par l'équipe pédagogique) : servent d'exemples de structure et de style
MODELES = json.load(open(ICI / "modeles_expose.json", encoding="utf8")) if (ICI / "modeles_expose.json").exists() else []
_TM = [set(jetons(m["theme"] + " " + " ".join(p["t"] for p in m["plan"]))) for m in MODELES]
def modeles_proches(theme, matiere, k=2):
    q = set(jetons(theme)); sc = []
    for i, m in enumerate(MODELES):
        s = len(q & _TM[i]) + (1.5 if matiere and fold(matiere)[:5] == fold(m["matiere"])[:5] else 0)
        if s > 0: sc.append((s, i))
    sc.sort(reverse=True)
    return [MODELES[i] for s, i in sc[:k]]

TYPES_PLAN = {
    "classique": "Plan classique : « Introduction », puis 3 à 5 parties numérotées en chiffres romains (I., II., III., …), chacune avec 2 à 4 sous-parties numérotées (1., 2., 3.), puis « Conclusion ». ",
    "svt": "Plan de SVT selon la démarche scientifique : « Introduction » (situation-problème et hypothèses), puis pour chaque hypothèse une partie (I., II., …) dont les sous-parties sont exactement « 1. Observation », « 2. Résultats », « 3. Analyse », « 4. Interprétation » et « 5. Conclusion partielle », puis « Conclusion générale ». ",
    "texte": "Plan d'étude de texte (français) : exactement « I. Présentation du texte », « II. Lecture », « III. Hypothèse générale », « IV. Vérification de l'hypothèse générale » (avec une sous-partie par axe de lecture : 1., 2., 3.) et « V. Bilan ». ",
    "anglais": "Plan en ANGLAIS (tous les titres en anglais) : « Introduction », 3 à 5 parties numérotées en chiffres romains (I., II., III., …) avec éventuellement des sous-parties (1., 2.), puis « Conclusion ». ",
}
def exemples_modeles(theme, matiere):
    ex = modeles_proches(theme, matiere, 2)
    if not ex: return ""
    t = "\nExemples d'exposés réussis dans le même esprit (inspire-toi de la structure et du niveau de détail, JAMAIS du contenu à recopier) :\n"
    for m in ex: t += "- %s (%s) : %s\n" % (m["theme"], m["matiere"], " / ".join(p["t"] for p in m["plan"][:14]))
    return t


def _heuristiques_expose(t):
    """Lecture simple des informations écrites par l'élève (sert de secours et complète l'IA)."""
    r = {"theme": "", "matiere": "", "niveau": "", "ecole": "", "classe": "", "prof": "", "annee": "", "groupe": "", "membres": [], "modele": ""}
    m = re.search(r"(?:th[èe]me|sujet)\s*[:\-]\s*([^\n.;]{3,140})", t, re.I) or re.search(r"\bsur\s+((?:la |le |les |l'|l’|les |un |une )?[^\n.;]{3,140})", t, re.I) or re.search(r"expos[ée]\s+(?:de|d')\s*([^\n.;]{3,140})", t, re.I)
    if m: r["theme"] = re.split(r",\s*(?:classe|mati[èe]re|professeur|prof\b|groupe|[ée]cole|coll[èe]ge|lyc[ée]e|en \d|de \d)", m.group(1), flags=re.I)[0].strip(" :-")[:140]
    n = re.search(r"\b(6|5|4|3)\s*(?:e|[èe]me|eme)\b|\b(2)\s*(?:nde|nd)\b|\b(1)\s*(?:[èe]re|ere|re)\b|\bterminale\b|\btle\b", t, re.I)
    if n: r["niveau"] = (n.group(1) + "e") if n.group(1) else "2nde" if n.group(2) else "1ère" if n.group(3) else "Terminale"
    c = re.search(r"classe\s*(?:de|:)?\s*([0-9A-Za-zèé]{1,4}\s*[A-Za-z]?\s*\d?)", t, re.I)
    if c: r["classe"] = c.group(1).strip()
    e = re.search(r"((?:coll[èe]ge|lyc[ée]e|[ée]cole|institut|cours|complexe)[^,\n.;]{3,80})", t, re.I)
    if e: r["ecole"] = e.group(1).strip()
    p_ = re.search(r"(?i:professeur|prof\.?|enseignant|enseignante|encadreur)\s*(?:de [a-zéèêA-Z\-]+\s*)?[:\-]?\s*((?:M\.|Mme|Mr|Monsieur|Madame|Mlle)?\s*[A-ZÉ][\wéèï'’\-]+(?:[ ]+[A-ZÉ][\wéèï'’\-]+){0,2})", t)
    if p_: r["prof"] = p_.group(1).strip()
    g = re.search(r"groupe\s*(?:n°|numéro|num|no)?\s*(\d+)", t, re.I)
    if g: r["groupe"] = "GROUPE " + g.group(1)
    mb = next((x for x in re.finditer(r"(?i:membres?|[ée]l[èe]ves?|noms?|compos[ée] de|:)[ ]*[:\-]?[ ]*([A-ZÉ][^\n]{3,300})$", t, re.M) if "," in x.group(1) and not re.search(r"(?i)th[èe]me|sujet", x.group(0)[:12])), None)
    if mb: r["membres"] = [x.strip(" .") for x in re.split(r",|;| et ", mb.group(1)) if 2 < len(x.strip()) < 60][:20]
    for k, pat in (("SVT", r"\bsvt\b|sciences de la vie"), ("Histoire-Géographie", r"histoire|g[ée]ographie|\bhg\b"), ("Français", r"fran[cç]ais|litt[ée]rature|roman|conte"), ("Anglais", r"anglais|english"), ("Mathématiques", r"math"), ("Physique-Chimie", r"physique|chimie|\bpc\b"), ("Philosophie", r"philo"), ("EDHC", r"edhc|citoyen"), ("Informatique-TIC", r"informatique|\btic\b")):
        if re.search(pat, t, re.I): r["matiere"] = k; break
    return r
def extraire_expose(c, u):
    t = _txt(c.get("infos"), 3000).strip()
    if len(t) < 3: return 400, {"error": "Écris au moins le thème de ton exposé."}
    h = _heuristiques_expose(t)
    msg = ("Voici ce qu'un élève a écrit pour demander un exposé : « " + t + " ». Extrais les informations et réponds UNIQUEMENT par un objet JSON valide, sans autre texte, avec exactement ces clés : "
           '{"theme":"","matiere":"","niveau":"","ecole":"","classe":"","prof":"","annee":"","groupe":"","membres":[],"modele":""}. '
           "niveau parmi 6e, 5e, 4e, 3e, 2nde, 1ère, Terminale ; modele parmi classique, svt, texte, anglais (svt pour la SVT, texte pour l'étude d'un texte en français, anglais si l'exposé est en anglais, sinon classique) ; "
           "theme = le sujet de l'exposé en une phrase courte ; laisse \"\" ce qui n'est pas écrit, n'invente rien.")
    code, rep = repondre({"messages": [{"role": "user", "content": msg}], "mode": "expose", "matiere": ""}, u[0], "")
    ia = {}
    if code == 200:
        m = re.search(r"\{.*\}", rep.get("reply", ""), re.S)
        try: ia = json.loads(m.group(0)) if m else {}
        except Exception: ia = {}
        if not isinstance(ia, dict): ia = {}
    out = {}
    for k in ("theme", "matiere", "niveau", "ecole", "classe", "prof", "annee", "groupe", "modele"):
        v = ia.get(k) if isinstance(ia.get(k), str) else ""
        out[k] = _txt(v.strip() or h.get(k, ""), 140)
    mem = ia.get("membres") if isinstance(ia.get("membres"), list) else []
    out["membres"] = [_txt(x, 60) for x in (mem or h["membres"]) if isinstance(x, str) and x.strip()][:20]
    if out["niveau"] not in ("6e", "5e", "4e", "3e", "2nde", "1ère", "Terminale"): out["niveau"] = h["niveau"] if h["niveau"] else ""
    if out["modele"] not in TYPES_PLAN: out["modele"] = {"SVT": "svt", "Anglais": "anglais"}.get(out["matiere"], "classique")
    if not out["theme"]: out["theme"] = _txt(re.sub(r"\s+", " ", t.split("\n")[0]), 140)
    return 200, {"champs": out}
def modifier_expose(c, u):
    doc = c.get("doc") if isinstance(c.get("doc"), dict) else {}
    consigne = _txt(c.get("consigne"), 600).strip()
    if len(consigne) < 2: return 400, {"error": "Écris ce que tu veux changer."}
    secs = [x for x in (doc.get("sections") if isinstance(doc.get("sections"), list) else [])[:40] if isinstance(x, dict)]
    compact = {k: (doc.get(k) if isinstance(doc.get(k), (str, list)) else "") for k in ("theme", "matiere", "niveau", "modele", "ecole", "classe", "prof", "groupe", "annee", "membres")}
    compact["sections"] = [{"i": i, "titre": _txt(x.get("titre"), 150), "n": 2 if x.get("n") == 2 else 1, "texte": _txt(x.get("texte"), 900)} for i, x in enumerate(secs)]
    msg = ("Voici un exposé d'élève au format JSON : " + json.dumps(compact, ensure_ascii=False) + "\nL'élève demande : « " + consigne + " ».\n"
           "Applique sa demande et réponds UNIQUEMENT par un objet JSON valide, sans autre texte : "
           '{"reponse":"une phrase courte en français qui dit ce que tu as fait","champs":{},"sections":[]}. '
           "champs : seulement les clés à changer parmi theme, matiere, niveau, ecole, classe, prof, annee, groupe, membres (liste), modele. "
           'sections : liste d\'actions, chacune {"i":numéro de la partie,"action":"remplacer"} avec seulement les clés modifiées titre et/ou texte (le texte COMPLET de la partie), ou {"i":numéro,"action":"supprimer"}, ou {"action":"ajouter","apres":numéro de la partie après laquelle insérer (-1 pour tout au début),"titre":"...","n":1 ou 2,"texte":"..."}. '
           "Règles : ne change que ce que l'élève demande ; une partie ajoutée est rédigée en 100 à 180 mots, en langage clair, à partir des cours ; garde Introduction en premier et Conclusion en dernier ; si la demande est impossible ici (couleur de police, mise en page précise), laisse champs et sections vides et dis-le dans reponse ; n'invente aucun fait.")
    code, rep = repondre({"messages": [{"role": "user", "content": msg}], "mode": "expose", "matiere": ""}, u[0], _txt(doc.get("niveau"), 20))
    if code != 200: return code, rep
    m = re.search(r"\{.*\}", rep.get("reply", ""), re.S)
    try: o = json.loads(m.group(0)) if m else {}
    except Exception: o = {}
    if not isinstance(o, dict): o = {}
    champs = {}
    for k in ("theme", "matiere", "niveau", "ecole", "classe", "prof", "annee", "groupe"):
        if isinstance(o.get("champs", {}).get(k) if isinstance(o.get("champs"), dict) else None, str): champs[k] = _txt(o["champs"][k], 140)
    ch = o.get("champs") if isinstance(o.get("champs"), dict) else {}
    if ch.get("modele") in TYPES_PLAN: champs["modele"] = ch["modele"]
    if isinstance(ch.get("membres"), list): champs["membres"] = [_txt(x, 60) for x in ch["membres"] if isinstance(x, str) and x.strip()][:20]
    ops = []
    for x in (o.get("sections") if isinstance(o.get("sections"), list) else [])[:20]:
        if not isinstance(x, dict) or x.get("action") not in ("remplacer", "supprimer", "ajouter"): continue
        r = {"action": x["action"]}
        for k in ("i", "apres"):
            if isinstance(x.get(k), int) and -1 <= x[k] < 60: r[k] = x[k]
        if x["action"] in ("remplacer", "supprimer") and "i" not in r: continue
        for k, L in (("titre", 150), ("texte", 4000)):
            if isinstance(x.get(k), str): r[k] = _txt(x[k], L)
        if x.get("n") in (1, 2): r["n"] = x["n"]
        ops.append(r)
    return 200, {"reponse": _txt(o.get("reponse") if isinstance(o.get("reponse"), str) else "C'est fait.", 300), "champs": champs, "sections": ops}

def expose_ia(c, u):
    if c.get("action") == "extraire": return extraire_expose(c, u)
    if c.get("action") == "modifier": return modifier_expose(c, u)
    theme, action = _txt(c.get("theme"), 200).strip(), c.get("action")
    if not theme: return 400, {"error": "Écris d'abord le thème de l'exposé."}
    niveau, matiere = _txt(c.get("niveau"), 20), _txt(c.get("matiere"), 40)
    modele = c.get("modele") if c.get("modele") in TYPES_PLAN else "classique"
    cadre = "Thème de l'exposé : %s." % theme + (" Matière : %s." % matiere if matiere else "") + (" Classe : %s." % niveau if niveau else "")
    if action == "plan":
        msg = cadre + " " + TYPES_PLAN[modele] + "Réponds UNIQUEMENT par le plan, une ligne par titre, au format exact : « Introduction », « I. Titre de la partie », « 1. Titre de la sous-partie », « Conclusion ». Titres courts et précis, aucune autre phrase." + exemples_modeles(theme, matiere)
    elif action == "texte":
        titre = _txt(c.get("titre"), 150).strip()
        if not titre: return 400, {"error": "Donne d'abord un titre à cette partie."}
        plan = " ; ".join(_txt(x, 90) for x in (c.get("plan") if isinstance(c.get("plan"), list) else [])[:40])
        genre = c.get("genre") if c.get("genre") in ("intro", "concl", "partie", "sous") else "sous"
        if genre == "intro":
            cons = "Rédige l'INTRODUCTION en 3 paragraphes courts : (1) amener le sujet et son contexte ; (2) poser le problème (la problématique) ; (3) annoncer le plan en citant les grandes parties dans l'ordre. Environ 150 mots."
        elif genre == "concl":
            cons = "Rédige la CONCLUSION en 2 paragraphes courts : (1) un bilan qui résume l'essentiel de chaque partie ; (2) une ouverture ou une réflexion finale. Environ 120 mots."
        elif genre == "partie":
            cons = "Rédige seulement une courte phrase d'introduction de cette grande partie (2 à 3 phrases, 40 mots) qui annonce ses sous-parties ; les détails seront dans les sous-parties."
        elif modele == "svt":
            cons = "Rédige cette sous-partie comme dans un exposé de SVT : phrases courtes et factuelles (« On observe… », « On constate… », « On en déduit… » selon le titre), en t'appuyant sur les extraits du cours. 60 à 120 mots."
        else:
            cons = "Rédige uniquement cette partie : 100 à 180 mots, avec des idées précises et des exemples, sans répéter les autres parties."
        msg = cadre + " Plan complet : " + plan + ". Partie à rédiger : « %s ». " % titre + cons + " Langage clair que les élèves pourront présenter à l'oral, en paragraphes, sans titre ni liste à puces." + (" Écris en anglais." if modele == "anglais" else "")
        if genre in ("intro", "concl"):
            for m in modeles_proches(theme, matiere, 1):
                modele_t = m["intro"] if genre == "intro" else m["concl"]
                if modele_t: msg += "\nExemple de style (sur un autre thème, ne pas recopier) : " + modele_t[:500]
    else: return 400, {"error": "Action inconnue."}
    code, rep = repondre({"messages": [{"role": "user", "content": msg}], "mode": "expose", "matiere": matiere}, u[0], niveau)
    return code, rep

# ---------- Espace parents : lien avec l'enfant (accord de l'enfant), résumé de la semaine, aide au parent ----------
CODE_ALPHA = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
def creer_invitation(u):
    sql("delete from invites where enfant=? or exp<?", (u[0], time.time()))
    code = "".join(secrets.choice(CODE_ALPHA) for _ in range(8))
    sql("insert into invites values(?,?,?)", (code, u[0], time.time() + 72 * 3600))
    return 200, {"code": code, "valable_heures": 72}
def lier_enfant(u, c, ip):
    if trop_de_tentatives(ip, "lien", 12, 3600) or trop_de_tentatives(str(u[0]), "lien-u", 12, 3600): jrn(ip, "lien-trop-essais"); return 429, {"error": "Trop d'essais. Réessaie plus tard."}
    code = re.sub(r"[^A-Z0-9]", "", str(c.get("code", "")).upper())[:12]
    r = sql("select enfant from invites where code=? and exp>?", (code, time.time())).fetchone() if code else None
    if not r:
        jrn(ip, "lien-code-faux"); return 404, {"error": "Code invalide ou expiré. Demande à ton enfant d'en créer un nouveau."}
    if sql("select count(*) from liens where parent=?", (u[0],)).fetchone()[0] >= 10: return 400, {"error": "Tu as déjà 10 enfants liés."}
    sql("insert or ignore into liens(parent, enfant, statut) values(?,?,'accepte')", (u[0], r[0]))
    sql("update liens set statut='accepte' where parent=? and enfant=?", (u[0], r[0]))
    return 200, {"ok": True, "message": "Enfant ajouté. Tu peux voir son résumé de la semaine."}
def enfants_de(u):
    L = sql("select e.id, e.nom, e.prenoms, coalesce(nullif(e.etudes,''), e.niveau), l.statut from liens l join users e on e.id=l.enfant where l.parent=? order by l.cree", (u[0],)).fetchall()
    import datetime
    j7 = (datetime.date.today() - datetime.timedelta(days=6)).isoformat()
    def f(r):
        dd = {"id": r[0], "nom": r[1], "prenoms": r[2], "niveau": r[3]}
        if r[4] == "accepte":
            dd["actifs"] = sql("select count(*) from usage where uid=? and jour>=? and n>0", (r[0], j7)).fetchone()[0]
            dd["questions"] = sql("select coalesce(sum(n),0) from usage where uid=? and jour>=?", (r[0], j7)).fetchone()[0]
        return dd
    return {"enfants": [f(r) for r in L if r[4] == "accepte"], "attente": [f(r) for r in L if r[4] == "attente"]}
def demandes_de(u):
    L = sql("select p.id, p.nom, p.prenoms, l.statut from liens l join users p on p.id=l.parent where l.enfant=? order by l.cree", (u[0],)).fetchall()
    f = lambda r: {"id": r[0], "nom": r[1], "prenoms": r[2]}
    return {"demandes": [f(r) for r in L if r[3] == "attente"], "parents": [f(r) for r in L if r[3] == "accepte"]}
def repondre_demande(u, c):
    pid, act = ent(c.get("parent")), c.get("action")
    if not sql("select 1 from liens where parent=? and enfant=?", (pid, u[0])).fetchone(): return 404, {"error": "Demande introuvable."}
    if act == "accepter": sql("update liens set statut='accepte' where parent=? and enfant=?", (pid, u[0]))
    elif act in ("refuser", "retirer"): sql("delete from liens where parent=? and enfant=?", (pid, u[0]))
    else: return 400, {"error": "Action inconnue."}
    return 200, {"ok": True}
def enfant_lie(u, eid):
    return sql("select e.id, e.nom, e.prenoms, coalesce(nullif(e.etudes,''), e.niveau) from liens l join users e on e.id=l.enfant where l.parent=? and l.enfant=? and l.statut='accepte'", (u[0], eid)).fetchone()
def resume_enfant(u, eid):
    import datetime
    e = enfant_lie(u, eid)
    if not e: return 404, {"error": "Enfant introuvable ou demande non acceptée."}
    auj = datetime.date.today(); jours = [(auj - datetime.timedelta(days=i)).isoformat() for i in range(7)]
    use = {j: n for j, n in sql("select jour, n from usage where uid=? and jour>=?", (eid, jours[-1])).fetchall()}
    actifs = sum(1 for j in jours if use.get(j, 0) > 0); q = sum(use.values())
    mats = [{"matiere": m, "n": n} for m, n in sql("select matiere, sum(n) from activite where uid=? and jour>=? group by matiere order by 2 desc limit 4", (eid, jours[-1])).fetchall()]
    notions = [r[0] for r in sql("select titre from notions where uid=? and due<=? order by due limit 5", (eid, auj.isoformat())).fetchall()]
    ratt = sql("select r.notion, c.nom, r.vu from rattrapages r join classes c on c.id=r.cid where r.uid=? order by r.id desc limit 5", (eid,)).fetchall()
    try: serie = statistiques(eid).get("serie", 0)
    except Exception: serie = 0
    pre = ((e[2] or e[1]) or "").split(" ")[0]
    der = sql("select max(jour) from usage where uid=? and n>0", (eid,)).fetchone()[0]
    try: depuis = (auj - datetime.date.fromisoformat(der)).days if der else None
    except Exception: depuis = None
    alerte = ""
    if depuis is None: alerte = "%s n'a pas encore utilisé Jetson AI." % pre
    elif depuis >= 3: alerte = "%s n'a pas travaillé depuis %d jours." % (pre, depuis)
    if actifs == 0: conseil = "%s n'a pas utilisé Jetson AI cette semaine. Proposez-lui 15 minutes aujourd'hui, après le repas, sur une seule matière." % pre
    elif actifs <= 2: conseil = "Un bon début. Visez 3 jours de travail dans la semaine, 15 minutes à chaque fois."
    elif actifs >= 5: conseil = "Excellent rythme ! Félicitez %s pour sa régularité." % pre
    else: conseil = "Bon rythme. Continuez à l'encourager."
    if notions: conseil += " Demandez-lui de revoir : " + " ; ".join(n[:60] for n in notions[:3]) + "."
    return 200, {"enfant": {"id": e[0], "nom": e[1], "prenoms": e[2], "niveau": e[3]}, "jours_actifs": actifs, "sur": 7, "questions": q, "serie": serie,
                 "alerte": alerte, "depuis": depuis, "matieres": mats, "notions": notions, "rattrapages": [{"notion": r[0], "classe": r[1], "vu": bool(r[2])} for r in ratt], "conseil": conseil,
                 "jours": [{"jour": j, "n": use.get(j, 0)} for j in reversed(jours)]}
def aide_parent(u, c):
    e = enfant_lie(u, ent(c.get("enfant")))
    if not e: return 404, {"error": "Enfant introuvable ou demande non acceptée."}
    sujet = _txt(c.get("sujet"), 200).strip()
    if not sujet: return 400, {"error": "Écris la leçon ou le sujet que ton enfant étudie."}
    msg = "Je suis le parent d'un enfant en classe de %s. Sa leçon ou son sujet : %s. Aide-moi à l'aider." % (e[3] or "collège", sujet)
    return repondre({"messages": [{"role": "user", "content": msg}], "mode": "parent", "simple": True, "_p": 1}, u[0], e[3])

# ---------- Jetson Profs : cours particuliers (profil du professeur, demandes de rendez-vous) ----------
MODES_COURS = ("en ligne", "à domicile", "les deux")
def profil_cours(u):
    r = sql("select actif, matieres, niveaux, ville, tarif, mode, dispo, bio from profs where uid=?", (u[0],)).fetchone()
    k = ("actif", "matieres", "niveaux", "ville", "tarif", "mode", "dispo", "bio")
    d = dict(zip(k, r)) if r else {"actif": 0, "matieres": "", "niveaux": "", "ville": "", "tarif": "", "mode": "en ligne", "dispo": "", "bio": ""}
    d["actif"] = bool(d["actif"]); d["nom"] = (u[4] or "") + " " + (u[3] or ""); return d
def enregistrer_profil_prof(u, c):
    mode = c.get("mode") if c.get("mode") in MODES_COURS else "en ligne"
    v = {k: _txt(c.get(k), n).strip() for k, n in (("matieres", 120), ("niveaux", 60), ("ville", 60), ("tarif", 60), ("dispo", 200), ("bio", 500))}
    actif = 1 if c.get("actif") else 0
    if actif and (not v["matieres"] or not v["niveaux"]): return 400, {"error": "Pour apparaître dans la liste, indique au moins tes matières et tes niveaux."}
    sql("insert into profs(uid,actif,matieres,niveaux,ville,tarif,mode,dispo,bio) values(?,?,?,?,?,?,?,?,?) on conflict(uid) do update set actif=?,matieres=?,niveaux=?,ville=?,tarif=?,mode=?,dispo=?,bio=?,maj=current_timestamp",
        (u[0], actif, v["matieres"], v["niveaux"], v["ville"], v["tarif"], mode, v["dispo"], v["bio"], actif, v["matieres"], v["niveaux"], v["ville"], v["tarif"], mode, v["dispo"], v["bio"]))
    return 200, {"ok": True}
NIV_ORDRE = ["6e", "5e", "4e", "3e", "2nde", "1ere", "terminale"]
def _niv_code(t):
    t = fold(t or "").replace("eme", "e").replace("ere", "ere")
    m = re.search(r"\b(6|5|4|3)\s*e?\b|\b(2)\s*(?:nde|nd|de)\b|\b(1)\s*(?:ere|re|er)?\b|terminale|\btle\b|\bterm\b", t)
    if not m: return None
    if m.group(1): return m.group(1) + "e"
    if m.group(2): return "2nde"
    if m.group(3): return "1ere"
    return "terminale"
def niveaux_du_prof(txt):
    """« 6e à 3e », « collège », « 2nde, 1ère et Terminale »… -> ensemble de niveaux couverts."""
    t = re.sub(r"\b(?:de|la|le|du|en|classes?|niveaux?)\b", " ", fold(txt or "")); ens = set()
    if re.search(r"tous|toutes", t): ens |= set(NIV_ORDRE)
    if "college" in t: ens |= {"6e", "5e", "4e", "3e"}
    if "lycee" in t: ens |= {"2nde", "1ere", "terminale"}
    for m in re.finditer(r"(\w+)\s*(?:a|au|-|–|jusqu'?a)\s*(\w+)", t):
        x, y = _niv_code(m.group(1)), _niv_code(m.group(2))
        if x and y and x in NIV_ORDRE and y in NIV_ORDRE:
            i, j = sorted((NIV_ORDRE.index(x), NIV_ORDRE.index(y))); ens |= set(NIV_ORDRE[i:j + 1])
    for m in re.finditer(r"\b(?:6|5|4|3)\s*e(?:me)?\b|\b2\s*(?:nde|nd|de)\b|\b1\s*(?:ere|re|er)\b|terminale|\btle\b", t):
        c = _niv_code(m.group(0))
        if c: ens.add(c)
    return ens
def liste_profs(q):
    mat, niv, ville = [fold(str(q.get(k, [""])[0])[:60]) for k in ("matiere", "niveau", "ville")]
    out = []
    for r in sql("select p.uid, u.nom, u.prenoms, p.matieres, p.niveaux, p.ville, p.tarif, p.mode, p.dispo, p.bio from profs p join users u on u.id=p.uid where p.actif=1 order by p.maj desc limit 200").fetchall():
        if mat and mat not in fold(r[3]) and not (len(mat) >= 4 and mat[:4] in fold(r[3])): continue
        if niv:
            c = _niv_code(niv)
            if not ((c and c in niveaux_du_prof(r[4])) or niv in fold(r[4])): continue
        if ville and ville not in fold(r[5]): continue
        out.append({"id": r[0], "nom": ((r[2] or "") + " " + (r[1] or "")).strip(), "matieres": r[3], "niveaux": r[4], "ville": r[5], "tarif": r[6], "mode": r[7], "dispo": r[8], "bio": r[9]})
        if len(out) >= 40: break
    return {"profs": out}
def demander_rdv(u, c, ip):
    if trop_de_tentatives(ip, "rdv", 10, 3600): return 429, {"error": "Trop de demandes. Réessaie plus tard."}
    pid = ent(c.get("prof"))
    if not sql("select 1 from profs where uid=? and actif=1", (pid,)).fetchone(): return 404, {"error": "Professeur introuvable."}
    jour, heure = _txt(c.get("jour"), 10), _txt(c.get("heure"), 5)
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", jour) or jour < time.strftime("%Y-%m-%d"): return 400, {"error": "Choisis une date à partir d'aujourd'hui."}
    if not re.fullmatch(r"\d{2}:\d{2}", heure): return 400, {"error": "Choisis une heure."}
    mat = _txt(c.get("matiere"), 40).strip()
    if not mat: return 400, {"error": "Indique la matière."}
    if sql("select count(*) from rdv where demandeur=? and statut='attente'", (u[0],)).fetchone()[0] >= 5: return 400, {"error": "Tu as déjà 5 demandes en attente."}
    sql("insert into rdv(prof,demandeur,matiere,niveau,jour,heure,message) values(?,?,?,?,?,?,?)", (pid, u[0], mat, _txt(c.get("niveau") or u[6], 20), jour, heure, _txt(c.get("message"), 300).strip()))
    notifier([pid], "Nouvelle demande de rendez-vous", "%s – %s à %s" % (mat, jour, heure), genre="rdv")
    return 200, {"ok": True, "message": "Demande envoyée. Le professeur va répondre : tu verras sa réponse dans « Mes demandes »."}
def rdv_du_prof(u):
    L = sql("select r.id, d.nom, d.prenoms, d.role, r.matiere, r.niveau, r.jour, r.heure, r.message, r.statut, r.lien, d.cle from rdv r join users d on d.id=r.demandeur where r.prof=? order by r.jour desc, r.heure desc limit 100", (u[0],)).fetchall()
    return {"rdv": [{"id": r[0], "nom": ((r[2] or "") + " " + (r[1] or "")).strip(), "role": r[3], "matiere": r[4], "niveau": r[5], "jour": r[6], "heure": r[7], "message": r[8], "statut": r[9], "lien": r[10],
                     "contact": r[11] if r[9] == "accepte" and r[3] != "eleve" else ""} for r in L]}
def repondre_rdv(u, c):
    rid, act = ent(c.get("id")), c.get("action")
    r = sql("select statut from rdv where id=? and prof=?", (rid, u[0])).fetchone()
    if not r: return 404, {"error": "Demande introuvable."}
    if act == "accepter": sql("update rdv set statut='accepte', lien=? where id=?", (_txt(c.get("lien"), 200).strip(), rid))
    elif act == "refuser": sql("update rdv set statut='refuse' where id=?", (rid,))
    else: return 400, {"error": "Action inconnue."}
    _d = sql("select demandeur from rdv where id=?", (rid,)).fetchone()
    if _d: notifier([_d[0]], "Rendez-vous " + ("accepté" if act == "accepter" else "refusé"), "Le professeur a répondu à ta demande. Ouvre Jetson AI pour voir sa réponse.", genre="rdv")
    return 200, {"ok": True}
def mes_rdv(u):
    L = sql("select r.id, p.nom, p.prenoms, r.matiere, r.jour, r.heure, r.statut, r.lien, p.cle, pf.mode from rdv r join users p on p.id=r.prof left join profs pf on pf.uid=r.prof where r.demandeur=? order by r.jour desc, r.heure desc limit 50", (u[0],)).fetchall()
    return {"rdv": [{"id": r[0], "prof": ((r[2] or "") + " " + (r[1] or "")).strip(), "matiere": r[3], "jour": r[4], "heure": r[5], "statut": r[6], "lien": r[7] if r[6] == "accepte" else "", "contact": r[8] if r[6] == "accepte" else "", "mode": r[9] or ""} for r in L]}
def annuler_rdv(u, c):
    sql("update rdv set statut='annule' where id=? and demandeur=? and statut in ('attente','accepte')", (ent(c.get("id")), u[0])); return 200, {"ok": True}

# ---------- Tableau de bord (chiffres anonymes) ----------
_ca = ICI / "cle-admin.txt"
CODE_ADMIN = os.environ.get("ADMIN_CODE", "") or (_ca.read_text(encoding="utf8").strip().splitlines()[0].strip() if _ca.exists() and _ca.read_text(encoding="utf8").strip() else "")
ADMIN_PATH = os.environ.get("ADMIN_PATH", "/admin")
if not ADMIN_PATH.startswith("/"): ADMIN_PATH = "/" + ADMIN_PATH
def admin_auth(c, ip):
    """Vérifie le code administrateur. Seuls les codes FAUX comptent pour le blocage (8 par adresse et 30 au total, par 15 minutes)."""
    import hmac
    if not CODE_ADMIN or len(CODE_ADMIN) < 12: return 403, {"error": "Tableau de bord désactivé : écris un code d'au moins 12 caractères dans le fichier cle-admin.txt, puis relance."}
    t = time.time()
    for k, mx in ((ip, 8), ("*", 30)):
        L = [x for x in TENTATIVES.get((k, "admin-echec"), []) if t - x < 900]; TENTATIVES[(k, "admin-echec")] = L
        if len(L) >= mx: return 429, {"error": "Trop d'essais. Réessaie dans 15 minutes."}
    if not hmac.compare_digest(str(c.get("code", "")).encode(), CODE_ADMIN.encode()):
        for k in (ip, "*"): TENTATIVES.setdefault((k, "admin-echec"), []).append(t)
        jrn(ip, "admin-echec"); return 403, {"error": "Code incorrect."}
    return None

def stats_admin(c, ip):
    import datetime
    err = admin_auth(c, ip)
    if err: return err
    n = lambda q, a=(): sql(q, a).fetchone()[0]
    auj = datetime.date.today(); j14 = [(auj - datetime.timedelta(days=i)).isoformat() for i in range(13, -1, -1)]; j7 = (auj - datetime.timedelta(days=6)).isoformat()
    use = dict(sql("select jour, sum(n) from usage where jour>=? group by jour", (j14[0],)).fetchall())
    villes = {}; regions = {}
    for (d,) in sql("select data from users where role='eleve'").fetchall():
        try: v = str(json.loads(d or "{}").get("ville", "")).strip().title()
        except Exception: v = ""
        if v: villes[v] = villes.get(v, 0) + 1
        try: rg = str(json.loads(d or "{}").get("region", "")).strip()
        except Exception: rg = ""
        if rg: regions[rg] = regions.get(rg, 0) + 1
    return 200, {"eleves": n("select count(*) from users where role='eleve'"), "parents": n("select count(*) from users where role='parent'"), "enseignants": n("select count(*) from users where role='enseignant'"),
                 "visiteurs": n("select count(*) from users where role='visiteur'"), "en_ligne": n("select count(*) from users where vu>?", (time.time() - 300,)), "questions_total": n("select coalesce(sum(n),0) from usage"),
                 "actifs_7j": n("select count(distinct uid) from usage u join users x on x.id=u.uid where x.role='eleve' and u.jour>=?", (j7,)), "signalements": n("select count(*) from signalements"),
                 "jours": [{"jour": j, "n": use.get(j, 0)} for j in j14],
                 "matieres": [list(r) for r in sql("select matiere, sum(n) from activite group by matiere order by 2 desc limit 10").fetchall()],
                 "niveaux": [list(r) for r in sql("select coalesce(nullif(etudes,''), niveau, '?'), count(*) from users where role='eleve' group by 1 order by 2 desc").fetchall()],
                 "villes": sorted(villes.items(), key=lambda x: -x[1])[:10], "regions": sorted(regions.items(), key=lambda x: -x[1])[:35],
                 "journal": [[r[0], r[1], r[2]] for r in sql("select t, evt, ip from journal order by id desc limit 25").fetchall()],
                 "bloquees": [list(r) for r in sql("select titre, count(distinct uid) from notions where boite<=1 group by titre order by 2 desc limit 10").fetchall()]}

def _d(r):
    try: return json.loads(r[7] or "{}")
    except Exception: return {}
def _ligne(r):
    d = _d(r)
    return {"id": r[0], "role": r[1], "nom": r[3] or "", "prenoms": r[4] or "", "niveau": r[5] or "", "etudes": r[6] or "", "region": d.get("region", ""), "ville": d.get("ville", ""),
            "tel": (d.get("tel", "") if r[1] == "eleve" else r[2]), "cree": r[8], "vu": r[12] or 0, "bloque": r[13] or 0}
def _log_admin(ip, action, cible="", detail=""):
    try: sql("insert into actions_admin(t, action, cible, detail, ip) values(?,?,?,?,?)", (time.time(), action[:40], str(cible)[:60], str(detail)[:200], str(ip)[:45]))
    except Exception: pass
CHAMPS_MODIFIABLES = ("nom", "prenoms", "niveau", "etudes", "region", "ville", "genre", "hab", "etab", "naissance", "email")
def supprimer_compte(uid):
    for q in ("delete from sessions where uid=?", "delete from usage where uid=?", "delete from activite where uid=?", "delete from notions where uid=?", "delete from classe_eleves where uid=?",
              "delete from liens where parent=? or enfant=?", "delete from profs where uid=?", "delete from exposes where uid=?", "delete from signalements where uid=?", "delete from rattrapages where uid=?", "delete from presence where uid=?", "delete from presence_cours where uid=?", "delete from push_abos where uid=?", "delete from notifs where uid=?"):
        try: sql(q, (uid, uid) if q.count("?") == 2 else (uid,))
        except Exception: pass
    try: sql("delete from docs_prof where uid=?", (uid,))
    except Exception: pass
    sql("delete from users where id=?", (uid,))
def admin_api(c, ip):
    err = admin_auth(c, ip)
    if err: return err
    op = str(c.get("op", "")); now = time.time(); auj = datetime.date.today()
    def user(): return sql("select * from users where id=?", (ent(c.get("id")),)).fetchone()
    if op == "notif_etat":
        par = {r[0]: r[1] for r in sql("select u.role, count(distinct a.uid) from push_abos a join users u on u.id=a.uid group by u.role").fetchall()}
        tot = {r[0]: r[1] for r in sql("select role, count(*) from users group by role").fetchall()}
        return 200, {"actif": bool(PUSH_OK), "abonnes": par, "comptes": tot}
    if op == "notif_envoyer":
        titre, texte = str(c.get("titre", "")).strip()[:80], str(c.get("texte", "")).strip()[:160]
        if len(titre) < 2 or len(texte) < 3: return 400, {"error": "Écris un titre et un message."}
        ids = uids_abonnes(str(c.get("role", "")))
        diffuser_global(titre, texte, str(c.get("role", "")), "message")
        try: sql("insert into actions_admin(t,action,cible,detail,ip) values(?,?,?,?,?)", (now, "notification", str(c.get("role", "")) or "tous", titre[:60], str(ip)[:45]))
        except Exception: pass
        return 200, {"ok": True, "envoyes": len(ids)}
    if op == "en_ligne":
        L = [_ligne(r) for r in sql("select * from users where vu>? order by vu desc limit 200", (now - 300,)).fetchall()]
        par = {}
        for x in L: par[x["role"]] = par.get(x["role"], 0) + 1
        ce_jour = sql("select count(distinct uid) from presence where jour=?", (auj.isoformat(),)).fetchone()[0]
        j7 = (auj - datetime.timedelta(days=6)).isoformat()
        heures = dict(sql("select heure, count(*) from presence where jour>=? group by heure", (j7,)).fetchall())
        return 200, {"en_ligne": L, "par_role": par, "aujourdhui": ce_jour, "heures": [[h, heures.get(h, 0)] for h in range(24)]}
    if op == "utilisateurs":
        q = fold(str(c.get("q", "")).strip())[:60]; role = str(c.get("role", "")); reg = str(c.get("region", "")); etu = str(c.get("etudes", ""))
        cle_mat = hcle("eleve", q) if q else ""
        out = []
        for r in sql("select * from users order by id desc limit 5000").fetchall():
            if role and r[1] != role: continue
            l = _ligne(r)
            if reg and l["region"] != reg: continue
            if etu and l["etudes"] != etu: continue
            if q and not (q in fold(" ".join((l["nom"], l["prenoms"], l["ville"], l["region"], l["tel"]))) or (r[1] == "eleve" and r[2] == cle_mat)): continue
            out.append(l)
        return 200, {"total": len(out), "liste": out[:100]}
    if op == "fiche":
        r = user()
        if not r: return 404, {"error": "Compte introuvable."}
        d = {k: v for k, v in _d(r).items() if k not in ("pin", "pin2")}
        jours = [(auj - datetime.timedelta(days=i)).isoformat() for i in range(13, -1, -1)]
        use = dict(sql("select jour, n from usage where uid=?", (r[0],)).fetchall())
        extra = {"questions": sql("select coalesce(sum(n),0) from usage where uid=?", (r[0],)).fetchone()[0], "signalements": sql("select count(*) from signalements where uid=?", (r[0],)).fetchone()[0],
                 "notions": sql("select count(*) from notions where uid=?", (r[0],)).fetchone()[0], "jours": [[j[8:], use.get(j, 0)] for j in jours]}
        return 200, {"ligne": _ligne(r), "donnees": d, **extra}
    if op == "modifier":
        r = user()
        if not r: return 404, {"error": "Compte introuvable."}
        ch = c.get("champs") or {}; d = _d(r); chg = []
        for k in CHAMPS_MODIFIABLES:
            if k in ch:
                v = str(ch[k]).strip()[:120]
                if k == "naissance" and v and not re.fullmatch(r"(19|20)[0-9]{2}-[0-9]{2}-[0-9]{2}", v): return 400, {"error": "Date de naissance invalide."}
                if str(d.get(k, "")) != v: chg.append(k + ": " + str(d.get(k, r[3] if k == "nom" else ""))[:30] + " -> " + v[:30])
                d[k] = v
        if not str(d.get("nom") or ch.get("nom") or r[3]).strip(): return 400, {"error": "Le nom ne peut pas être vide."}
        d["nom"] = str(d.get("nom") or r[3]); d["prenoms"] = str(d.get("prenoms", r[4] or ""))
        sql("update users set nom=?, prenoms=?, niveau=?, etudes=?, data=? where id=?", (d["nom"][:60], d["prenoms"][:80], str(d.get("niveau", r[5] or ""))[:30], str(d.get("etudes", r[6] or ""))[:30], json.dumps(d, ensure_ascii=False), r[0]))
        _log_admin(ip, "modifier", "uid %d" % r[0], "; ".join(chg)); return 200, {"ok": True}
    if op == "reinit":
        r = user()
        if not r: return 404, {"error": "Compte introuvable."}
        tmp = "".join(secrets.choice("0123456789") for _ in range(6))
        sql("update users set pin=?, pin_essais=0, pin_bloque=0 where id=?", (hpin(tmp), r[0])); sql("delete from sessions where uid=?", (r[0],))
        _log_admin(ip, "reinit-code", "uid %d" % r[0]); jrn(ip, "pin-reinitialise", "uid %d" % r[0]); return 200, {"pin_temporaire": tmp}
    if op == "bloquer":
        r = user()
        if not r: return 404, {"error": "Compte introuvable."}
        v = 1 if c.get("valeur") else 0
        sql("update users set bloque=? where id=?", (v, r[0]))
        if v: sql("delete from sessions where uid=?", (r[0],))
        _log_admin(ip, "bloquer" if v else "debloquer", "uid %d" % r[0]); return 200, {"ok": True, "bloque": v}
    if op == "supprimer":
        r = user()
        if not r: return 404, {"error": "Compte introuvable."}
        if fold(str(c.get("confirmation", "")).strip()) != fold((r[3] or "").strip()) or not (r[3] or "").strip(): return 400, {"error": "Pour supprimer, retape exactement le nom du compte."}
        supprimer_compte(r[0]); _log_admin(ip, "supprimer", "uid %d" % r[0], "%s %s" % (r[1], (r[3] or "")[:20])); return 200, {"ok": True}
    if op == "signalements":
        if c.get("suppr"): sql("delete from signalements where id=?", (ent(c.get("suppr")),)); _log_admin(ip, "signalement-traite", c.get("suppr"))
        L = [{"id": x[0], "cree": x[1], "mode": x[2], "matiere": x[3], "niveau": x[4], "question": (x[5] or "")[:500], "reponse": (x[6] or "")[:800]} for x in sql("select id, cree, mode, matiere, niveau, question, reponse from signalements order by id desc limit 60").fetchall()]
        return 200, {"liste": L}
    if op == "journal":
        return 200, {"securite": [[x[0], x[1], x[2]] for x in sql("select t, evt, ip from journal order by id desc limit 60").fetchall()],
                     "actions": [[time.strftime("%Y-%m-%d %H:%M", time.gmtime(x[0])), x[1], x[2], x[3]] for x in sql("select t, action, cible, detail from actions_admin order by id desc limit 100").fetchall()]}
    if op == "cours":
        L = sql("select d.t,d.fin,d.titre,c.nom,u.nom,u.prenoms,(select count(*) from classe_eleves e where e.cid=c.id),(select count(*) from presence_cours p where p.did=d.id),d.prevu from cours_direct d join classes c on c.id=d.cid join users u on u.id=c.prof order by d.t desc limit 200").fetchall()
        f = lambda t: datetime.datetime.utcfromtimestamp(t).strftime("%Y-%m-%d %H:%M")
        return 200, {"liste": [[f(r[8] or r[0]), (r[5] + " " + r[4]).strip(), r[3], r[2] or "", "%s / %s" % (r[7], r[6]), "terminé" if r[1] else ("à venir" if r[8] and r[8] > now else ("en cours" if now - (r[8] or r[0]) < 6 * 3600 else "expiré"))] for r in L]}
    if op == "couts":
        j30 = [(auj - datetime.timedelta(days=i)).isoformat() for i in range(29, -1, -1)]
        use = dict(sql("select jour, sum(n) from usage where jour>=? group by jour", (j30[0],)).fetchall())
        return 200, {"jours": [[j[5:], use.get(j, 0)] for j in j30], "total_30j": sum(use.values()), "total": sql("select coalesce(sum(n),0) from usage").fetchone()[0]}
    if op == "regions":
        reg = {}; vil = {}
        for r in sql("select * from users").fetchall():
            l = _ligne(r); k = l["region"] or "(non renseignée)"
            reg.setdefault(k, {"eleves": 0, "parents": 0, "enseignants": 0, "visiteurs": 0})
            reg[k][{"eleve": "eleves", "parent": "parents", "enseignant": "enseignants", "visiteur": "visiteurs"}[r[1]]] += 1
            if l["ville"]: vil.setdefault(k, {}); vil[k][l["ville"]] = vil[k].get(l["ville"], 0) + 1
        return 200, {"regions": sorted(([k, v] for k, v in reg.items()), key=lambda x: -sum(x[1].values())), "villes": {k: sorted(v.items(), key=lambda x: -x[1])[:15] for k, v in vil.items()}}
    return 400, {"error": "Opération inconnue."}
def codes_prof_admin(c, ip):
    err = admin_auth(c, ip)
    if err: return err
    act = c.get("action", "liste")
    if act == "creer":
        note = str(c.get("note", "")).strip()[:60]
        try: mx = max(0, min(1000, int(c.get("max", 1))))
        except Exception: mx = 1
        try: h = max(0, min(24 * 365, int(c.get("heures", 0))))
        except Exception: h = 0
        cd = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(8))
        sql("insert into codes_prof values(?,?,?,?,0,?)", (cd, note, (time.time() + h * 3600) if h else 0, mx, time.time())); jrn(ip, "code-prof-cree", cd[:3] + "***")
    elif act == "supprimer":
        sql("delete from codes_prof where code=?", (re.sub(r"[^A-Z0-9]", "", str(c.get("code", "")).upper()),))
    L = [{"code": r[0], "note": r[1], "exp": r[2], "max": r[3], "used": r[4]} for r in sql("select code,note,exp,max,used from codes_prof order by cree desc limit 100").fetchall()]
    return 200, {"codes": L}
def docs_prof(u, act, c=None, q=None):
    if u[1] != "enseignant": return 403, {"error": "Réservé aux enseignants."}
    if act == "liste":
        return 200, {"docs": [{"id": r[0], "titre": r[1], "cree": r[2]} for r in sql("select id, titre, cree from docs_prof where uid=? order by id desc limit 200", (u[0],)).fetchall()]}
    if act == "lire":
        r = sql("select id, titre, md from docs_prof where uid=? and id=?", (u[0], ent((q or {}).get("id", [0])[0]))).fetchone()
        return (200, {"id": r[0], "titre": r[1], "md": r[2]}) if r else (404, {"error": "Document introuvable."})
    if act == "supprimer":
        sql("delete from docs_prof where uid=? and id=?", (u[0], ent(c.get("id")))); return 200, {"ok": True}
    md = str(c.get("md", "")).strip()[:60000]; titre = " ".join(str(c.get("titre", "")).split())[:100]
    if len(md) < 20: return 400, {"error": "Rien à enregistrer."}
    if sql("select count(*) from docs_prof where uid=?", (u[0],)).fetchone()[0] >= 200: return 400, {"error": "Ta bibliothèque est pleine (200 documents) : supprime-en."}
    if not titre:
        m = re.search(r"^#*\s*\**([^\n]{3,100})", md, re.M); titre = (re.sub(r"[$\\]", "", m.group(1)).strip(" *#") if m else "Document")[:100]
    i = sql("insert into docs_prof(uid, titre, md) values(?,?,?)", (u[0], titre, md)).lastrowid
    return 200, {"ok": True, "id": i, "titre": titre}
def reinit_pin(c, ip):
    err = admin_auth(c, ip)
    if err: return err
    role = c.get("role"); cle = str(c.get("cle", "")).strip()
    if not isinstance(role, str) or role not in CHAMP_CLE or not cle: return 400, {"error": "Choisis le profil et écris le matricule ou le téléphone."}
    u = sql("select id from users where role=? and cle=?", (role, hcle(role, cle))).fetchone()
    if not u: return 404, {"error": "Aucun compte trouvé."}
    tmp = "".join(secrets.choice("0123456789") for _ in range(6))
    sql("update users set pin=?, pin_essais=0, pin_bloque=0 where id=?", (hpin(tmp), u[0])); sql("delete from sessions where uid=?", (u[0],)); jrn(ip, "pin-reinitialise", "uid %d" % u[0])
    return 200, {"pin_temporaire": tmp}
def changer_pin(u, c, ip):
    if trop_de_tentatives(str(u[0]), "chg-pin", 8, 900): return 429, {"error": "Trop d'essais."}
    nv = str(c.get("nouveau", "")).strip()
    if not PIN_RE.fullmatch(nv): return 400, {"error": "Le nouveau code doit avoir 4 à 6 chiffres."}
    if not u[9] or not verif_pin(str(c.get("ancien", "")).strip(), u[9]): return 403, {"error": "Ancien code incorrect."}
    sql("update users set pin=?, pin_essais=0 where id=?", (hpin(nv), u[0])); return 200, {"ok": True}
MANIFEST = {"name": "Jetson AI", "short_name": "Jetson AI", "start_url": "/", "display": "standalone", "background_color": "#0c3422", "theme_color": "#0c3422", "lang": "fr",
            "icons": [{"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"}, {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png"}]}
# ---------- Notifications push (Web Push : chiffrement RFC 8291 + signature VAPID) ----------
# Besoin : la bibliothèque « cryptography » (déjà dans requirements.txt). Si elle manque, les notifications sont simplement désactivées.
DB.executescript("""create table if not exists push_abos(endpoint text primary key, uid integer, p256dh text, auth text, cree real);
create table if not exists notifs(id integer primary key autoincrement, t real, uid integer default 0, role text default '', type text default 'info', titre text, texte text);
create index if not exists notifs_uid on notifs(uid, t);""")
try: DB.execute("delete from notifs where t < ?", (time.time() - 90 * 86400,)); DB.commit()
except Exception: pass
try:
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
    PUSH_OK = True
except Exception: PUSH_OK = False
def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def b64d(x): x = str(x); return base64.urlsafe_b64decode(x + "=" * (-len(x) % 4))
VAPID_PRIV, VAPID_PUB = None, ""
VAPID_SUB = os.environ.get("VAPID_SUB", "mailto:contact@jetson-ai.app")
if PUSH_OK:
    try:
        _f = DATA / "vapid.pem"
        if _f.exists(): VAPID_PRIV = serialization.load_pem_private_key(_f.read_bytes(), None)
        else:
            VAPID_PRIV = ec.generate_private_key(ec.SECP256R1())
            _f.write_bytes(VAPID_PRIV.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
            try: os.chmod(_f, 0o600)
            except Exception: pass
        VAPID_PUB = b64u(VAPID_PRIV.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint))
    except Exception: PUSH_OK = False
PUSH_HOTES = ("fcm.googleapis.com", "push.services.mozilla.com", "push.apple.com", "notify.windows.com")

def push_hote_ok(url):
    try: p = urllib.parse.urlparse(url)
    except Exception: return False
    h = (p.hostname or "").lower()
    if p.scheme == "https" and any(h == x or h.endswith("." + x) for x in PUSH_HOTES): return True
    t = os.environ.get("PUSH_HOTE_TEST", "")  # uniquement pour les tests
    return bool(t) and h == t

def push_chiffrer(p256dh, auth, data):
    ua_pub, sec = b64d(p256dh), b64d(auth)
    ua_key = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), ua_pub)
    as_priv = ec.generate_private_key(ec.SECP256R1())
    as_pub = as_priv.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    ikm = HKDF(hashes.SHA256(), 32, sec, b"WebPush: info\0" + ua_pub + as_pub).derive(as_priv.exchange(ec.ECDH(), ua_key))
    salt = os.urandom(16)
    cek = HKDF(hashes.SHA256(), 16, salt, b"Content-Encoding: aes128gcm\0").derive(ikm)
    nonce = HKDF(hashes.SHA256(), 12, salt, b"Content-Encoding: nonce\0").derive(ikm)
    return salt + (4096).to_bytes(4, "big") + bytes([len(as_pub)]) + as_pub + AESGCM(cek).encrypt(nonce, data + b"\x02", None)

def push_jwt(endpoint):
    p = urllib.parse.urlparse(endpoint)
    h = b64u(json.dumps({"typ": "JWT", "alg": "ES256"}, separators=(",", ":")).encode())
    c = b64u(json.dumps({"aud": p.scheme + "://" + p.netloc, "exp": int(time.time()) + 12 * 3600, "sub": VAPID_SUB}, separators=(",", ":")).encode())
    r, s2 = decode_dss_signature(VAPID_PRIV.sign((h + "." + c).encode(), ec.ECDSA(hashes.SHA256())))
    return h + "." + c + "." + b64u(r.to_bytes(32, "big") + s2.to_bytes(32, "big"))

class _SansRedirection(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None  # jamais de redirection : on n'envoie que vers le service de notification autorisé
_OUV_PUSH = urllib.request.build_opener(_SansRedirection())
def _ouvrir_push(req): return _OUV_PUSH.open(req, timeout=10).read()

def push_un(abo, charge):
    endpoint, p256dh, auth = abo
    if not push_hote_ok(endpoint): sql("delete from push_abos where endpoint=?", (endpoint,)); return
    try:
        req = urllib.request.Request(endpoint, data=push_chiffrer(p256dh, auth, charge), method="POST", headers={"Content-Encoding": "aes128gcm", "Content-Type": "application/octet-stream", "TTL": "86400", "Urgency": "normal", "Authorization": "vapid t=%s, k=%s" % (push_jwt(endpoint), VAPID_PUB)})
        _ouvrir_push(req)
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 404, 410): sql("delete from push_abos where endpoint=?", (endpoint,))  # abonnement périmé ou clé changée
    except Exception: pass

def push_seul(uids, titre, texte, url="/#chat"):
    """Notification du téléphone uniquement (en arrière-plan)."""
    if not PUSH_OK or not uids: return
    def go():
        try:
            ids = list({int(x) for x in uids})[:3000]
            charge = json.dumps({"t": str(titre)[:80], "b": str(texte)[:160], "u": url}, ensure_ascii=False).encode("utf8")
            abos = []
            for i in range(0, len(ids), 400):
                ch = ids[i:i + 400]
                abos += sql("select a.endpoint,a.p256dh,a.auth from push_abos a join users u on u.id=a.uid where a.uid in (%s) and coalesce(u.bloque,0)=0" % ",".join("?" * len(ch)), ch).fetchall()
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=8) as ex: list(ex.map(lambda a: push_un(a, charge), abos[:4000]))
        except Exception: pass
    threading.Thread(target=go, daemon=True).start()

def notifier(uids, titre, texte, url="/#chat", genre="info"):
    """Cloche 🔔 (toujours) + notification du téléphone (si autorisée), à ces comptes. Ne bloque jamais l'action de l'enseignant."""
    try:
        ids0 = sorted({int(x) for x in uids})[:5000]
        if ids0:
            now0 = time.time()
            with VERROU:
                DB.executemany("insert into notifs(t,uid,type,titre,texte) values(?,?,?,?,?)", [(now0, i, genre, str(titre)[:120], str(texte)[:700]) for i in ids0]); DB.commit()
    except Exception: pass
    push_seul(uids, titre, texte, url)

def notifs_de(u, liste=True):
    """Cloche : messages personnels + messages pour tous / pour son groupe, depuis l'inscription."""
    row = sql("select notif_vu, cree from users where id=?", (u[0],)).fetchone()
    vu = row[0] or 0 if row else 0
    try: debut = datetime.datetime.strptime(row[1], "%Y-%m-%d %H:%M:%S").replace(tzinfo=datetime.timezone.utc).timestamp() if row and row[1] else 0
    except Exception: debut = 0
    cond = "(uid=? or (uid=0 and (role='' or role=?))) and t>=?"
    par = (u[0], u[1], debut)
    n = sql("select count(*) from notifs where " + cond + " and t>?", par + (vu,)).fetchone()[0]
    if not liste: return n, []
    L = [{"id": r[0], "t": r[1], "type": r[2], "titre": r[3], "texte": r[4], "neuf": r[1] > vu} for r in sql("select id,t,type,titre,texte from notifs where " + cond + " order by t desc, id desc limit 40", par).fetchall()]
    return n, L

def cibles_classe(cid, parents=True):
    el = [r[0] for r in sql("select uid from classe_eleves where cid=?", (cid,)).fetchall()]
    ps = [r[0] for r in sql("select parent from liens where statut='accepte' and enfant in (%s)" % ",".join("?" * len(el)), el).fetchall()] if (parents and el) else []
    return el + ps

def diffuser_global(titre, texte, role="", genre="nouveaute"):
    """Message pour tous (ou un groupe) : une seule ligne dans la cloche + notification aux téléphones abonnés."""
    role = role if role in ("eleve", "enseignant", "parent", "visiteur") else ""
    try: sql("insert into notifs(t,uid,role,type,titre,texte) values(?,0,?,?,?,?)", (time.time(), role, genre, str(titre)[:120], str(texte)[:700]))
    except Exception: pass
    push_seul(uids_abonnes(role), titre, texte)

def uids_abonnes(role=""):
    q = "select distinct a.uid from push_abos a join users u on u.id=a.uid where coalesce(u.bloque,0)=0"
    if role in ("eleve", "enseignant", "parent", "visiteur"): return [r[0] for r in sql(q + " and u.role=?", (role,)).fetchall()]
    return [r[0] for r in sql(q).fetchall()]

def rappels_cours():
    """Rappel 15 minutes avant un cours programmé : élèves, parents et enseignant, une seule fois par cours."""
    try:
        now = time.time()
        for d in sql("select d.id,d.cid,d.titre,d.prevu,c.nom,c.prof from cours_direct d join classes c on c.id=d.cid where d.fin=0 and d.prevu>0 and d.rappel=0 and d.prevu<=? and d.prevu>?", (now + 900, now - 300)).fetchall():
            if not sql("update cours_direct set rappel=? where id=? and rappel=0", (now, d[0])).rowcount: continue
            h = datetime.datetime.utcfromtimestamp(d[3]); m = max(0, int(round((d[3] - now) / 60)))
            quand = "dans %d minute%s" % (m, "s" if m > 1 else "") if m > 0 else "maintenant"
            txt = ((d[2] + " – ") if d[2] else "") + "le cours commence %s (%02dh%02d). Ouvre Jetson AI pour rejoindre." % (quand, h.hour, h.minute)
            notifier(cibles_classe(d[1]) + ([d[5]] if d[5] else []), "Rappel : cours " + (d[4] or ""), txt, genre="cours")
    except Exception: pass

def boucle_rappels():
    while True:
        time.sleep(30); rappels_cours()

def diffuser_nouveaute():
    """À chaque mise à jour : si le fichier nouveaute.json a un nouvel « id », tout le monde reçoit une notification (une seule fois)."""
    try:
        f = ICI / "nouveaute.json"
        if not f.exists(): return
        j = json.loads(f.read_text(encoding="utf8")); nid = str(j.get("id", ""))[:40]
        DB.execute("create table if not exists push_etat(cle text primary key, val text)")
        r = sql("select val from push_etat where cle='nouveaute'").fetchone()
        if not nid or (r and r[0] == nid): return
        sql("insert into push_etat(cle,val) values('nouveaute',?) on conflict(cle) do update set val=excluded.val", (nid,))
        diffuser_global(j.get("titre", "Jetson AI"), j.get("texte", "Il y a du nouveau dans Jetson AI."))
    except Exception: pass

def push_abonner(u, c):
    if not PUSH_OK: return 503, {"error": "Les notifications ne sont pas disponibles sur ce serveur."}
    ep, k1, k2 = str(c.get("endpoint", ""))[:600], str(c.get("p256dh", ""))[:200], str(c.get("auth", ""))[:60]
    if not push_hote_ok(ep) or not k1 or not k2: return 400, {"error": "Abonnement invalide."}
    try:
        if len(b64d(k1)) != 65 or len(b64d(k2)) < 8: return 400, {"error": "Abonnement invalide."}
    except Exception: return 400, {"error": "Abonnement invalide."}
    sql("insert into push_abos(endpoint,uid,p256dh,auth,cree) values(?,?,?,?,?) on conflict(endpoint) do update set uid=excluded.uid,p256dh=excluded.p256dh,auth=excluded.auth,cree=excluded.cree", (ep, u[0], k1, k2, time.time()))
    sql("delete from push_abos where uid=? and endpoint not in (select endpoint from push_abos where uid=? order by cree desc limit 5)", (u[0], u[0]))
    return 200, {"ok": True}

SW = """const V='jetson-v1';
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(['/','/manifest.webmanifest','/icon-192.png'])).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==V).map(x=>caches.delete(x)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{const r=e.request,u=new URL(r.url);if(r.method!=='GET'||u.origin!==location.origin||u.pathname.startsWith('/api/')||u.pathname==='/fond.mp4'||u.pathname.startsWith('/nv-')||u.pathname.startsWith('/formation/'))return;
e.respondWith(fetch(r).then(x=>{if(x.ok){const y=x.clone();caches.open(V).then(c=>c.put(r,y))}return x}).catch(()=>caches.match(r).then(m=>m||caches.match('/'))))});
self.addEventListener('push',e=>{let d={};try{d=e.data.json()}catch(x){}e.waitUntil(self.registration.showNotification(d.t||'Jetson AI',{body:d.b||'',icon:'/icon-192.png',badge:'/icon-192.png',lang:'fr',data:{u:d.u||'/#chat'}}))});
self.addEventListener('notificationclick',e=>{e.notification.close();const u=(e.notification.data&&e.notification.data.u)||'/#chat';e.waitUntil(clients.matchAll({type:'window',includeUncontrolled:true}).then(l=>{for(const c of l){if('focus' in c)return c.focus()}return clients.openWindow(u)}))});"""

CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com data:; "
       "img-src 'self' data: blob:; media-src 'self' blob: https:; frame-src https://www.youtube-nocookie.com; connect-src 'self'; worker-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'")

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def ip(self):
        if TRUST_PROXY and self.headers.get("X-Forwarded-For"): return self.headers["X-Forwarded-For"].split(",")[-1].strip()
        return self.client_address[0]
    def envoyer(self, code, data, ctype="application/json; charset=utf-8", cookie=None):
        b = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode("utf8")
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(b)))
        self.send_header("X-Content-Type-Options", "nosniff"); self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY"); self.send_header("Referrer-Policy", "same-origin"); self.send_header("Permissions-Policy", "camera=(self), microphone=(self), geolocation=()")
        if ctype.startswith("text/html"): self.send_header("Content-Security-Policy", CSP)
        if cookie is not None:
            sec = "; Secure" if (TRUST_PROXY and self.headers.get("X-Forwarded-Proto") == "https") else ""
            self.send_header("Set-Cookie", "sid=%s; HttpOnly; SameSite=Lax; Path=/; Max-Age=%d%s" % (cookie, 2592000 if cookie else 0, sec))
        self.end_headers(); self.wfile.write(b)
    def jeton(self):
        for p in (self.headers.get("Cookie") or "").split(";"):
            if p.strip().startswith("sid="): return p.strip()[4:]
        return ""
    def session(self):
        t = self.jeton()
        if not t: return None
        r = sql("select u.* from sessions s join users u on u.id=s.uid where s.token=? and s.cree>?", (t, time.time() - 2592000)).fetchone()
        if not r: return None
        if len(r) > 13 and r[13]: return None  # compte bloqué par l'administrateur
        if len(r) > 12 and time.time() - (r[12] or 0) > 30: marquer_vu(r[0])  # présence : « en ligne » = actif dans les 5 dernières minutes
        return r
    def contexte_u(self, c, u):
        if u[1] == "enseignant":
            niv, prof = profil_prof(u, c); return niv, prof
        return u[6], None
    def flux_chat(self, c, u):
        niv, prof = self.contexte_u(c, u)
        code, ctx = preparer(c, u[0], niv, prof)
        if code: return self.envoyer(code, ctx)
        self.send_response(200)
        for k, v in (("Content-Type", "application/x-ndjson; charset=utf-8"), ("Cache-Control", "no-store"), ("X-Accel-Buffering", "no"), ("X-Content-Type-Options", "nosniff")): self.send_header(k, v)
        self.end_headers()
        def ecrire(o):
            self.wfile.write((json.dumps(o, ensure_ascii=False) + "\n").encode("utf8")); self.wfile.flush()
        brut, emis = "", 0
        t_dbg = time.time()
        net = lambda t: re.sub(r"\[\[\s*IMG\s*:[^\]]*\]\]", "", t)
        try:
            for morceau in flux_ia(ctx["messages"], modele_pour(ctx["mode"], ctx["effort"]), ctx["effort"], ctx["mode"] in LONGS):
                brut += morceau
                if os.environ.get("JETSON_DEBUG_USAGE") and len(brut) < 400: print("CHUNK %.1f %r" % (time.time() - t_dbg, morceau[:40]), flush=True)
                sure = zone_sure(brut)
                propre = net(brut[:sure])
                if len(propre) > emis: ecrire({"t": propre[emis:]}); emis = len(propre)
            texte, sources = terminer(brut, ctx)
            ecrire({"fin": True, "texte": texte, "sources": sources, "images": ctx.get("images", []), "videos": ctx.get("videos", []), "matiere_suggeree": ctx.get("mat_sug", "")})
        except (BrokenPipeError, ConnectionResetError):
            return
        except urllib.error.HTTPError as e:
            ecrire({"error": erreur_http(e)[1]["error"]})
        except Exception:
            ecrire({"error": "Tu n'as pas de connexion. Vérifie ta connexion internet, puis réessaie."})
    def _sauf(self, f):
        try: f()
        except (BrokenPipeError, ConnectionResetError, TimeoutError): pass
        except Exception:
            import traceback; traceback.print_exc()
            try: self.envoyer(500, {"error": "Une erreur est survenue. Réessaie dans un instant."})
            except Exception: pass

    def do_GET(self): self._sauf(self._get)

    def do_POST(self): self._sauf(self._post)

    def _get(self):
        p = self.path.split("?")[0]
        if p == "/whatsapp":
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if q.get("hub.mode", [""])[0] == "subscribe" and WA_VERIFY and q.get("hub.verify_token", [""])[0] == WA_VERIFY:
                return self.envoyer(200, q.get("hub.challenge", [""])[0].encode(), "text/plain")
            return self.envoyer(403, {"error": "refusé"})
        f = ICI / "jetson-ai.html"
        if p in ("/", "/jetson-ai.html") and f.exists(): self.envoyer(200, f.read_bytes(), "text/html; charset=utf-8")
        elif p == "/api/ping":
            u = self.session()
            self.envoyer(200, {"ok": True, "n": notifs_de(u, False)[0]}) if u else self.envoyer(401, {"error": "non connecté"})
        elif p == "/api/me":
            u = self.session()
            if u: self.envoyer(200, {"user": utilisateur(u)})
            else: self.envoyer(401, {"error": "non connecté"})
        elif p in ("/api/stats", "/api/revisions", "/api/defi", "/api/profil"):
            u = self.session()
            if not u: return self.envoyer(401, {"error": "non connecté"})
            if p == "/api/stats": self.envoyer(200, statistiques(u[0]))
            elif p == "/api/profil": self.envoyer(200, profil_complet(u))
            elif p == "/api/defi": self.envoyer(200, defi_du_jour(u[0], u[6]))
            else: self.envoyer(200, {"notions": [r[0] for r in sql("select titre from notions where uid=? and due<=? order by due limit 5", (u[0], time.strftime("%Y-%m-%d"))).fetchall()]})
        elif p in ("/fond.mp4", "/fond.jpg") or re.fullmatch(r"/nv-[a-z]{2,20}\.(mp4|jpg)", p) or re.fullmatch(r"/formation/[A-Za-z0-9-]{2,60}\.mp4", p):
            f = ICI / p[1:]
            if not f.exists(): return self.envoyer(404, {"error": "introuvable"})
            tot = f.stat().st_size; deb, fin, code = 0, tot - 1, 200
            m = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
            if m and (m.group(1) or m.group(2)):
                if m.group(1): deb = int(m.group(1)); fin = int(m.group(2)) if m.group(2) else tot - 1
                else: deb = max(0, tot - int(m.group(2)))
                fin = min(fin, tot - 1); code = 206
                if deb > fin: return self.envoyer(416, {"error": "plage invalide"})
            with open(f, "rb") as fh:
                fh.seek(deb); b = fh.read(fin - deb + 1)
            self.send_response(code); self.send_header("Content-Type", "video/mp4" if p.endswith("mp4") else "image/jpeg")
            self.send_header("Accept-Ranges", "bytes"); self.send_header("Content-Length", str(len(b))); self.send_header("Cache-Control", "public, max-age=86400")
            if code == 206: self.send_header("Content-Range", "bytes %d-%d/%d" % (deb, fin, tot))
            self.end_headers()
            try: self.wfile.write(b)
            except OSError: pass
        elif p.startswith("/api/img/"):
            if not self.session(): return self.envoyer(401, {"error": "non connecté"})
            num = p[9:]
            im = IMG_PAR_ID.get(int(num)) if num.isdigit() and int(num) < 100000 else None
            f = ICI / "images" / re.sub(r"[^A-Za-z0-9_.-]", "", im["fichier"]) if im else None
            if not f or not f.exists(): return self.envoyer(404, {"error": "introuvable"})
            b = f.read_bytes()
            self.send_response(200); self.send_header("Content-Type", "image/jpeg"); self.send_header("Content-Length", str(len(b)))
            self.send_header("X-Content-Type-Options", "nosniff"); self.send_header("Cache-Control", "private, max-age=86400"); self.end_headers(); self.wfile.write(b)
        elif p == "/api/devoirs":
            u = self.session()
            if not u: return self.envoyer(401, {"error": "non connecté"})
            self.envoyer(200, devoirs_de(u))
        elif re.fullmatch(r"/api/devoir/[0-9]{1,9}\.pdf", p):
            u = self.session()
            if not u: return self.envoyer(401, {"error": "Session expirée : reconnecte-toi."})
            x = pdf_devoir(u, int(p[12:-4]))
            if not x: return self.envoyer(404, {"error": "introuvable"})
            nom = re.sub(r"[^A-Za-z0-9._-]+", "-", x[0]).strip("-")[:60] or "devoir"
            self.send_response(200); self.send_header("Content-Type", "application/pdf"); self.send_header("Content-Length", str(len(x[1])))
            self.send_header("Content-Disposition", 'inline; filename="%s.pdf"' % nom); self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "private, max-age=3600"); self.end_headers(); self.wfile.write(x[1])
        elif p == "/api/annonces":
            u = self.session()
            if not u: return self.envoyer(401, {"error": "non connecté"})
            self.envoyer(200, annonces_de(u))
        elif p == "/api/cours":
            u = self.session()
            if not u: return self.envoyer(401, {"error": "non connecté"})
            self.envoyer(200, cours_en_cours(u))
        elif p in ("/api/classes", "/api/classe/bilan", "/api/classe/avancement", "/api/rattrapages") or p.startswith("/api/rattrapage/"):
            u = self.session()
            if not u: return self.envoyer(401, {"error": "non connecté"})
            cid = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).get("id", [""])[0]
            if p == "/api/classes":
                d = mes_classes(u)
                if u[1] == "enseignant": d["ecole"] = ecole_de(u)
                self.envoyer(200, d)
            elif p in ("/api/classe/bilan", "/api/classe/avancement"):
                r = classe_de(u, cid)
                if not r: return self.envoyer(404, {"error": "Classe introuvable."})
                self.envoyer(200, bilan_classe(r[0]) if p.endswith("bilan") else avancement_classe(r[0]))
            elif p == "/api/rattrapages":
                L = sql("select r.id,r.notion,r.cree,r.vu,c.nom from rattrapages r join classes c on c.id=r.cid where r.uid=? order by r.id desc limit 30", (u[0],)).fetchall()
                self.envoyer(200, {"liste": [{"id": x[0], "notion": x[1], "cree": x[2], "vu": x[3], "classe": x[4]} for x in L]})
            else:
                num = p.rsplit("/", 1)[1]
                r = sql("select id,notion,contenu from rattrapages where id=? and uid=?", (int(num), u[0])).fetchone() if num.isdigit() else None
                if not r: return self.envoyer(404, {"error": "introuvable"})
                sql("update rattrapages set vu=1 where id=?", (r[0],))
                self.envoyer(200, {"notion": r[1], "contenu": r[2]})
        elif p == ADMIN_PATH and (ICI / "admin.html").exists(): self.envoyer(200, (ICI / "admin.html").read_bytes(), "text/html; charset=utf-8")
        elif p == "/manifest.webmanifest": self.envoyer(200, json.dumps(MANIFEST).encode(), "application/manifest+json")
        elif p == "/sw.js": self.envoyer(200, SW.encode(), "application/javascript; charset=utf-8")
        elif p == "/logo-anime-texte.svg" and (ICI / "logo-anime-texte.svg").exists(): self.envoyer(200, (ICI / "logo-anime-texte.svg").read_bytes(), "image/svg+xml")
        elif p == "/logo-anime-splash.svg" and (ICI / "logo-anime-splash.svg").exists(): self.envoyer(200, (ICI / "logo-anime-splash.svg").read_bytes(), "image/svg+xml")
        elif p == "/logo-anime.svg" and (ICI / "logo-anime.svg").exists(): self.envoyer(200, (ICI / "logo-anime.svg").read_bytes(), "image/svg+xml")
        elif p in ("/icon-192.png", "/icon-512.png") and (ICI / p[1:]).exists(): self.envoyer(200, (ICI / p[1:]).read_bytes(), "image/png")
        elif p == "/api/videos":
            u = self.session()
            if not u: return self.envoyer(401, {"error": "non connecté"})
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            mat, niv, txt = [q.get(k, [""])[0][:80] for k in ("matiere", "niveau", "q")]
            L = [v for v in VIDEOS if (not mat or fold(mat) == fold(v["matiere"])) and (not niv or fold(niv) == fold(v["niveau"]))]
            if txt: L = videos_pour(txt, niv, mat, 20) or [v for v in L if fold(txt) in fold(v["lecon"] + v["titre"])]
            self.envoyer(200, {"videos": L[:60], "matieres": sorted({v["matiere"] for v in VIDEOS})})
        elif p == "/api/notifs":
            u = self.session()
            if not u: return self.envoyer(401, {"error": "non connecté"})
            n, L = notifs_de(u); self.envoyer(200, {"n": n, "liste": L})
        elif p == "/api/push/cle":
            if not self.session(): return self.envoyer(401, {"error": "non connecté"})
            self.envoyer(200, {"actif": bool(PUSH_OK and VAPID_PUB), "cle": VAPID_PUB})
        elif p in ("/api/parent/enfants", "/api/parent/resume", "/api/eleve/demandes"):
            u = self.session()
            if not u: return self.envoyer(401, {"error": "non connecté"})
            if p == "/api/eleve/demandes":
                if u[1] != "eleve": return self.envoyer(403, {"error": "Réservé aux élèves."})
                return self.envoyer(200, demandes_de(u))
            if u[1] != "parent": return self.envoyer(403, {"error": "Réservé aux parents."})
            if p == "/api/parent/enfants": return self.envoyer(200, enfants_de(u))
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            code, rep = resume_enfant(u, ent(q.get("id", [""])[0])); self.envoyer(code, rep)
        elif p in ("/api/prof/docs", "/api/prof/doc"):
            u = self.session()
            if not u: return self.envoyer(401, {"error": "non connecté"})
            code, rep = docs_prof(u, "liste" if p == "/api/prof/docs" else "lire", None, urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)); self.envoyer(code, rep)
        elif p in ("/api/prof/profil", "/api/prof/rdv", "/api/profs", "/api/mes-rdv"):
            u = self.session()
            if not u: return self.envoyer(401, {"error": "non connecté"})
            if p in ("/api/prof/profil", "/api/prof/rdv"):
                if u[1] != "enseignant": return self.envoyer(403, {"error": "Réservé aux enseignants."})
                return self.envoyer(200, profil_cours(u) if p == "/api/prof/profil" else rdv_du_prof(u))
            if u[1] == "enseignant": return self.envoyer(403, {"error": "Réservé aux élèves, parents et visiteurs."})
            if p == "/api/profs": return self.envoyer(200, liste_profs(urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)))
            self.envoyer(200, mes_rdv(u))
        elif p in ("/api/exposes", "/api/images") or p.startswith("/api/expose/"):
            u = self.session()
            if not u: return self.envoyer(401, {"error": "non connecté"})
            if p == "/api/exposes":
                self.envoyer(200, {"exposes": [{"id": r[0], "titre": r[1], "maj": r[2]} for r in sql("select id, titre, maj from exposes where uid=? order by maj desc, id desc limit 50", (u[0],)).fetchall()]})
            elif p == "/api/images":
                q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                self.envoyer(200, {"images": chercher_images_libre(q.get("q", [""])[0][:120], q.get("niveau", [""])[0][:10], q.get("matiere", [""])[0][:40])})
            else:
                num = p[12:]
                r = sql("select id, titre, data from exposes where id=? and uid=?", (int(num) if num.isdigit() else -1, u[0])).fetchone()
                if not r: return self.envoyer(404, {"error": "introuvable"})
                try: d = json.loads(r[2])
                except Exception: d = {}
                self.envoyer(200, {"id": r[0], "titre": r[1], "data": d})
        elif p == "/health": self.envoyer(200, {"ok": True})
        else: self.envoyer(404, {"error": "introuvable"})
    def _post(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n > 6000000: self.close_connection = True; return self.envoyer(413, {"error": "Message trop long."})
            brut = self.rfile.read(n)
        except Exception:
            return self.envoyer(400, {"error": "Requête invalide."})
        p = self.path
        if p == "/whatsapp": return self.envoyer(wa_webhook(brut, self.headers.get("X-Hub-Signature-256")), {"ok": True})
        try: c = json.loads(brut.decode("utf8"))
        except Exception: return self.envoyer(400, {"error": "Requête invalide."})
        if not isinstance(c, dict): return self.envoyer(400, {"error": "Requête invalide."})
        if isinstance(c, dict): c.pop("_p", None)
        if p == "/api/register": code, rep = inscrire(c, self.ip()); self.envoyer(code, rep)
        elif p == "/api/login":
            code, rep, tok = connecter(c, self.ip()); self.envoyer(code, rep, cookie=tok)
        elif p == "/api/logout":
            t = self.jeton()
            if t: sql("delete from sessions where token=?", (t,))
            self.envoyer(200, {"ok": True}, cookie="")
        elif p == "/api/carte":
            u = self.session()
            if not u: return self.envoyer(401, {"error": "Session expirée : reconnecte-toi."})
            if not CLE: return self.envoyer(503, {"error": "La clé API n'est pas configurée."})
            sujet = str(c.get("sujet", "")).strip()
            if len(sujet) < 3: return self.envoyer(400, {"error": "Écris le sujet de la carte (au moins 3 lettres)."})
            try: self.envoyer(200, {"carte": carte_mentale(sujet, u[6])})
            except urllib.error.HTTPError as e: self.envoyer(502, {"error": "Erreur %s (%s)." % (FOURNISSEUR, e.code)})
            except Exception: self.envoyer(502, {"error": "Je n'ai pas réussi à construire la carte. Réessaie avec un autre sujet."})
        elif p == "/api/signaler":
            u = self.session()
            if not u: return self.envoyer(401, {"error": "Session expirée : reconnecte-toi."})
            q, r = str(c.get("question", ""))[:1500], str(c.get("reponse", ""))[:6000]
            if not r.strip(): return self.envoyer(400, {"error": "Rien à signaler."})
            if trop_de_tentatives(self.ip(), "signaler", 30, 3600): return self.envoyer(429, {"error": "Trop de signalements, réessaie plus tard."})
            sql("insert into signalements(uid,mode,matiere,niveau,question,reponse) values(?,?,?,?,?,?)", (u[0], str(c.get("mode", ""))[:20], str(c.get("matiere", ""))[:40], u[6] or "", q, r))
            self.envoyer(200, {"ok": True})
        elif p in ("/api/classe/creer", "/api/classe/rejoindre", "/api/classe/quitter", "/api/classe/supprimer", "/api/classe/retirer", "/api/classe/avancement", "/api/classe/rattrapage", "/api/profil/ecole"):
            u = self.session()
            if not u: return self.envoyer(401, {"error": "Session expirée : reconnecte-toi."})
            if p == "/api/classe/creer": code, rep = creer_classe(u, c); self.envoyer(code, rep)
            elif p == "/api/classe/rejoindre": code, rep = rejoindre(u, c, self.ip()); self.envoyer(code, rep)
            elif p == "/api/classe/quitter":
                sql("delete from classe_eleves where cid=? and uid=?", (ent(c.get("cid")), u[0])); self.envoyer(200, {"ok": True})
            elif p == "/api/classe/avancement": code, rep = maj_avancement(u, c); self.envoyer(code, rep)
            elif p == "/api/classe/rattrapage": code, rep = preparer_rattrapage(u, c, self.ip()); self.envoyer(code, rep)
            elif p == "/api/profil/ecole":
                if u[1] != "enseignant": return self.envoyer(403, {"error": "Réservé aux enseignants."})
                try: d = json.loads(u[7] or "{}")
                except Exception: d = {}
                d["ecole"] = str(c.get("ecole", "")).strip()[:80]
                sql("update users set data=? where id=?", (json.dumps(d, ensure_ascii=False), u[0])); self.envoyer(200, {"ok": True, "ecole": d["ecole"]})
            else:
                r = classe_de(u, c.get("cid"))
                if not r: return self.envoyer(404, {"error": "Classe introuvable."})
                if p == "/api/classe/supprimer":
                    sql("delete from presence_cours where did in (select id from cours_direct where cid=?)", (r[0],))
                    for d in sql("select id from devoirs where cid=?", (r[0],)).fetchall():
                        try: (DATA / "devoirs" / ("%d.pdf" % d[0])).unlink()
                        except Exception: pass
                    for t in ("classe_eleves", "rattrapages", "avancement", "cours_direct", "annonces", "devoirs"): sql("delete from %s where cid=?" % t, (r[0],))
                    sql("delete from classes where id=?", (r[0],))
                else:
                    sql("delete from classe_eleves where cid=? and uid=?", (r[0], ent(c.get("uid"))))
                self.envoyer(200, {"ok": True})
        elif p == "/api/notifs/lu":
            u = self.session()
            if not u: return self.envoyer(401, {"error": "Session expirée : reconnecte-toi."})
            sql("update users set notif_vu=? where id=?", (time.time(), u[0])); self.envoyer(200, {"ok": True})
        elif p in ("/api/push/abonner", "/api/push/retirer"):
            u = self.session()
            if not u: return self.envoyer(401, {"error": "Session expirée : reconnecte-toi."})
            if p == "/api/push/retirer": sql("delete from push_abos where endpoint=? and uid=?", (str(c.get("endpoint", ""))[:600], u[0])); return self.envoyer(200, {"ok": True})
            code, rep = push_abonner(u, c); return self.envoyer(code, rep)
        elif p in ("/api/devoir/creer", "/api/devoir/supprimer"):
            u = self.session()
            if not u: return self.envoyer(401, {"error": "Session expirée : reconnecte-toi."})
            if u[1] != "enseignant": return self.envoyer(403, {"error": "Réservé aux enseignants."})
            if p == "/api/devoir/creer": code, rep = creer_devoir(u, c)
            else: code, rep = supprimer_devoir(u, ent(c.get("id")))
            self.envoyer(code, rep)
        elif p in ("/api/annonce/creer", "/api/annonce/supprimer", "/api/cours/rejoint"):
            u = self.session()
            if not u: return self.envoyer(401, {"error": "Session expirée : reconnecte-toi."})
            if p == "/api/cours/rejoint": code, rep = rejoint_cours(u, c); return self.envoyer(code, rep)
            if u[1] != "enseignant": return self.envoyer(403, {"error": "Réservé aux enseignants."})
            if p == "/api/annonce/creer": code, rep = creer_annonce(u, c); return self.envoyer(code, rep)
            sql("delete from annonces where id=? and cid in (select id from classes where prof=?)", (ent(c.get("id")), u[0])); self.envoyer(200, {"ok": True})
        elif p in ("/api/cours/lancer", "/api/cours/terminer"):
            u = self.session()
            if not u: return self.envoyer(401, {"error": "Session expirée : reconnecte-toi."})
            if u[1] != "enseignant": return self.envoyer(403, {"error": "Réservé aux enseignants."})
            code, rep = lancer_cours(u, c) if p.endswith("lancer") else terminer_cours(u, c); self.envoyer(code, rep)
        elif p in ("/api/expose/save", "/api/expose/supprimer", "/api/expose/ia"):
            u = self.session()
            if not u: return self.envoyer(401, {"error": "Session expirée : reconnecte-toi."})
            if u[1] not in ("visiteur", "eleve"): return self.envoyer(403, {"error": "L'atelier d'exposé est réservé aux élèves et aux visiteurs."})
            if p == "/api/expose/ia":
                code, rep = expose_ia(c, u); return self.envoyer(code, rep)
            eid = ent(c.get("id"))
            if p == "/api/expose/supprimer":
                sql("delete from exposes where id=? and uid=?", (eid, u[0])); return self.envoyer(200, {"ok": True})
            d = nettoyer_expose(c.get("data")); titre = (_txt(c.get("titre"), 120).strip() or d["theme"][:120] or "Exposé sans titre")
            blob = json.dumps(d, ensure_ascii=False)
            if len(blob) > 5000000: return self.envoyer(413, {"error": "L'exposé est trop lourd : retire quelques images importées."})
            if eid and sql("select 1 from exposes where id=? and uid=?", (eid, u[0])).fetchone():
                sql("update exposes set titre=?, data=?, maj=current_timestamp where id=? and uid=?", (titre, blob, eid, u[0]))
            else:
                if sql("select count(*) from exposes where uid=?", (u[0],)).fetchone()[0] >= 50: return self.envoyer(400, {"error": "Tu as déjà 50 exposés : supprime-en un."})
                eid = sql("insert into exposes(uid, titre, data) values(?,?,?)", (u[0], titre, blob)).lastrowid
            self.envoyer(200, {"ok": True, "id": eid, "titre": titre})
        elif p == "/api/admin/api": code, rep = admin_api(c, self.ip()); self.envoyer(code, rep)
        elif p == "/api/admin/stats": code, rep = stats_admin(c, self.ip()); self.envoyer(code, rep)
        elif p == "/api/admin/codes-prof": code, rep = codes_prof_admin(c, self.ip()); self.envoyer(code, rep)
        elif p == "/api/admin/reinit": code, rep = reinit_pin(c, self.ip()); self.envoyer(code, rep)
        elif p == "/api/changer-pin":
            u = self.session()
            if not u: return self.envoyer(401, {"error": "Session expirée : reconnecte-toi."})
            code, rep = changer_pin(u, c, self.ip()); self.envoyer(code, rep)
        elif p in ("/api/prof/doc/enregistrer", "/api/prof/doc/supprimer"):
            u = self.session()
            if not u: return self.envoyer(401, {"error": "Session expirée : reconnecte-toi."})
            code, rep = docs_prof(u, "enregistrer" if p.endswith("enregistrer") else "supprimer", c); self.envoyer(code, rep)
        elif p in ("/api/prof/profil", "/api/prof/repondre", "/api/rdv", "/api/rdv/annuler"):
            u = self.session()
            if not u: return self.envoyer(401, {"error": "Session expirée : reconnecte-toi."})
            if p in ("/api/prof/profil", "/api/prof/repondre"):
                if u[1] != "enseignant": return self.envoyer(403, {"error": "Réservé aux enseignants."})
                code, rep = enregistrer_profil_prof(u, c) if p == "/api/prof/profil" else repondre_rdv(u, c)
            else:
                if u[1] == "enseignant": return self.envoyer(403, {"error": "Réservé aux élèves, parents et visiteurs."})
                code, rep = demander_rdv(u, c, self.ip()) if p == "/api/rdv" else annuler_rdv(u, c)
            self.envoyer(code, rep)
        elif p in ("/api/parent/lier", "/api/parent/aide", "/api/parent/retirer", "/api/eleve/demande", "/api/eleve/invitation"):
            u = self.session()
            if not u: return self.envoyer(401, {"error": "Session expirée : reconnecte-toi."})
            if p in ("/api/eleve/demande", "/api/eleve/invitation"):
                if u[1] != "eleve": return self.envoyer(403, {"error": "Réservé aux élèves."})
                code, rep = repondre_demande(u, c) if p == "/api/eleve/demande" else creer_invitation(u); return self.envoyer(code, rep)
            if u[1] != "parent": return self.envoyer(403, {"error": "Réservé aux parents."})
            if p == "/api/parent/lier": code, rep = lier_enfant(u, c, self.ip())
            elif p == "/api/parent/aide": code, rep = aide_parent(u, c)
            else:
                sql("delete from liens where parent=? and enfant=?", (u[0], ent(c.get("enfant")))); code, rep = 200, {"ok": True}
            self.envoyer(code, rep)
        elif p == "/api/chat":
            u = self.session()
            if not u: return self.envoyer(401, {"error": "Session expirée : reconnecte-toi."})
            # anti-abus (pas une limite journalière) : un humain ne pose pas 20 questions par minute ; protège ta facture API
            if trop_de_tentatives(str(u[0]), "chat-u", 20, 60) or trop_de_tentatives(self.ip(), "chat-ip", 200, 60): jrn(self.ip(), "chat-trop-rapide"); return self.envoyer(429, {"error": "Tu vas trop vite. Attends quelques secondes puis réessaie."})
            if c.get("stream"): return self.flux_chat(c, u)
            niv, prof = self.contexte_u(c, u)
            code, rep = repondre(c, u[0], niv, prof); self.envoyer(code, rep)
        else: self.envoyer(404, {"error": "introuvable"})

if __name__ == "__main__":
    print("Jetson AI : %d images de cours disponibles." % N_I)
    print("Jetson AI : %d extraits de cours chargés. IA : %s (modèle %s)." % (N, FOURNISSEUR, MODELE))
    if not CLE: print("ATTENTION : aucune clé API trouvée (cle-anthropic.txt ou cle-openai.txt).")
    heberge = "PORT" in os.environ
    hote = os.environ.get("HOST", "0.0.0.0" if heberge else "127.0.0.1")
    print("Jetson AI démarre sur le port %d." % PORT)
    try:
        serveur = ThreadingHTTPServer((hote, PORT), H)
        _t = threading.Timer(20, diffuser_nouveaute); _t.daemon = True; _t.start()
        threading.Thread(target=boucle_rappels, daemon=True).start()
    except OSError as e:
        sys.exit("Impossible d'ouvrir le port %d (%s). Ferme l'ancienne fenêtre noire de Jetson AI, ou relance l'ordinateur, puis réessaie." % (PORT, e))
    if not heberge:
        print("\n>>> Ouvre cette adresse dans ton navigateur : http://127.0.0.1:%d\n>>> Laisse cette fenêtre noire ouverte pendant que tu utilises Jetson AI.\n" % PORT)
        threading.Timer(1.0, lambda: webbrowser.open("http://127.0.0.1:%d" % PORT)).start()
    serveur.serve_forever()
