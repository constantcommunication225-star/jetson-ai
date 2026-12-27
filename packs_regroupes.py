# -*- coding: utf-8 -*-
"""Jetson AI – ajout A36 : packs FAMILLE, VILLE et RÉGION + prix et crédits réglables dans l'administration. Aucun appel à l'IA.
L'administratrice règle les lignes de prix (francs -> crédits), le poids de chaque niveau (Terminale et 3e en premier) et le plafond par élève.
Quand un pack est payé, elle le distribue depuis la page « Packs » : un aperçu montre ce que chaque niveau reçoit, puis elle confirme.
Les crédits vont directement sur le compte de chaque élève. Rien n'est modifié dans l'application d'origine."""
import json, threading, time
E = None
VER = threading.Lock()
TABLES = """create table if not exists edt_pk_meta(k text primary key, v text);
create table if not exists edt_pk_ops(id integer primary key autoincrement, type text, zone text, francs integer, credits integer, nb integer, reste integer, t real, detail text);"""
NIVEAUX = ["6e", "5e", "4e", "3e", "2nde", "1ère", "Terminale"]
DEFAUT = {"plafond": 60, "poids": {"6e": 1, "5e": 1, "4e": 1, "3e": 3, "2nde": 2, "1ère": 2, "Terminale": 3},
          "lignes": {"famille": [{"francs": 3000, "credits": 200}], "ville": [{"francs": 150000, "credits": 10000}], "region": [{"francs": 300000, "credits": 20000}]}}
TYPES = ("famille", "ville", "region")

def ent(x):
    try: return max(0, min(10**9, int(float(str(x).replace(" ", "")))))
    except Exception: return 0
def tarif():
    t = json.loads(json.dumps(DEFAUT))
    try:
        r = E.sql("select v from edt_pk_meta where k='tarif'").fetchone()
        if r:
            o = json.loads(r[0]); t["plafond"] = o.get("plafond", t["plafond"]); t["poids"].update(o.get("poids", {}))
            for k in TYPES:
                if isinstance(o.get("lignes", {}).get(k), list): t["lignes"][k] = o["lignes"][k]
    except Exception: pass
    return t
def nettoyer(o):
    t = {"plafond": max(1, min(5000, ent(o.get("plafond")) or 60)), "poids": {}, "lignes": {}}
    for n in NIVEAUX: t["poids"][n] = max(0, min(20, ent((o.get("poids") or {}).get(n))))
    if sum(t["poids"].values()) < 1: raise ValueError("Mets un poids sur au moins un niveau.")
    for k in TYPES:
        L = []
        for x in ((o.get("lignes") or {}).get(k) or [])[:12]:
            f, c = ent(x.get("francs")), ent(x.get("credits"))
            if f > 0 and c > 0: L.append({"francs": f, "credits": c})
        if not L: raise ValueError("Mets au moins une ligne de prix pour « %s »." % k)
        t["lignes"][k] = sorted(L, key=lambda x: x["francs"])
    return t
def niveau_clair(n):
    s = (n or "").lower().replace("è", "e").replace("é", "e").strip()
    if s.startswith("term"): return "Terminale"
    if s.startswith("2"): return "2nde"
    if s.startswith("1"): return "1ère"
    for k in ("3e", "4e", "5e", "6e"):
        if s.startswith(k[0]): return k
    return ""
def partager(C, items, plafond=None):
    """items = [(uid, poids)]. Chacun reçoit C x son poids / somme des poids, sans dépasser le plafond ; ce qui dépasse est redonné aux autres. Retourne ({uid: crédits}, reste)."""
    res = {u: 0 for u, w in items}; act = [(u, w) for u, w in items if w > 0]; reste = C
    while act and reste > 0:
        tot = sum(w for u, w in act); plein = [(u, w) for u, w in act if plafond is not None and res[u] + reste * w / tot >= plafond]
        if not plein: break
        for u, w in plein: reste -= plafond - res[u]; res[u] = plafond
        act = [x for x in act if x not in plein]
    if act and reste > 0:
        tot = sum(w for u, w in act); fl = {u: int(reste * w // tot) for u, w in act}; frac = sorted(act, key=lambda x: -((reste * x[1] / tot) - fl[x[0]]))
        left = reste - sum(fl.values())
        for u, w in act: res[u] += fl[u]
        for u, w in frac:
            if left <= 0: break
            if plafond is None or res[u] < plafond: res[u] += 1; left -= 1
        reste = left
    else: reste = max(0, reste)
    return res, reste
def destinataires(c):
    """(liste [(uid, niveau, poids)], libellé de la zone, plafond) ; None si la zone est invalide."""
    T = tarif(); ty = c.get("type"); P = T["poids"]
    if ty == "famille":
        pid = ent(c.get("parent")); p = E.sql("select id,prenoms,nom from users where id=? and role='parent'", (pid,)).fetchone()
        if not p: return None
        L = [(u, niveau_clair(n), None) for u, n in E.sql("select u.id,u.etudes from liens l join users u on u.id=l.enfant where l.parent=? and l.statut='accepte' and coalesce(u.bloque,0)=0", (pid,)).fetchall()]
        L = [(u, n, max(1, P.get(n, 1))) for u, n, _ in L] or [(pid, "Parent", 1)]
        return L, "Famille de %s" % E.prenom(p[1], p[2]), None
    reg = str(c.get("region", ""))[:80]; vil = str(c.get("ville", ""))[:80]
    if not reg or (ty == "ville" and not vil): return None
    q = "select u.id,u.etudes from edt_annu_eleve c join edt_annu a on a.id=c.ecole join users u on u.id=c.uid where c.statut='ok' and a.region=? and u.role='eleve' and coalesce(u.bloque,0)=0"; a = [reg]
    if ty == "ville": q += " and a.ville=?"; a.append(vil)
    L = []
    for u, n in E.sql(q, a).fetchall():
        k = niveau_clair(n); L.append((u, k, P.get(k, 1)))
    return L, (vil + ", " + reg) if ty == "ville" else reg, T["plafond"]
def calcul(c):
    ty = c.get("type")
    if ty not in TYPES: return None, "Choisis le type de pack."
    T = tarif(); cr = ent(c.get("credits"))
    if not cr:
        try: cr = T["lignes"][ty][ent(c.get("ligne"))]["credits"]
        except Exception: return None, "Choisis une ligne de prix."
    d = destinataires(c)
    if not d: return None, "Choisis la zone (région, ville ou parent)."
    L, zone, plaf = d
    if not L: return None, "Aucun élève de cette zone n'a encore choisi son école."
    res, reste = partager(cr, [(u, w) for u, n, w in L], plaf)
    par = {}
    for u, n, w in L:
        x = par.setdefault(n or "Autre", {"niveau": n or "Autre", "nb": 0, "total": 0, "mini": 10**9, "maxi": 0, "poids": w}); v = res[u]
        x["nb"] += 1; x["total"] += v; x["mini"] = min(x["mini"], v); x["maxi"] = max(x["maxi"], v)
    ordre = {n: i for i, n in enumerate(reversed(NIVEAUX))}
    tab = sorted(par.values(), key=lambda x: ordre.get(x["niveau"], 99))
    return {"credits": cr, "zone": zone, "nb": len(L), "reste": reste, "niveaux": tab, "plafond": plaf, "res": res}, ""
def appliquer(c, ip):
    r, err = calcul(c)
    if not r: return 400, {"error": err}
    ty = c["type"]; fr = ent(c.get("francs"))
    k = "%s|%s|%s" % (ty, r["zone"], r["credits"])
    with VER:      # deux clics en même temps ne distribuent pas deux fois
        if E.sql("select 1 from edt_pk_ops where zone=? and type=? and credits=? and t>?", (r["zone"], ty, r["credits"], time.time() - 120)).fetchone():
            return 409, {"error": "Ce pack vient d'être distribué. Attends 2 minutes si tu veux vraiment recommencer."}
        E.sql("insert into edt_pk_ops(type,zone,francs,credits,nb,reste,t,detail) values(?,?,?,?,?,?,?,?)", (ty, r["zone"], fr, r["credits"], r["nb"], r["reste"], time.time(), json.dumps(r["niveaux"], ensure_ascii=False)))
    nom = {"famille": "pack famille", "ville": "pack ville", "region": "pack région"}[ty]
    for uid, n in r["res"].items():
        if n > 0:
            E.G["credits_ajouter"](uid, n, nom)
            E.G["notifier"]([uid], "🎁 Tu as reçu %d crédit%s" % (n, "s" if n > 1 else ""), "Grâce au %s (%s)." % (nom, r["zone"]), "/#chat", "info")
    E.G["_log_admin"](ip, "pack_" + ty, r["zone"], "%d crédits, %d élèves" % (r["credits"], r["nb"]))
    donne = r["credits"] - r["reste"]
    return 200, {"ok": True, "message": "✅ %d crédits distribués à %d personne%s (%s)." % (donne, r["nb"], "s" if r["nb"] > 1 else "", r["zone"]) + (" Il reste %d crédits non distribués." % r["reste"] if r["reste"] else "")}
def admin(c, ip):
    e = E.G["admin_auth"](c, ip)
    if e: return e
    op = c.get("op") or "etat"
    if op == "etat":
        Z = {}
        for reg, vil, n in E.sql("select a.region,a.ville,count(*) from edt_annu_eleve c join edt_annu a on a.id=c.ecole where c.statut='ok' group by a.region,a.ville").fetchall(): Z.setdefault(reg, []).append([vil, n])
        H = [{"type": t, "zone": z, "francs": f, "credits": cr, "nb": nb, "reste": rs, "t": tt} for t, z, f, cr, nb, rs, tt in E.sql("select type,zone,francs,credits,nb,reste,t from edt_pk_ops order by id desc limit 30").fetchall()]
        return 200, {"tarif": tarif(), "niveaux": NIVEAUX, "zones": {k: sorted(v) for k, v in sorted(Z.items())}, "historique": H}
    if op == "tarif":
        try: t = nettoyer(c.get("tarif") or {})
        except ValueError as x: return 400, {"error": str(x)}
        E.sql("insert or replace into edt_pk_meta(k,v) values('tarif',?)", (json.dumps(t),)); E.G["_log_admin"](ip, "packs_tarif", "", "prix et poids enregistrés")
        return 200, {"ok": True, "message": "Prix et poids enregistrés.", "tarif": t}
    if op == "chercher":
        q = "%" + str(c.get("q", ""))[:40].strip() + "%"
        return 200, {"parents": [{"id": i, "nom": E.prenom(p, n), "enfants": E.sql("select count(*) from liens where parent=? and statut='accepte'", (i,)).fetchone()[0]} for i, p, n in E.sql("select id,prenoms,nom from users where role='parent' and (nom like ? or prenoms like ?) order by prenoms limit 10", (q, q)).fetchall()]}
    if op == "apercu":
        r, err = calcul(c)
        if not r: return 400, {"error": err}
        r.pop("res"); return 200, r
    if op == "appliquer":
        return appliquer(c, ip)
    return 400, {"error": "Action inconnue."}
def lien_admin(g): pass
PAGE = r"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Packs – Jetson AI</title><style>
body{margin:0;background:#f3f7f4;color:#10231a;font:16px/1.5 system-ui,Arial,sans-serif}main{max-width:720px;margin:0 auto;padding:20px 16px 70px}h1{font-size:24px;margin:6px 0 14px}h2{font-size:18px;margin:0 0 8px}.b{background:#fff;border:1px solid #d3e2d9;border-radius:14px;padding:14px;margin:12px 0}
button{display:inline-block;min-height:44px;box-sizing:border-box;border:0;border-radius:12px;padding:10px 14px;font:600 15px/22px system-ui;background:#128048;color:#fff;cursor:pointer;margin:4px 6px 4px 0}button.s{background:#fff;color:#10231a;border:1px solid #9fb8aa}button.r{background:#b3261e}
input,select{min-height:44px;width:100%;box-sizing:border-box;border:1px solid #9fb8aa;border-radius:10px;padding:8px 12px;font:16px system-ui;margin:4px 0;background:#fff}label{display:block;font-weight:600;margin-top:8px}.m{color:#4a6256;font-size:14px}.rr{color:#b3261e;font-weight:600}.g{display:grid;grid-template-columns:1fr 1fr;gap:8px}
table{width:100%;border-collapse:collapse;font-size:15px}td,th{border-top:1px solid #dfe9e3;padding:6px 4px;text-align:left}</style></head><body><main><p><a href="/admin">← Administration</a></p><h1>Packs et prix</h1><div id="z"><form class="b" id="f"><label>Ton code administrateur<input type="password" id="c" autocomplete="current-password" required></label><p><button>Ouvrir</button></p><p id="e" role="alert" class="rr"></p></form></div></main><script>
(function(){var C='',Z=document.getElementById('z'),S={},msg='',err='';
function E(s){var d=document.createElement('i');d.textContent=s==null?'':s;return d.innerHTML.replace(/"/g,'&quot;')}
function api(o){o.code=C;return fetch('/api/admin/packs',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)}).then(function(r){return r.json().then(function(j){return{ok:r.ok,j:j}})}).catch(function(){return{ok:false,j:{error:'Pas de connexion.'}}})}
function F(n){return String(n).replace(/\B(?=(\d{3})+(?!\d))/g,' ')}
var TN={famille:'Famille',ville:'Ville',region:'Région'};
function top(){var h=(msg?'<p role="status"><b>'+E(msg)+'</b></p>':'')+(err?'<p role="alert" class="rr">'+E(err)+'</p>':'');msg='';err='';return h}
function etat(){return api({op:'etat'}).then(function(x){if(x.ok){S.e=x.j;S.v=S.v||'home'}else err=x.j.error;dessiner()})}
function dessiner(){var e=S.e,h='';if(!e){Z.innerHTML=top();return}
if(S.v==='home'){h+=top()+'<div class="b"><h2>Distribuer un pack payé</h2><p class="m">Famille, ville ou région : tu vois ce que chaque niveau reçoit avant de confirmer.</p><button data-a="dist">Distribuer un pack</button></div><div class="b"><h2>Prix et crédits</h2><p class="m">Plafond '+e.tarif.plafond+' crédits par élève.</p><button data-a="tarif">Régler les prix</button></div>'+
'<div class="b"><h2>Déjà distribués</h2>'+(e.historique.length?e.historique.map(function(x){return'<div class="m">'+new Date(x.t*1000).toLocaleDateString('fr-FR')+' · '+TN[x.type]+' · '+E(x.zone)+' · '+F(x.credits)+' crédits · '+x.nb+' pers.</div>'}).join(''):'<p class="m">Rien pour le moment.</p>')+'</div>'}
else if(S.v==='tarif'){var t=S.t;h+=top()+'<p><button class="s" data-a="home">← Retour</button></p><div class="b"><h2>Chaque niveau reçoit</h2><p class="m">Plus le poids est grand, plus le niveau reçoit de crédits.</p><div class="g">'+e.niveaux.slice().reverse().map(function(n){return'<label>'+E(n)+'<input inputmode="numeric" data-p="'+E(n)+'" value="'+t.poids[n]+'"></label>'}).join('')+'</div><label>Maximum par élève<input inputmode="numeric" id="pl" value="'+t.plafond+'"></label></div>'+
Object.keys(TN).map(function(k){return'<div class="b"><h2>Pack '+TN[k].toLowerCase()+'</h2><p class="m">Prix en francs, et nombre de crédits donnés pour ce prix.</p>'+t.lignes[k].map(function(l,i){return'<div class="g"><label>Francs<input inputmode="numeric" data-k="'+k+'" data-i="'+i+'" data-f="francs" value="'+l.francs+'"></label><label>Crédits<input inputmode="numeric" data-k="'+k+'" data-i="'+i+'" data-f="credits" value="'+l.credits+'"></label></div>'+(l.francs>0?'<div class="m">'+(l.credits?(l.francs/l.credits).toFixed(1):'–')+' F par crédit</div>':'')+(t.lignes[k].length>1?'<button class="s" data-a="suppr" data-k="'+k+'" data-i="'+i+'">Retirer cette ligne</button>':'')}).join('')+'<p><button class="s" data-a="ajl" data-k="'+k+'">+ Ajouter une ligne</button></p></div>'}).join('')+'<button data-a="sauver">Enregistrer</button>'}
else if(S.v==='dist'){var d=S.d;h+=top()+'<p><button class="s" data-a="home">← Retour</button></p><div class="b"><h2>Quel pack ?</h2><label>Type<select id="dt"><option value="">— Choisis —</option>'+Object.keys(TN).map(function(k){return'<option value="'+k+'"'+(d.type===k?' selected':'')+'>Pack '+TN[k].toLowerCase()+'</option>'}).join('')+'</select></label>'+
(d.type?'<label>Prix payé<select id="dl">'+e.tarif.lignes[d.type].map(function(l,i){return'<option value="'+i+'"'+(+d.ligne===i?' selected':'')+'>'+F(l.francs)+' F → '+F(l.credits)+' crédits</option>'}).join('')+'</select></label>':'')+
(d.type==='famille'?'<label>Cherche le parent<input id="dq" value="'+E(d.q||'')+'" placeholder="Prénom ou nom"></label><button class="s" data-a="chercher">Chercher</button>'+(d.parents?d.parents.map(function(p){return'<div><button class="s" data-a="parent" data-v="'+p.id+'">'+E(p.nom)+' ('+p.enfants+' enfant'+(p.enfants>1?'s':'')+')</button></div>'}).join('')+(d.parents.length?'':'<p class="m">Aucun parent trouvé.</p>'):'')+(d.parent?'<p class="n">✔ Parent choisi : '+E(d.pn)+'</p>':''):'')+
(d.type==='ville'||d.type==='region'?'<label>Région<select id="dr"><option value="">— Choisis —</option>'+Object.keys(e.zones).map(function(r){return'<option'+(d.region===r?' selected':'')+'>'+E(r)+'</option>'}).join('')+'</select></label>':'')+
(d.type==='ville'&&d.region?'<label>Ville<select id="dv"><option value="">— Choisis —</option>'+(e.zones[d.region]||[]).map(function(v){return'<option value="'+E(v[0])+'"'+(d.ville===v[0]?' selected':'')+'>'+E(v[0])+' ('+v[1]+' élèves)</option>'}).join('')+'</select></label>':'')+
'<p><button data-a="apercu">Voir le partage</button></p></div>'+(d.ap?apercu(d.ap):'')}
Z.innerHTML=h;lier()}
function apercu(a){return'<div class="b"><h2>'+E(a.zone)+'</h2><p>'+F(a.credits)+' crédits pour '+a.nb+' personne'+(a.nb>1?'s':'')+'.</p><table><tr><th>Niveau</th><th>Élèves</th><th>Chacun</th><th>Total</th></tr>'+a.niveaux.map(function(n){return'<tr><td>'+E(n.niveau)+'</td><td>'+n.nb+'</td><td>'+(n.mini===n.maxi?n.maxi:n.mini+' à '+n.maxi)+'</td><td>'+F(n.total)+'</td></tr>'}).join('')+'</table>'+(a.reste?'<p class="m">'+F(a.reste)+' crédits ne sont pas distribués (le maximum par élève est atteint).</p>':'')+'<p><button id="ok" data-a="go">Confirmer et distribuer</button></p></div>'}
function lier(){Z.querySelectorAll('[data-a]').forEach(function(b){b.onclick=function(){agir(b.dataset.a,b.dataset)}});
var dt=document.getElementById('dt');if(dt)dt.onchange=function(){S.d={type:dt.value,ligne:0};dessiner()};
['dl','dr','dv'].forEach(function(i){var x=document.getElementById(i);if(x)x.onchange=function(){lire();if(i==='dr')S.d.ville='';S.d.ap=null;dessiner()}})}
function lire(){var d=S.d,g=function(i){var x=document.getElementById(i);return x?x.value:null};if(g('dl')!=null)d.ligne=+g('dl');if(g('dr')!=null)d.region=g('dr');if(g('dv')!=null)d.ville=g('dv');if(g('dq')!=null)d.q=g('dq')}
function lecture(){var t=JSON.parse(JSON.stringify(S.t));Z.querySelectorAll('[data-p]').forEach(function(i){t.poids[i.dataset.p]=+i.value||0});t.plafond=+document.getElementById('pl').value||0;Z.querySelectorAll('[data-k]').forEach(function(i){if(i.dataset.f)t.lignes[i.dataset.k][+i.dataset.i][i.dataset.f]=+String(i.value).replace(/\s/g,'')||0});return t}
function agir(a,v){if(a==='home'){S.v='home';etat()}
else if(a==='tarif'){S.t=JSON.parse(JSON.stringify(S.e.tarif));S.v='tarif';dessiner()}
else if(a==='dist'){S.d={type:'',ligne:0};S.v='dist';dessiner()}
else if(a==='ajl'){S.t=lecture();S.t.lignes[v.k].push({francs:0,credits:0});dessiner()}
else if(a==='suppr'){S.t=lecture();S.t.lignes[v.k].splice(+v.i,1);dessiner()}
else if(a==='sauver'){api({op:'tarif',tarif:lecture()}).then(function(x){if(x.ok){msg=x.j.message;S.e.tarif=x.j.tarif;S.v='home';etat()}else{S.t=lecture();err=x.j.error;dessiner()}})}
else if(a==='chercher'){lire();api({op:'chercher',q:S.d.q||''}).then(function(x){S.d.parents=x.ok?x.j.parents:[];dessiner()})}
else if(a==='parent'){var p=S.d.parents.filter(function(q){return q.id==v.v})[0];S.d.parent=p.id;S.d.pn=p.nom;S.d.parents=null;S.d.ap=null;dessiner()}
else if(a==='apercu'){lire();var o=Object.assign({op:'apercu'},S.d);delete o.ap;delete o.parents;api(o).then(function(x){if(x.ok)S.d.ap=x.j;else{err=x.j.error;S.d.ap=null}dessiner()})}
else if(a==='go'){var o2=Object.assign({op:'appliquer',francs:S.e.tarif.lignes[S.d.type][S.d.ligne].francs},S.d);delete o2.ap;delete o2.parents;if(confirm('Distribuer maintenant ? On ne peut pas annuler.'))api(o2).then(function(x){if(x.ok){msg=x.j.message;S.v='home';etat()}else{err=x.j.error;dessiner()}})}}
document.getElementById('f').onsubmit=function(e){e.preventDefault();C=document.getElementById('c').value;api({op:'etat'}).then(function(x){if(!x.ok){document.getElementById('e').textContent=x.j.error||'Code incorrect.';return}S.e=x.j;S.v='home';dessiner()})};
})();
</script></body></html>
"""
