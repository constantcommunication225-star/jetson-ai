"""A46 – « Relancer » : élèves qui s'arrêtent + paiements qui n'arrivent pas (page /admin-relance).
Ajout séparé : ne modifie aucun fichier existant. Rien n'est envoyé automatiquement :
le bouton ouvre WhatsApp avec un message prêt, la personne qui administre envoie elle-même."""
import json, time, datetime, urllib.parse
E = None
TABLES = """create table if not exists edt_rl(uid integer primary key, t real);"""

def _tel(d):
    t = "".join(ch for ch in str((d or {}).get("tel") or "") if ch.isdigit())
    return t if len(t) == 10 else ""
def _wa(tel, msg):
    return "https://wa.me/225%s?text=%s" % (tel, urllib.parse.quote(msg)) if tel else ""
def _prenom(p, n): return ((p or n or "").strip().split(" ") or [""])[0][:30]

def eleves(jours):
    jours = max(3, min(60, int(jours or 7)))
    auj = datetime.date.today()
    der = dict(E.sql("select uid, max(jour) from activite group by uid").fetchall())
    ctt = dict(E.sql("select uid, t from edt_rl").fetchall())
    L = []
    for uid, pre, nom, etu, data, cree in E.sql("select id,prenoms,nom,etudes,data,cree from users where role='eleve' order by id").fetchall():
        j = der.get(uid) or str(cree or "")[:10]
        try: n = (auj - datetime.date.fromisoformat(j)).days
        except Exception: continue
        if n < jours: continue
        if time.time() - (ctt.get(uid) or 0) < 7 * 86400: continue
        try: d = json.loads(data or "{}")
        except Exception: d = {}
        tel = _tel(d); p = _prenom(pre, nom)
        msg = "Bonjour, ici Jetson AI. %s n'a pas révisé depuis %d jours. Quelques minutes par jour suffisent pour progresser. Il peut se reconnecter à Jetson AI quand il veut. Bon courage !" % (p, n)
        L.append({"id": uid, "nom": ((pre or "") + " " + (nom or "")).strip(), "classe": etu or "", "jours": n, "jamais": uid not in der, "tel": tel, "wa": _wa(tel, msg)})
    L.sort(key=lambda x: -x["jours"])
    return L[:200]

def paiements():
    L = []
    for pid, uid, t, op, fr, cr, tx, nom, pre, data in E.sql("select p.id,p.uid,p.t,p.operateur,p.montant,p.credits,p.txid,u.nom,u.prenoms,u.data from paiements p left join users u on u.id=p.uid where p.statut='attente' and p.t<? order by p.t", (time.time() - 1800,)).fetchall():
        try: d = json.loads(data or "{}")
        except Exception: d = {}
        tel = _tel(d)
        msg = "Bonjour, ici Jetson AI. Nous avons bien reçu ta demande de paiement de %d F. Nous la vérifions et tes crédits arrivent dès que c'est confirmé. Peux-tu nous envoyer la capture du message de paiement ? Merci !" % fr
        L.append({"id": pid, "nom": ((pre or "") + " " + (nom or "")).strip(), "operateur": op, "francs": fr, "credits": cr, "attente_min": int((time.time() - t) / 60), "tel": tel, "wa": _wa(tel, msg)})
    return L[:100]

def admin(c, ip):
    e = E.G["admin_auth"](c, ip)
    if e: return e
    op = c.get("op") or "etat"
    if op == "etat":
        return 200, {"eleves": eleves(c.get("jours")), "paiements": paiements()}
    if op == "marquer":
        try: uid = int(c.get("id"))
        except Exception: return 400, {"error": "Élève inconnu."}
        E.sql("insert or replace into edt_rl(uid,t) values(?,?)", (uid, time.time()))
        return 200, {"ok": True}
    return 400, {"error": "Action inconnue."}

PAGE = r"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Relancer – Jetson AI</title><style>
body{margin:0;background:#f3f7f4;color:#10231a;font:16px/1.5 system-ui,Arial,sans-serif}main{max-width:720px;margin:0 auto;padding:20px 16px 70px}h1{font-size:24px;margin:6px 0 14px}h2{font-size:18px;margin:0 0 8px}.b{background:#fff;border:1px solid #d3e2d9;border-radius:14px;padding:14px;margin:12px 0}
button,a.w{display:inline-block;min-height:44px;box-sizing:border-box;border:0;border-radius:12px;padding:10px 14px;font:600 15px/22px system-ui;background:#128048;color:#fff;cursor:pointer;margin:4px 6px 4px 0;text-decoration:none}button.s{background:#fff;color:#10231a;border:1px solid #9fb8aa}
input,select{min-height:44px;width:100%;box-sizing:border-box;border:1px solid #9fb8aa;border-radius:10px;padding:8px 12px;font:16px system-ui;margin:4px 0;background:#fff}label{display:block;font-weight:600;margin-top:8px}.m{color:#4a6256;font-size:14px}.rr{color:#b3261e;font-weight:600}.l{border-top:1px solid #dfe9e3;padding:8px 0}</style></head><body><main><p><a href="/admin">← Administration</a></p><h1>Relancer</h1><div id="z"><form class="b" id="f"><label>Ton code administrateur<input type="password" id="c" autocomplete="current-password" required></label><p><button>Ouvrir</button></p><p id="e" role="alert" class="rr"></p></form></div></main><script>
(function(){var C='',Z=document.getElementById('z'),J=7;
function E(s){var d=document.createElement('i');d.textContent=s==null?'':s;return d.innerHTML.replace(/"/g,'&quot;')}
function api(o){o.code=C;return fetch('/api/admin/relance',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)}).then(function(r){return r.json().then(function(j){return{ok:r.ok,j:j}})}).catch(function(){return{ok:false,j:{error:'Pas de connexion.'}}})}
function voir(){api({op:'etat',jours:J}).then(function(x){if(!x.ok){var e=document.getElementById('e');if(e)e.textContent=x.j.error;else Z.innerHTML='<p class="rr">'+E(x.j.error)+'</p>';return}dessiner(x.j)})}
function dessiner(d){var h='<div class="b"><h2>💰 Paiements qui n’arrivent pas</h2><p class="m">Demandes en attente depuis plus de 30 minutes. Pour valider, va dans la page des paiements de l’administration.</p>'+(d.paiements.length?d.paiements.map(function(p){return'<div class="l"><b>'+E(p.nom||'Inconnu')+'</b> · '+E(p.operateur)+' · '+p.francs+' F · '+p.credits+' crédits<div class="m">en attente depuis '+(p.attente_min>=120?Math.round(p.attente_min/60)+' h':p.attente_min+' min')+'</div>'+(p.wa?'<a class="w" target="_blank" rel="noopener" href="'+E(p.wa)+'">💬 Écrire sur WhatsApp</a>':'<span class="m">Pas de numéro.</span>')+'</div>'}).join(''):'<p>Aucun paiement en attente. 👍</p>')+'</div>'+
'<div class="b"><h2>📚 Élèves qui s’arrêtent</h2><label>Pas revenus depuis<select id="j">'+[3,7,14,30].map(function(n){return'<option value="'+n+'"'+(n===J?' selected':'')+'>'+n+' jours</option>'}).join('')+'</select></label>'+(d.eleves.length?'<p class="m">'+d.eleves.length+' élève'+(d.eleves.length>1?'s':'')+'. Écris au parent, puis appuie sur « Fait » : il disparaît de la liste pendant 7 jours.</p>'+d.eleves.map(function(p){return'<div class="l"><b>'+E(p.nom)+'</b> · '+E(p.classe)+'<div class="m">'+(p.jamais?'Inscrit, jamais revenu':'Dernière visite il y a '+p.jours+' jours')+'</div>'+(p.wa?'<a class="w" target="_blank" rel="noopener" href="'+E(p.wa)+'">💬 Écrire au parent</a>':'<span class="m">Pas de numéro du parent. </span>')+'<button class="s" data-m="'+p.id+'">Fait</button></div>'}).join(''):'<p>Personne à relancer. 👍</p>')+'</div>';
Z.innerHTML=h;document.getElementById('j').onchange=function(){J=+this.value;voir()};Z.querySelectorAll('[data-m]').forEach(function(b){b.onclick=function(){api({op:'marquer',id:+b.dataset.m}).then(voir)}})}
document.getElementById('f').onsubmit=function(ev){ev.preventDefault();C=document.getElementById('c').value;voir()}})();
</script></body></html>"""
