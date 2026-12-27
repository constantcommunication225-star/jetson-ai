/* Jetson AI – ajout A32 : « Mon école » (région → ville → école). Une fenêtre s'ouvre une fois à la connexion tant que l'élève n'a pas choisi ; il peut dire « Plus tard ». */
(function(){'use strict';
if(window.JetsonAnnu)return;var O=window.JetsonEDT.outils,X=O.X,E=O.E,D=null,tp='',occ=false,vu=false,bt=false,mon=null;
var st=document.createElement('style');st.textContent='#ecanf{position:fixed;inset:0;z-index:70;background:rgba(0,0,0,.55);display:flex;align-items:flex-end;justify-content:center}#ecanf .ecan{background:#fff;color:#10231a;width:100%;max-width:520px;max-height:92vh;overflow:auto;border-radius:18px 18px 0 0;padding:18px 16px 22px;box-sizing:border-box}#ecanf h2{margin:0 0 6px;font-size:1.2rem}#ecanf label{display:block;margin:12px 0 0;font-weight:600}#ecanf select,#ecanf input{width:100%;min-height:48px;box-sizing:border-box;border:1px solid #9fb8aa;border-radius:10px;padding:8px 12px;font-size:16px;margin-top:4px;background:#fff;color:#10231a}#ecanf .bt{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}#ecanf .bt button{flex:1 1 140px;min-height:48px}#ecanf .m{color:#4a6256;font-size:.9rem;margin:4px 0 0}#ecanf .er{color:#b3261e;font-weight:600;margin:10px 0 0}@media(min-width:600px){#ecanf{align-items:center}#ecanf .ecan{border-radius:18px}}';document.head.appendChild(st);
function net(b){return O.net('/api/edt/annuaire',b).then(function(x){if(!x.ok&&(x.net||!x.j||!x.j.error))x.j={error:'Pas de connexion. Réessaie quand le réseau revient.'};return x})}
function fl(t){return String(t||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9]+/g,' ')}
function opt(v,t,s){return'<option value="'+E(v)+'"'+(s?' selected':'')+'>'+E(t)+'</option>'}
function fermer(){var o=X('ecanf');if(o)o.remove();var b=X('bannu');if(b&&b.focus&&0)b.focus()}
function dessiner(err){var o=X('ecanf');if(!o){o=document.createElement('div');o.id='ecanf';o.setAttribute('role','dialog');o.setAttribute('aria-modal','true');o.setAttribute('aria-labelledby','ecanh');document.body.appendChild(o)}
var d=D,r=d.region,v=d.ville,qq=(X('ecanq')?X('ecanq').value:'').trim(),sel=X('ecane')?X('ecane').value:'',lib=X('ecanl')?X('ecanl').value:'';
var h='<div class="ecan"><h2 id="ecanh">🏫 Quelle est ton école ?</h2>'+(d.mon&&d.mon.statut==='ok'?'<p class="m">Actuellement : <b>'+E(d.mon.nom)+'</b></p>':d.mon&&d.mon.statut==='attente'?'<p class="m">Ton école « '+E(d.mon.nom)+' » est en cours de vérification.</p>':'<p class="m">Choisis-la dans la liste. Ça prend 20 secondes.</p>')+
'<label>Établissement<select id="ecant"><option value="">— Choisis —</option>'+opt('public','Public',tp==='public')+opt('prive','Privé',tp==='prive')+'</select></label><label>Région<select id="ecanr"'+(tp?'':' disabled')+'><option value="">— Choisis —</option>'+d.regions.map(function(x){return opt(x,x,x===r)}).join('')+'</select></label>'+
'<label>Ville<select id="ecanv"'+(r&&tp?'':' disabled')+'><option value="">— Choisis —</option>'+d.villes.map(function(x){return opt(x,x,x.toLowerCase()===(v||'').toLowerCase())}).join('')+'</select></label>';
if(r&&v&&tp){h+='<label>École<select id="ecane"><option value="">— Choisis —</option>'+d.ecoles.filter(function(x){return(!tp||x.type===tp)&&(!qq||fl(x.nom).indexOf(fl(qq))>-1||String(x.id)===sel)}).map(function(x){return opt(x.id,x.nom+(x.type==='prive'?' (privé)':''),String(x.id)===sel)}).join('')+opt('__autre','Mon école n’est pas dans la liste',sel==='__autre')+opt('__aucune','Je n’ai pas d’école (candidat libre)',sel==='__aucune')+'</select></label>';
if(sel==='__autre')h+='<label>Nom de ton école<input id="ecanl" maxlength="80" autocomplete="off" value="'+E(lib)+'"></label><p class="m">Écris le nom exact. Il sera vérifié avant d’être ajouté à la liste.</p>'}
if(err)h+='<p class="er" role="alert">'+E(err)+'</p>';
h+='<div class="bt"><button type="button" class="btn" id="ecano">Enregistrer</button><button type="button" class="btn o" id="ecanp">'+(d.mon?'Fermer':'Plus tard')+'</button></div></div>';o.innerHTML=h;
X('ecant').onchange=function(){tp=this.value;voir({region:'',ville:''})};
X('ecanr').onchange=function(){voir({region:this.value,ville:''})};
if(X('ecanv'))X('ecanv').onchange=function(){voir({region:X('ecanr').value,ville:this.value})};
if(X('ecane'))X('ecane').onchange=function(){dessiner()};

X('ecanp').onclick=function(){if(d.mon){fermer();return}net({op:'plus_tard'});fermer()};
X('ecano').onclick=function(){var e=X('ecane')?X('ecane').value:'';if(!X('ecanr').value||!X('ecanv')||!X('ecanv').value)return dessiner('Choisis ta région et ta ville.');if(!e)return dessiner('Choisis ton école dans la liste.');
var b={op:'choisir',region:X('ecanr').value,ville:X('ecanv').value};if(e==='__aucune')b.aucune=1;else if(e==='__autre'){b.libre=(X('ecanl')?X('ecanl').value:'').trim();if(b.libre.length<3)return dessiner('Écris le nom de ton école.')}else b.ecole=+e;
if(occ)return;occ=true;X('ecano').disabled=true;net(b).then(function(x){occ=false;if(!x.ok)return dessiner(x.j.error);mon=x.j.mon;fermer();var m=document.createElement('div');m.className='msg';m.setAttribute('role','status');m.style.cssText='position:fixed;left:12px;right:12px;bottom:90px;z-index:71;padding:14px;border-radius:14px;background:#0c3422;color:#fff;max-width:520px;margin:0 auto';m.textContent='🏫 '+x.j.message;document.body.appendChild(m);setTimeout(function(){m.remove()},5000)})};
var f=X('ecanr');if(f&&!r)f.focus()}
function voir(b){b=b||{};b.op='voir';return net(b).then(function(x){if(!x.ok){if(X('ecanf'))dessiner(x.j.error);return}D=x.j;dessiner()})}
function ouvrir(){if(!X('ecanf'))voir()}
function bouton(){var sb=document.querySelector('#ch .sbs');if(!sb||X('bannu'))return;var b=document.createElement('button');b.type='button';b.id='bannu';b.className='btn o';b.style.cssText='display:block;width:100%;margin:6px 0';b.textContent='🏫 Mon école';b.onclick=function(){var s=X('ch');if(s&&s.classList)s.classList.remove('open');ouvrir()};
var d=[].filter.call(sb.querySelectorAll('details.sbg'),function(z){return z.firstChild&&z.firstChild.textContent==='Mon compte'})[0];if(d){d.appendChild(b);d.style.display=''}else sb.appendChild(b)}
function init(){if(vu)return;vu=true;net({op:'etat'}).then(function(x){if(!x.ok||!x.j.actif){vu=false;return}mon=x.j.mon;bouton();if(x.j.demander)setTimeout(function(){if(!X('ecanf')&&window.S&&window.S.u)ouvrir()},2500)})}
function insc(){var f=document.getElementById('f');if(!f||!/^#inscription-eleve/.test(location.hash))return false;var rg=f.querySelector('[name=region]'),vl=f.querySelector('[name=ville]'),cols=f.querySelector('.cols');if(!rg||!vl||!cols)return false;if(X('ecinsc'))return true;
var lr=rg.closest('label'),lv=vl.closest('label'),fe=f.querySelector('[name=etab]'),fs=fe&&fe.closest('fieldset'),hd=['matricule','nom','prenoms'].map(function(n){var q=f.querySelector('[name='+n+']');return q&&q.closest('label')});if(!lr||!lv||!fs||hd.some(function(x){return!x}))return false;
var le=document.createElement('label');le.className='f';le.id='ecinsc';le.innerHTML='<span>École</span><select name="ecole" required style="width:100%"><option value="">Choisis ton école</option></select>';
var ll=document.createElement('label');ll.className='f';ll.id='ecinl';ll.innerHTML='<span>Nom de ton école</span><input name="ecole_libre" type="text" placeholder="Écris le nom de ton école" maxlength="80">';
['hab','email'].forEach(function(n){var q=f.querySelector('[name='+n+']'),w=q&&(q.closest('fieldset')||q.closest('label'));if(w)w.remove()});
hd.slice().reverse().forEach(function(x){cols.insertBefore(x,cols.firstChild)});hd[2].after(fs);fs.after(lr);lr.after(lv);lv.after(le);le.after(ll);
var se=le.querySelector('select'),qi={value:'',style:{},addEventListener:function(){}},li=ll.querySelector('input'),L=[];
function autres(){return[].filter.call(cols.children,function(x){return hd.indexOf(x)<0&&x!==fs&&x!==lr&&x!==lv&&x!==le&&x!==ll})}
function montrer(el,v){el.style.display=v?'':'none';[].forEach.call(el.querySelectorAll('input,select'),function(i){i.disabled=!v})}
function tpe(){var c=f.querySelector('[name=etab]:checked');return c?(c.value==='Privé'?'prive':'public'):''}
function etat(){var t=!!tpe(),r=t&&!!rg.value,v=r&&!!vl.value,e=v&&(se.value&&se.value!=='__autre'||se.value==='__autre'&&li.value.trim().length>=3);montrer(lr,t);montrer(lv,r);montrer(le,v);montrer(ll,v&&se.value==='__autre');li.required=se.value==='__autre';autres().forEach(function(x){montrer(x,e)});if(!e&&se.value!=='__autre'){}}
function remplir(){var k=fl(qi.value),c=se.value;se.innerHTML=opt('','Choisis ton école')+L.filter(function(x){return x.type===tpe()}).map(function(x){return opt(x.id,x.nom+(x.type==='prive'?' (privé)':''),String(x.id)===c)}).join('')+opt('__autre','Mon école n’est pas dans la liste',c==='__autre');qi.style.display=L.length>12?'':'none'}
function charger(){se.innerHTML=opt('','Un instant…');O.net('/api/edt/annuaire-liste',{region:rg.value,ville:vl.value}).then(function(x){L=x.ok&&x.j.ecoles||[];qi.value='';remplir();etat()})}
[].forEach.call(f.querySelectorAll('[name=etab]'),function(r){r.addEventListener('change',function(){se.value='';remplir();etat()})});
rg.addEventListener('change',function(){se.value='';L=[];remplir();etat()});
vl.addEventListener('change',function(){se.value='';L=[];if(vl.value)charger();else{remplir()}etat()});
qi.addEventListener('input',remplir);se.addEventListener('change',etat);li.addEventListener('input',etat);
var ec=f.querySelector('[name=ecole]');if(ec&&ec!==se)ec.remove();
etat();return true}
window.JetsonAnnu={init:init,ouvrir:ouvrir,bouton:bouton,inscription:insc}})();
