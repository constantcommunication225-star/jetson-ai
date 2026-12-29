/* Jetson AI – ajouts A1 à A50 : emploi du temps, agenda, rappels, exercices de maison, suivi des leçons, notes, étude sans connexion, bilan du dimanche, chrono d'étude et objectif BAC ou BEPC.
   Ce fichier ne remplace rien : il ajoute un bouton dans le menu, une fenêtre et un bandeau « C'est l'heure d'étudier ». */
(function(){
'use strict';
var J=['Lundi','Mardi','Mercredi','Jeudi','Vendredi','Samedi','Dimanche'],JC=['Lun','Mar','Mer','Jeu','Ven','Sam','Dim'],
TY={devoir:'Devoir',composition:'Composition',examen:'Examen',autre:'À faire'},NIV={1:'Facile',2:'Moyen',3:'Difficile'},GEN={jour:'Partie du jour',lecon:'Leçon en cours',revision:'Révision'},ROM=['I','II','III','IV','V','VI','VII','VIII','IX','X'],mq=null,
D=null,vue='jour',prop=null,prop0=null,edit=null,msg='',seance=null,cache='',poll=0;
function X(i){return document.getElementById(i)}
function E(t){return String(t==null?'':t).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function H(h){return String(h).replace(':','h')}
function api(u,b){if(OFF&&b)return Promise.resolve({ok:false,net:true,j:{error:'Cette action demande la connexion.'}});return net(u,b).then(function(x){if(x.net&&SAC&&role()==='eleve')OFF=true;else if(!x.net&&b&&x.ok&&window.S&&role()==='eleve'){clearTimeout(api.t);api.t=setTimeout(function(){synchro(true)},4000)}return x})}
function texte(t){try{t=String(t==null?'':t).replace(/\\varphi(?![a-zA-Z])/g,'φ').replace(/\\(?:setminus|backslash)(?![a-zA-Z])/g,'∖');if(typeof window.md==='function')return window.md(t)}catch(e){}return E(t).replace(/\n/g,'<br>')}
function dateFr(d){var t=new Date(d+'T12:00:00');return t.toLocaleDateString('fr-FR',{weekday:'long',day:'numeric',month:'long'})}
function dans(d){var n=Math.round((new Date(d+'T12:00:00')-new Date(D.aujourdhui+'T12:00:00'))/864e5);return n<0?'passé':n===0?'aujourd’hui':n===1?'demain':'dans '+n+' jours'}
function opts(L,v){return L.map(function(x){return'<option'+(x===v?' selected':'')+'>'+E(x)+'</option>'}).join('')}
var SCI=['Mathématiques','Physique-Chimie','SVT','Informatique-TIC'];
function mn(h){return +h.slice(0,2)*60+ +h.slice(3,5)}
function hm(m){return('0'+Math.floor(m/60)).slice(-2)+':'+('0'+m%60).slice(-2)}
function du(m){return m<60?m+' min':Math.floor(m/60)+' h'+(m%60?' '+m%60:'')}
/* étude d'une heure ou plus : 20 minutes de leçon, le reste en exercices (ou en travail écrit pour une matière littéraire) */
function coef(n){return'<i class="edn">'+(n?' · coef. '+n:'')+'</i>'}
function quoi(m){return SCI.indexOf(m)>=0?'d’exercices':'de travail écrit'}
function partage(c){var d=mn(c.fin)-mn(c.debut);return c.type==='etude'&&d>=60?d-20:0}
var LV=['Espagnol','Allemand'];
/* ---------- quand l'élève a cours, quand il est libre ---------- */
var PAR=function(a,b){return a.debut<b.debut?-1:a.debut>b.debut?1:0},absent=false,DEM=['le matin','l’après-midi'];
function blocs(K,j,C){/* heures de classe du jour ; un cours noté en détail dans « Ma semaine » passe avant */
if(!K)return[];var L=[];[['matin','Cours du matin'],['soir','Cours de l’après-midi']].forEach(function(x,i){if(K.jours[j][i])L.push({type:'classe',debut:K[x[0]][0],fin:K[x[0]][1],matiere:x[1]})});
K.part.forEach(function(p){if(p.jour===j)L.push({type:'cours',debut:p.debut,fin:p.fin,matiere:p.matiere})});
return L.filter(function(b){return!C.some(function(c){return c.type==='cours'&&c.jour===j&&c.debut<b.fin&&b.debut<c.fin})})}
function journee(K,j,C){return C.filter(function(c){return c.jour===j}).concat(blocs(K,j,C)).sort(PAR)}
function enConges(d){return(D.conges||[]).some(function(c){return c[0]<=d&&d<=c[1]})}
function libreQuand(K,j){if(!K)return'';var a=K.jours[j],P=K.part.filter(function(p){return p.jour===j}).map(function(p){return', '+p.matiere+' à '+H(p.debut)}).join('');return(a[0]&&a[1]?'cours toute la journée':a[0]||a[1]?'cours '+DEM[a[0]?0:1]+', libre '+DEM[a[0]?1:0]:P?'':'pas de cours')+(a[0]||a[1]?P:P.slice(2))}
function classeInit(){/* réponses déjà données, sinon d'après les cours notés, sinon une semaine ordinaire */
if(prop0&&prop0.classe)return prop0.classe;if(D.classe)return D.classe;
var C=D.creneaux.filter(function(c){return c.type==='cours'}),J7=[0,1,2,3,4,5,6];
return{jours:J7.map(function(j){if(!C.length)return j<5?[1,1]:[0,0];return[C.some(function(c){return c.jour===j&&c.debut<'12:00'})?1:0,C.some(function(c){return c.jour===j&&c.fin>'13:00'&&c.debut<'18:00'})?1:0]}),matin:['07:00','12:00'],soir:['14:00','18:00'],part:[],libre:1}}
function lignePart(p){p=p||{jour:'',matiere:'EPS',debut:'16:00',fin:'18:00'};return'<div class="edg edpa" style="margin-top:8px"><label>Cours à part<select data-p="matiere">'+opts(D.matieres,p.matiere)+'</select></label><label>Jour<select data-p="jour"><option value="">Aucun</option>'+J.map(function(n,j){return'<option value="'+j+'"'+(p.jour===j?' selected':'')+'>'+n+'</option>'}).join('')+'</select></label><label>Début<input type="time" data-p="debut" value="'+E(p.debut)+'"></label><label>Fin<input type="time" data-p="fin" value="'+E(p.fin)+'"></label></div>'}
function vClasse(){var K=classeInit();
return'<h3>1. Quand as-tu cours ?</h3><p class="mu">Laisse en blanc quand tu n’as pas cours : ce temps libre servira à étudier, et ton soir sera plus léger.</p><div class="edco">'+J.map(function(n,j){return'<b>'+n+'</b>'+['Matin','Après-midi'].map(function(t,i){return'<span class="edc"><label><input type="checkbox" name="cl" value="'+j+i+'"'+(K.jours[j][i]?' checked':'')+' aria-label="'+n+', cours '+DEM[i]+'">'+t+'</label></span>'}).join('')}).join('')+'</div>'+
'<h3>2. As-tu un cours à part, comme l’EPS ?</h3><div id="edpa">'+(K.part.length?K.part.map(lignePart).join(''):lignePart())+'</div><button type="button" class="lnk" data-a="part">+ Ajouter un autre cours à part</button>'+
'<div class="edg" style="margin-top:10px"><label>Quand je n’ai pas cours<select name="libre"><option value="1">J’étudie une matière dans la journée</option><option value="0"'+(K.libre?'':' selected')+'>Je me repose, j’étudie le soir</option></select></label></div>'+
'<details><summary>Changer les heures de l’école</summary><div class="edg"><label>Matin : début<input type="time" name="ma" required value="'+K.matin[0]+'"></label><label>Matin : fin<input type="time" name="mb" required value="'+K.matin[1]+'"></label><label>Après-midi : début<input type="time" name="sa" required value="'+K.soir[0]+'"></label><label>Après-midi : fin<input type="time" name="sb" required value="'+K.soir[1]+'"></label></div></details>'}
function lireClasse(f){var v=function(n){return f.elements[n].value},K={jours:J.map(function(){return[0,0]}),matin:[v('ma'),v('mb')],soir:[v('sa'),v('sb')],part:[],libre:+v('libre')};
[].forEach.call(f.querySelectorAll('[name=cl]'),function(x){if(x.checked)K.jours[+x.value[0]][+x.value[1]]=1});
[].forEach.call(f.querySelectorAll('.edpa'),function(d){var g=function(n){return d.querySelector('[data-p='+n+']').value};if(g('jour')!=='')K.part.push({jour:+g('jour'),matiere:g('matiere'),debut:g('debut'),fin:g('fin')})});return K}
/* un professeur est absent, un cours est annulé : les études d'aujourd'hui avancent à maintenant */
function avance(){
var n=Math.ceil((mn(D.heure)+1)/5)*5,L=D.creneaux.filter(function(c){return c.jour===D.jour&&c.type==='etude'&&D.finis.indexOf(c.id)<0&&c.debut>D.heure}).sort(function(a,b){return a.debut<b.debut?-1:1}),
B=journee(D.classe,D.jour,D.creneaux).filter(function(c){return c.type!=='cours'||!enConges(D.aujourdhui)}).concat(revs(D.aujourdhui)).sort(PAR).filter(function(c){return(c.rev||c.type!=='etude')&&c.debut>D.heure}),R=[];
L.forEach(function(c){var d=mn(c.fin)-mn(c.debut);B.forEach(function(b){if(n<mn(b.fin)&&mn(b.debut)<n+d)n=mn(b.fin)+15});if(n>=mn(c.debut))return;R.push({id:c.id,jour:c.jour,type:'etude',matiere:c.matiere,debut:hm(n),fin:hm(n+d)});n+=d+15});return R}
var PLUS=null,CAND=0;/* A18 : le candidat libre (compte visiteur) utilise les mêmes écrans, avec les ajouts de candidat-libre.js */
function role(){if(LOC)return'eleve';if(!window.S||!window.S.u)return'';return CAND&&window.S.r==='visiteur'?'eleve':window.S.r}

var css=document.createElement('style');css.textContent=
'#edt{z-index:32}#edt form .lnk,#edt .edx>.lnk{justify-self:start;text-align:left;padding-left:0}#edt .pn{max-width:860px;width:100%;max-height:92vh;overflow:auto}#edt h3{margin:18px 0 8px;font-size:1.05rem}#edt form{padding:0;margin:0 0 12px;max-width:none;width:auto;background:none;border:0;box-shadow:none}#edt form.edx{border:1px solid var(--bd);padding:12px 14px}#edt input,#edt select{min-width:0;max-width:100%}#edt .tabs{display:flex;flex-wrap:wrap;gap:6px;padding:4px 0 10px}#edt .tabs .mb{white-space:nowrap;flex:none;min-height:40px}'+
'#edt .edl input[type=checkbox]{width:22px!important;min-width:22px;height:22px;flex:none;margin:0;padding:0}#edt .edl .act{display:flex;gap:4px;align-items:center;margin-left:auto}#edt summary{cursor:pointer;font-weight:800;padding:8px 0}#edt .edl{display:flex;flex-wrap:wrap;gap:10px;align-items:center;border:1px solid var(--bd);border-radius:12px;padding:10px 12px;margin-bottom:8px}#edt .edl>div.inf{flex:1 1 130px;min-width:0;overflow-wrap:anywhere}#edt .edl small{color:var(--mut);display:block}'+
'#edt .edl.et{border-color:var(--g)}#edt .edl.ok{opacity:.65}#edt .edh{font-weight:800;white-space:nowrap;font-variant-numeric:tabular-nums}#edt .edj{margin:14px 0 6px;font-weight:800}'+
'#edt .edgm{display:flex;flex-wrap:wrap;gap:12px 24px;justify-content:space-between;align-items:flex-end}#edt .edgm form{margin:0;flex:0 1 190px}#edt .edbig{font-size:2.3rem;font-weight:800;line-height:1.15;font-variant-numeric:tabular-nums}#edt .edbig small{font-size:1rem;font-weight:600}#edt .edob{display:flex;gap:8px;margin-top:4px;align-items:stretch}#edt .edob input{margin:0;width:80px;flex:1}#edt .edg.edgn{grid-template-columns:repeat(auto-fit,minmax(110px,1fr))}#edt .edgn label:first-child{grid-column:1/-1}'+
'#edt .edl2{border:1px solid var(--bd);border-radius:12px;margin-bottom:8px;padding:0 12px}#edt .edl2 summary{display:grid;grid-template-columns:1fr auto;gap:6px 12px;align-items:center;padding:10px 0;font-weight:400;list-style:none}#edt .edl2 summary::-webkit-details-marker{display:none}#edt .edl2t{min-width:0;overflow-wrap:anywhere}#edt .edl2n{font-size:1.15rem;font-variant-numeric:tabular-nums}#edt .edba{grid-column:1/-1;height:8px;border-radius:9px;background:var(--bd);position:relative;overflow:hidden}#edt .edba i{display:block;height:100%;background:var(--g);border-radius:9px}#edt .edba i.b{background:#e07000}#edt .edba:after{content:"";position:absolute;left:50%;top:0;bottom:0;width:2px;background:var(--tx);opacity:.45}#edt .edno{display:flex;flex-wrap:wrap;gap:2px 12px;justify-content:space-between;align-items:center;border-top:1px solid var(--bd);padding:6px 0}'+
'#edt .edt3{display:grid;grid-template-columns:1fr auto auto auto;gap:4px 10px;font-size:.88rem}#edt .edt3 small{font-size:.78rem}#edt .edt3 b{text-align:right;font-variant-numeric:tabular-nums}#edt .edko{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:10px;margin:12px 0;align-items:end}#edt input[type=range]{padding:0;min-height:36px;accent-color:var(--g)}#edt .edco{display:grid;grid-template-columns:auto auto 1fr;gap:8px 10px;align-items:center}#edt .edg{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}#edt label{display:block;font-weight:700;font-size:.88rem}#edt label[hidden]{display:none}#edt .edn{font-style:normal;font-weight:600;opacity:.85}#edt .edt2{display:grid;grid-template-columns:1fr auto;gap:4px 14px;margin:6px 0 4px}#edt .edt2 b{text-align:right;font-variant-numeric:tabular-nums}#edt label input,#edt label select{display:block;width:100%;margin-top:4px;box-sizing:border-box;font-size:16px}'+
'#edt .edc{display:flex;flex-wrap:wrap;gap:8px}#edt .edc label{border:1px solid var(--bd);border-radius:999px;padding:9px 14px;cursor:pointer}#edt .edc input{position:absolute;opacity:0;width:1px;height:1px}#edt .edc label:has(input:checked){background:var(--g);border-color:var(--g);color:var(--gt)}#edt .edc label:has(input:focus-visible){outline:3px solid var(--c);outline-offset:2px}'+
'#edt .edx{border:1px solid var(--bd);border-radius:14px;padding:12px 14px;margin-bottom:12px;overflow-wrap:anywhere}#edt .edx .sol{border-top:1px solid var(--bd);margin-top:10px;padding-top:8px}#edt .edp{display:grid;gap:8px}#edt .edp label,#edt .edk label{display:flex;gap:10px;align-items:center;border:1px solid var(--bd);border-radius:12px;padding:10px 12px;cursor:pointer;font-weight:600}#edt .edp label:has(input:checked){border-color:var(--g);box-shadow:inset 0 0 0 1px var(--g)}#edt .edp input,#edt .edk input{width:20px!important;min-width:20px;height:20px;flex:none;margin:0;display:inline-block}#edt .edk{display:grid;gap:6px;max-height:300px;overflow:auto}#edt .edq{display:grid;gap:8px;margin:12px 0}#edt .edq .btn{text-align:left}#edt .edm{border-left:4px solid var(--g);padding:6px 12px;margin:10px 0}#edt .err{color:#d63031;font-weight:700}#edt .lnk{min-height:36px}'+
'@media(max-width:640px){#edt .edtb{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:thin;margin:0 -6px;padding:4px 6px 10px;-webkit-overflow-scrolling:touch}}'+
'#edt .edtx{line-height:1.6;max-width:68ch}#edt .edtx h4{margin:18px 0 6px;font-size:1rem}#edt .edtx p{margin:0 0 10px;overflow-wrap:anywhere}#edt .edtx .pu{padding-left:18px;position:relative}#edt .edtx .pu:before{content:"";position:absolute;left:5px;top:.72em;width:5px;height:5px;border-radius:9px;background:var(--g)}#edt .edof{background:rgba(242,128,0,.12);border-color:#f28000;border-radius:0 10px 10px 0}#edt .edlc{border-bottom:1px solid var(--bd)}#edt .edck{display:flex;gap:10px;align-items:center;margin:10px 0}#edt .edck input{width:20px!important;min-width:20px;height:20px;margin:0}#edt .edb1{margin:6px 0 4px;font-size:1rem}#edt .edx ul{margin:6px 0;padding-left:20px}#edt .edp1{font-size:1.05rem}'+
'#edt .edhi{display:grid;gap:4px}#edt .edhi>*{display:grid;grid-template-columns:1fr auto;gap:4px 12px;padding:8px;border:0;background:none;color:inherit;font:inherit;text-align:left;border-radius:10px;min-height:44px}#edt .edhi button{cursor:pointer}#edt .edhi [aria-current]{box-shadow:inset 0 0 0 2px var(--g)}#edt .edhi .edba{grid-row:2}#edt .edhi .edba:after{display:none}#edt .edhi .edba u{position:absolute;inset:0 auto 0 0;background:var(--mut);opacity:.35;border-radius:9px}#edt .edhi .edba i{position:relative}'+
'#edt .edch{display:grid;grid-template-columns:auto 1fr;gap:10px 18px;align-items:center}#edt .edchr{position:relative;width:148px;height:148px}#edt .edchr svg{width:100%;height:100%;transform:rotate(-90deg)}#edt .edchr circle{fill:none;stroke:var(--bd);stroke-width:9}#edt .edchr .p{stroke:var(--g);stroke-linecap:round;stroke-dasharray:326.7;transition:stroke-dashoffset .5s linear}#edt .edchr .p.z{stroke:#f28000}#edt .edchr>div{position:absolute;inset:0;display:grid;place-content:center;text-align:center}#edt .edchr b{font-size:1.75rem;font-variant-numeric:tabular-nums;line-height:1.1}#edt .edchl ol{margin:6px 0 0;padding:0;list-style:none;line-height:1.7}#edt .edchl [aria-current]{font-weight:800}#edt .edchl .f{opacity:.65}#edt .edch>.edchb,#edt .edch>.edck,#edt .edch>p,#edt .edch>.lnk{grid-column:1/-1;margin:0}#edt .edchb{flex-wrap:wrap}#edt .edch0 label{flex:1 1 200px}#edt .edch0 .row{align-items:flex-end;flex-wrap:wrap}@media(prefers-reduced-motion:reduce){#edt .edchr .p{transition:none}}@media(max-width:360px){#edt .edch{grid-template-columns:1fr;justify-items:start}#edt .edchr{justify-self:center}}#edt label.edck{display:flex;justify-content:flex-start}#edt label.edck input{flex:0 0 20px;width:20px!important;margin:0!important}#edt .edn0:after{display:none!important}'+
'#edt .edob1{display:grid;grid-template-columns:repeat(auto-fit,minmax(135px,1fr));gap:12px 18px}#edt .edl2 ul{margin:4px 0;padding-left:20px}#edt .edl2 form{padding-bottom:4px}'+
'body:has(#edb) #edcp{top:calc(env(safe-area-inset-top,0px) + 176px)}#edcp{position:fixed;left:50%;transform:translateX(-50%);top:calc(env(safe-area-inset-top,0px) + 74px);z-index:28;max-width:calc(100% - 24px);background:#0c3422;color:#fff;border:2px solid #fff;border-radius:999px;padding:9px 16px;font:700 1rem system-ui,sans-serif;font-variant-numeric:tabular-nums;box-shadow:0 6px 18px rgba(0,0,0,.35);cursor:pointer;min-height:44px}'+
'#edo{position:fixed;left:50%;transform:translateX(-50%);bottom:calc(env(safe-area-inset-bottom,0px) + 12px);z-index:31;width:min(560px,calc(100% - 20px));box-sizing:border-box;background:#0c3422;color:#fff;border-radius:14px;padding:12px 14px;display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;box-shadow:0 10px 30px rgba(0,0,0,.35)}#edo span{flex:1 1 200px}'+
'#edpar{position:fixed;left:50%;transform:translateX(-50%);top:calc(env(safe-area-inset-top,0px) + 10px);z-index:28;width:min(560px,calc(100% - 20px));box-sizing:border-box;background:#0c3422;color:#fff;border-radius:14px;padding:12px 14px;display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;box-shadow:0 10px 30px rgba(0,0,0,.35)}#edpar span{flex:1 1 200px}#edpar .lnk{color:#fff}.edmsg{white-space:pre-wrap;overflow-wrap:anywhere;background:rgba(18,128,72,.08);border-radius:10px;padding:10px 12px;margin:8px 0}a.edwa{display:inline-flex;align-items:center;text-decoration:none}'+
'#edb{position:fixed;left:50%;transform:translateX(-50%);top:calc(env(safe-area-inset-top,0px) + 10px);z-index:29;width:min(560px,calc(100% - 20px));box-sizing:border-box;background:#0c3422;color:#fff;border-radius:14px;padding:12px 14px;display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;box-shadow:0 10px 30px rgba(0,0,0,.35)}#edb span{flex:1 1 200px}#edb .lnk{color:#fff}';
document.head.appendChild(css);

/* ---------- fenêtre ---------- */
/* ---------- A21 : confort sur téléphone ---------- */
/* Le bouton Retour d'Android ferme la fenêtre au lieu de quitter la page. Quand le clavier s'ouvre, la case où on écrit reste visible. */
function telephone(o){var ici=false,moi=false,ouverte=function(){return o.classList.contains('on')},pose=function(){ici=true;history.pushState({edt:1},'')};
new MutationObserver(function(){if(ouverte()&&!ici)pose();else if(!ouverte()&&ici){ici=false;if(history.state&&history.state.edt){moi=true;history.back()}}}).observe(o,{attributes:true,attributeFilter:['class']});
window.addEventListener('popstate',function(){if(moi){moi=false;if(ouverte())pose();return}if(ici&&ouverte()){ici=false;o.classList.remove('on')}});
var montrer=function(){var e=document.activeElement;if(ouverte()&&e&&o.contains(e)&&/^(INPUT|TEXTAREA)$/.test(e.tagName)&&!/^(radio|checkbox|range)$/.test(e.type))e.scrollIntoView({block:'center'})};
o.addEventListener('focusin',function(){if(window.matchMedia('(pointer:coarse)').matches)setTimeout(montrer,350)});
window.addEventListener('resize',function(){setTimeout(montrer,60)});if(window.visualViewport)visualViewport.addEventListener('resize',function(){setTimeout(montrer,60)})}
function fenetre(){
var o=X('edt');if(o)return o;
o=document.createElement('div');o.className='ov';o.id='edt';
o.innerHTML='<div class="pn" role="dialog" aria-modal="true" aria-label="Emploi du temps"><div class="row"><b id="edti">Mon emploi du temps</b><button type="button" class="lnk" id="edf" style="margin-left:auto">Fermer</button></div><div id="edc" aria-live="polite"></div></div>';
document.body.appendChild(o);telephone(o);X('edf').onclick=fermer;o.addEventListener('click',function(e){if(e.target===o)fermer()});
o.addEventListener('keydown',function(e){if(e.key==='Escape')fermer()});
X('edc').addEventListener('click',clic);X('edc').addEventListener('submit',envoi);X('edc').addEventListener('change',changer);X('edc').addEventListener('input',function(e){if(e.target.dataset&&e.target.dataset.c==='simu'){var f=e.target.form,n=+f.elements.sn.value;f.querySelector('.edsn').textContent=vg(n);f.querySelector('.edsr').innerHTML=resSimu(f.elements.sm.value,n);return}if(e.target.dataset&&e.target.dataset.c==='titre'&&mq)mq.titre=e.target.value});return o}
function fermer(){var o=X('edt');if(o)o.classList.remove('on');if(!CH)chMot='';bandeau();chPeindre()}
function ouvrir(v){var ch=X('ch');if(ch)ch.classList.remove('open');fenetre().classList.add('on');chPeindre();msg='';edit=null;prop=null;prop0=null;absent=false;mq=null;NT=null;nmod=null;BIL=null;lect=null;hm2='';if(role()==='parent')return parent();vue=v||'jour';seance=null;X('edti').textContent=PLUS?'Candidat libre':'Mon emploi du temps';X('edc').innerHTML='<p class="mu">Chargement…</p>';X('edf').focus();return charger()}
function charger(){if(OFF&&SAC){D=duSac();dessiner();return Promise.resolve()}
return api('/api/edt').then(function(x){if(!x.ok){if(x.net&&passerOff()){D=duSac();dessiner();barre();return}X('edc').innerHTML='<p class="err">'+E(x.j.error||'Erreur')+'</p>';return}D=x.j;if(D0){D.omot={id:D0,t:'C’est noté : leçon finie.'};D0=''}if(vue==='jour'&&!D.creneaux.length&&(PLUS||!D.agenda.length)&&!seance&&!mq)vue='creer';dessiner();synchro(false)})}
function dessiner(){
var b=X('edc');if(!b)return;
if(lect){b.innerHTML=vLecture();return}
if(seance){b.innerHTML=vOff()+(PLUS?PLUS.seance(vSeance(),seance):vSeance());try{if(typeof window.maths==='function')window.maths(b)}catch(e){}return}
if(mq){b.innerHTML=vMarque();return}
b.innerHTML='<div class="tabs edtb" role="tablist">'+(PLUS?PLUS.onglets():[['jour','Aujourd’hui'],['semaine','Ma semaine'],['agenda','Mon agenda'],['lecons','Où j’en suis'],['notes','Mes notes']].concat(D.objectif?[['obj','Mon objectif']]:[]).concat([['bilan','Mon bilan'],['hors','Sans connexion'],['creer','Créer mon programme']])).map(function(t){return'<button type="button" role="tab" aria-selected="'+(vue===t[0])+'" class="mb'+(vue===t[0]?' on':'')+'" data-a="vue" data-v="'+t[0]+'">'+t[1]+'</button>'}).join('')+'</div>'+vOff()+(msg?'<p class="err" role="alert">'+E(msg)+'</p>':'')+(PLUS?PLUS.vue(vue,prop,{jour:vJour,semaine:vSemaine,agenda:vAgenda,bilan:vBilan,obj:vObj,hors:vHors,prop:vProp}):({jour:vJour,semaine:vSemaine,agenda:vAgenda,lecons:vLecons,notes:vNotes,bilan:vBilan,obj:vObj,hors:vHors,creer:vCreer}[vue])());var on=b.querySelector('.edtb .on');if(on){var tb=on.parentNode;tb.scrollLeft=Math.max(0,on.offsetLeft-tb.offsetLeft-40)}}

/* ---------- Aujourd'hui ---------- */
function revs(d){return D.mode.revisions.filter(function(c){return!d||c.date===d})}
function ligneC(c,act){return'<div class="edl'+(c.type==='etude'?' et':'')+'"><span class="edh">'+H(c.debut)+' – '+H(c.fin)+'</span><div class="inf"><b>'+E(c.matiere)+'</b><small>'+(c.blanc?'Examen blanc de '+du(mn(c.fin)-mn(c.debut))+', comme le jour de l’épreuve':c.rev?'Révision avant ta composition':c.type==='etude'?(partage(c)?'20 min de leçon + '+du(partage(c))+' '+quoi(c.matiere):'Étude à la maison'):c.type==='classe'?'En classe':'Cours')+'</small></div>'+(act?'<div class="act">'+act+'</div>':'')+'</div>'}
/* ---------- A16 : ajouter son parent ---------- */
var inv=null,invDit='';
function lettre(){return'Bonjour, c’est '+E((window.S&&S.u&&(S.u.prenoms||S.u.nom)||'').split(' ')[0]||'ton enfant')+'. J’étudie avec Jetson AI. Avec ce code, tu peux suivre mon travail chaque soir.\n\n1. Ouvre '+location.origin+'\n2. Crée un compte « Parent »\n3. Ouvre « Mes enfants » et écris ce code : '+inv+'\n\nLe code marche pendant 3 jours.'}
function brut(h){var d=document.createElement('textarea');d.innerHTML=h;return d.value}
function vInviter(){var S0=D.suivi;if(!S0||OFF)return'';
if(inv){var m=lettre();return'<div class="edx"><b>👨‍👩‍👧 Envoie ce message à ton parent</b><div class="edmsg">'+m+'</div><div class="row"><a class="btn edwa" target="_blank" rel="noopener noreferrer" href="https://wa.me/?text='+encodeURIComponent(brut(m))+'">Envoyer sur WhatsApp</a><button type="button" class="btn o" data-a="invc">Copier</button><button type="button" class="lnk" data-a="invf">Fermer</button></div><p class="mu" role="status">'+(invDit||'Donne ce code seulement à ton parent. Papa et maman peuvent utiliser le même.')+'</p></div>'}
return S0.inviter?'<div class="edx"><b>👨‍👩‍👧 Ajoute ton parent</b><p class="mu">Le soir, il reçoit un message : ce que tu as terminé et ce qui manque. Il voit aussi ton programme et tes moyennes, jamais tes conversations.</p><div class="row"><button type="button" class="btn" data-a="inv">Préparer le message</button><button type="button" class="lnk" data-a="invt">Plus tard</button></div></div>':''}
function vParents(){var S0=D.suivi;if(!S0||OFF)return'';return S0.parents?'<p class="mu">👨‍👩‍👧 '+(S0.parents>1?S0.parents+' parents suivent':'Ton parent suit')+' ton travail : '+(S0.examen?'un message chaque soir d’étude':'un message le soir s’il manque du travail')+', et le bilan du dimanche.</p>':S0.inviter||inv?'':'<p class="mu">👨‍👩‍👧 <button type="button" class="lnk" data-a="inv">Ajouter mon parent</button></p>'}
function inviter(){msg='';invDit='';return api('/api/eleve/invitation',{}).then(function(x){vue='jour';if(x.ok)inv=x.j.code;else msg=x.j.error||'Erreur';dessiner();haut()})}
function vSoir(c){var s=c.soir;if(!s)return'';var N={fait:'✅ Terminé',vite:'⚠️ Terminé très vite',commence:'✏️ Commencé',manque:'⏳ Pas encore fait',avenir:'Prévu'};
return'<p><b>Aujourd’hui</b></p>'+(s.seances.length?s.seances.map(function(x){return'<div class="edl'+(x.etat==='fait'?' et':'')+'"><div class="inf"><b>'+E(x.matiere)+'</b><small>'+(x.debut?H(x.debut)+' – '+H(x.fin):'Travail en plus')+'</small></div><span>'+N[x.etat]+(x.min?' ('+du(x.min)+')':'')+'</span></div>'}).join('')+(s.seances.some(function(x){return x.min})?'<p class="mu">Demandez-lui de vous montrer son cahier : c’est là que se voit le vrai travail.</p>':''):'<p class="mu">Pas d’étude prévue aujourd’hui.</p>')}
function vJour(){
var BL=revs(D.aujourdhui).some(function(c){return c.blanc}),CG=enConges(D.aujourdhui),L=journee(D.classe,D.jour,D.creneaux).filter(function(c){return(!BL||c.type!=='etude')&&!(CG&&c.type==='cours')}).concat(revs(D.aujourdhui)).sort(PAR),s=D.semaine,h='',Q=CG?'congés, pas de cours':libreQuand(D.classe,D.jour),V=D.heure>='06:00'&&!BL?avance():[];
h+='<p><b>'+E(dateFr(D.aujourdhui).replace(/^./,function(c){return c.toUpperCase()}))+'</b>'+(s.prevues?' · '+s.faites+' séance'+(s.faites>1?'s':'')+' faite'+(s.faites>1?'s':'')+' cette semaine, '+s.prevues+' prévue'+(s.prevues>1?'s':''):'')+'</p>';
if(D.mode.actif)h+='<p class="edm"><b>🎯 Mode composition</b><br>'+E(D.mode.titre)+' : '+dans(D.mode.date)+'. '+(D.mode.sans?'Tu as choisi de ne pas ajouter de révisions.':D.mode.revisions.length?'Des révisions s’ajoutent quand tu n’as pas cours.':'')+' <button type="button" class="lnk" data-a="vue" data-v="agenda">Voir</button></p>';
h+=vInviter()+vChrono(null)+vObjJour();
if(BL)h+='<p class="mu">L’examen blanc remplace tes études d’aujourd’hui. Après, repose-toi.</p>';
if(Q)h+='<p class="mu">Aujourd’hui : '+Q+'.</p>';
h+=L.length?L.map(function(c){var f=D.finis.indexOf(c.id)>=0;return ligneC(c,c.type==='etude'?(f?'<b>✓ Fait</b> <button type="button" class="lnk" data-a="go" data-i="'+c.id+'">Revoir</button>':'<button type="button" class="btn" data-a="go" data-i="'+c.id+'">Commencer</button>'):'')}).join(''):'<p class="mu">Rien de prévu aujourd’hui dans ton emploi du temps.</p>';
if(V.length)h+=absent?'<div class="edx"><b>Tu es libre maintenant ? Avance ton travail.</b>'+V.map(function(c,i){return ligneC(c,i?'':'<button type="button" class="btn" data-a="go" data-i="'+c.id+'">Commencer</button>')}).join('')+'<p class="mu">C’est seulement pour aujourd’hui. Une séance déjà commencée ne t’envoie plus de rappel ce soir.</p><button type="button" class="lnk" data-a="absent">Fermer</button></div>':'<button type="button" class="btn o" data-a="absent">Je n’ai pas cours en ce moment</button>';
var A=taches().filter(function(a){return a.date<=ajoute(D.aujourdhui,7)&&!a.fait});
if(A.length)h+='<h3>À préparer cette semaine</h3>'+A.map(ligneA).join('');
h+='<h3>Étudier maintenant</h3><p class="mu">Choisis une matière : tu reçois des exercices sur les leçons que tu as déjà faites. Cela ne retire aucun crédit.</p><form class="row" data-f="libre"><select name="m" aria-label="Matière">'+opts(D.matieres)+'</select><button class="btn o">Avoir des exercices</button></form>';
return h+vParents()+rappelsInfo()}
function rappelsInfo(){
var t='';if(D.pause)t='Tes rappels sont en pause.';
else if(!('Notification' in window))t='Ce téléphone ne permet pas les notifications ici. Sur iPhone, ajoute d’abord Jetson AI à l’écran d’accueil. Les rappels restent visibles dans la cloche 🔔.';
else if(Notification.permission==='denied')t='Les notifications sont bloquées sur ce téléphone. Autorise-les dans les réglages du navigateur pour recevoir les rappels. En attendant, ils restent dans la cloche 🔔.';
else if(Notification.permission==='default')t='Pour recevoir les rappels, accepte les notifications quand le téléphone te le demande.';
else t='Tu recevras une notification à l’heure de chaque étude, et la veille de chaque devoir.';
return'<div class="row" style="margin-top:16px"><span class="mu" style="flex:1 1 240px">'+t+'</span><button type="button" class="btn o" data-a="pause">'+(D.pause?'Reprendre les rappels':'Mettre les rappels en pause')+'</button></div>'}

/* ---------- Ma semaine ---------- */
function vSemaine(){
var h='<p class="mu">Note tes cours et tes heures d’étude. Tu reçois un rappel seulement pour les études à la maison.</p>'+(edit||!D.creneaux.length||msg?formC(edit):'<details><summary>+ Ajouter un cours ou une étude</summary>'+formC(edit)+'</details>');
if(D.classe)h+='<button type="button" class="lnk" data-a="vue" data-v="creer">Changer mes heures de cours</button>';
J.forEach(function(n,j){var L=journee(D.classe,j,D.creneaux);if(!L.length)return;
h+='<div class="edj">'+n+(D.classe?' <i class="edn">· '+libreQuand(D.classe,j)+'</i>':'')+'</div>'+L.map(function(c){return ligneC(c,!c.id?'':'<button type="button" class="lnk" data-a="mod" data-i="'+c.id+'">Modifier</button><button type="button" class="lnk" data-a="supC" data-i="'+c.id+'" aria-label="Supprimer '+E(c.matiere)+'">Supprimer</button>')}).join('')});
return h+(D.creneaux.length?'':'<p class="mu">Ton emploi du temps est vide pour le moment.</p>')}
function formC(c){c=c||{jour:D.jour,debut:'',fin:'',type:'cours',matiere:''};
return'<form class="edx" data-f="creneau"><b>'+(c.id?'Modifier le créneau':'Ajouter un créneau')+'</b><div class="edg" style="margin-top:8px"><label>Type<select name="type"><option value="cours"'+(c.type==='cours'?' selected':'')+'>Cours</option><option value="etude"'+(c.type==='etude'?' selected':'')+'>Étude à la maison</option></select></label><label>Jour<select name="jour">'+J.map(function(n,j){return'<option value="'+j+'"'+(j===c.jour?' selected':'')+'>'+n+'</option>'}).join('')+'</select></label><label>Matière<select name="matiere">'+opts(D.matieres,c.matiere)+'</select></label><label>Début<input type="time" name="debut" required value="'+E(c.debut)+'"></label><label>Fin<input type="time" name="fin" required value="'+E(c.fin)+'"></label></div><div class="row" style="margin-top:10px"><button class="btn">'+(c.id?'Enregistrer':'Ajouter')+'</button>'+(c.id?'<button type="button" class="lnk" data-a="annule">Annuler</button>':'')+'</div></form>'}

/* ---------- Agenda ---------- */
function ajoute(d,n){var t=new Date(d+'T12:00:00Z');t.setUTCDate(t.getUTCDate()+n);return t.toISOString().slice(0,10)}
function taches(){return D.agenda.concat(D.devoirs.map(function(d){return{prof:1,date:d.date,heure:'',type:'devoir',titre:d.titre,matiere:d.classe}})).sort(function(a,b){return a.date<b.date?-1:a.date>b.date?1:0})}
function ligneA(a){return'<div class="edl'+(a.fait?' ok':'')+'">'+(a.prof?'<span aria-hidden="true">📘</span>':'<input type="checkbox" data-a="fait" data-i="'+a.id+'"'+(a.fait?' checked':'')+' aria-label="Fait : '+E(a.titre)+'">')+'<div class="inf"><b>'+E(a.titre)+'</b><small>'+(a.prof?'Devoir donné par ton professeur':TY[a.type])+(a.matiere?' · '+E(a.matiere):'')+' · '+E(dateFr(a.date))+(a.heure?' à '+H(a.heure):'')+' ('+dans(a.date)+')</small></div>'+(a.prof?'':'<button type="button" class="lnk" data-a="supA" data-i="'+a.id+'" aria-label="Supprimer '+E(a.titre)+'">Supprimer</button>')+'</div>'}
function vEpreuves(){var T=D.epreuves,K=Object.keys(T);return K.length?'<details><summary>Durée des épreuves'+(D.niveau==='3e'?' du BEPC':' de ta série')+'</summary><div class="edt2">'+K.sort(function(a,b){return T[b]-T[a]}).map(function(m){return'<span>'+E(m)+'</span><b>'+du(T[m])+'</b>'}).join('')+'</div></details>':''}
/* examen blanc : on ouvre celui qui existe déjà dans Jetson AI, avec l'examen, la matière et la vraie durée déjà choisis. L'élève appuie lui-même sur « Commencer l'examen ». */
function vBlanc(s){var b=s.blanc;return'<h3 style="margin-top:4px">Examen blanc : '+E(s.matiere)+'</h3>'+(msg?'<p class="err" role="alert">'+E(msg)+'</p>':'')+'<p class="edm"><b>'+du(b.duree)+', comme le jour de l’épreuve</b><br>De '+H(b.debut)+' à '+H(b.fin)+'</p>'+(s.fini?'<p><b>✓ Bravo, tu as fait ton examen blanc.</b> Repose-toi bien.</p>':'<div class="edx"><b>Avant de commencer</b><ol><li>Installe-toi au calme, avec tes feuilles, ta montre et de l’eau.</li><li>Ferme tes cahiers et mets le téléphone en silencieux.</li><li>Lis tout le sujet, puis commence par l’exercice que tu réussis le mieux.</li><li>Garde 15 minutes à la fin pour relire.</li></ol><p class="mu">Jetson AI compose le sujet, puis corrige ta copie. Cela utilise tes crédits, comme d’habitude.</p></div>')+'<div class="row">'+(s.fini?'':'<button type="button" class="btn" data-a="blanc">Ouvrir l’examen blanc</button><button type="button" class="btn o" data-a="fini">J’ai terminé</button>')+'<button type="button" class="lnk" data-a="retour">Retour à mon emploi du temps</button></div>'}
function ouvrirBlanc(s){var b=document.querySelector('#md [data-m="blanc"]');if(!b){msg='Ouvre « Examen blanc » dans le menu des modes.';dessiner();return}
b.click();setTimeout(function(){var ok=[['bx',s.blanc.examen,s.blanc.examen],['bm',s.matiere,s.matiere],['bt',String(s.blanc.duree),du(s.blanc.duree)]].every(function(x){var e=document.querySelector('#ms #'+x[0]);if(!e)return false;
if(![].some.call(e.options,function(o){return o.value===x[1]})){var o=document.createElement('option');o.value=x[1];o.textContent=x[2];e.appendChild(o)}e.value=x[1];return true});
if(!ok){msg='Ouvre « Examen blanc » dans le menu des modes, puis choisis '+s.matiere+'.';dessiner();return}fermer();var g=document.querySelector('#ms #bl');if(g)g.focus()},120)}
function vMode(){/* mode composition : révisions en plus pendant les deux semaines avant */
var M=D.mode;if(!M.date)return'';
var h='<div class="edx"><b>🎯 Mode composition</b><p>'+E(M.titre)+' : '+E(dateFr(M.date))+' ('+dans(M.date)+').</p>',b=function(s,t){return'<button type="button" class="lnk" data-a="sans" data-i="'+s+'">'+t+'</button>'};
if(M.sans)return h+'<p class="mu">Tu as choisi de ne pas ajouter de révisions.</p>'+b(0,'Remettre les révisions')+'</div>';
if(M.manque)return h+'<p class="mu">'+(M.manque==='place'?'Je n’ai pas trouvé de moment libre pour ajouter des révisions. Garde bien ton programme du soir.':'Pour ajouter tes révisions, je dois savoir quand tu as cours et quand tu étudies.')+'</p>'+(M.manque==='place'?'':'<button type="button" class="btn" data-a="vue" data-v="creer">Créer mon programme</button>')+'</div>';
var R=M.revisions.filter(function(c){return D.finis.indexOf(c.id)<0});
return h+'<p class="mu">'+(M.actif?'Ces révisions de 45 minutes s’ajoutent quand tu n’as pas cours. Après la composition, ton programme redevient normal.':'Tes révisions commencent le '+E(dateFr(M.revisions[0].date))+'.')+'</p><details'+(M.actif?' open':'')+'><summary>Révisions en plus ('+R.length+')</summary>'+R.map(function(c){return'<div class="edl et"><div class="inf"><b>'+(c.blanc?'📝 Examen blanc : ':'')+E(c.matiere)+'</b><small>'+E(dateFr(c.date))+', '+H(c.debut)+' – '+H(c.fin)+(c.blanc?' ('+du(mn(c.fin)-mn(c.debut))+')':'')+'</small></div><button type="button" class="lnk" data-a="rnon" data-i="'+c.id+'" aria-label="Enlever la révision : '+E(c.matiere)+', '+E(dateFr(c.date))+'">Enlever</button></div>'}).join('')+'</details>'+vEpreuves()+b(1,'Je ne veux pas de révisions en plus')+'</div>'}
function vAgenda(){
var T=taches(),av=T.filter(function(a){return a.date>=D.aujourdhui}),pa=T.filter(function(a){return a.date<D.aujourdhui});
return'<p class="mu">Note tes devoirs et tes compositions. Tu reçois un rappel la veille à 18h, et aussi une semaine avant pour une composition ou un examen.</p>'+vMode()+'<form class="edx" data-f="agenda"><div class="edg"><label>Type<select name="type">'+Object.keys(TY).map(function(k){return'<option value="'+k+'">'+TY[k]+'</option>'}).join('')+'</select></label><label>Date<input type="date" name="date" required min="'+D.aujourdhui+'"></label><label>Heure (si tu la connais)<input type="time" name="heure"></label><label>Matière<select name="matiere"><option value="">Aucune ou toutes</option>'+opts(D.matieres)+'</select></label></div><label style="margin-top:10px">Ce qu’il y a à faire<input name="titre" required maxlength="100" placeholder="Ex. : exercices 3 et 4 page 52"></label><div class="row" style="margin-top:10px"><button class="btn">Ajouter à mon agenda</button></div></form>'+
(av.length?av.map(ligneA).join(''):'<p class="mu">Rien à venir.</p>')+(pa.length?'<h3>Déjà passé</h3>'+pa.map(ligneA).join(''):'')}

/* ---------- Créer mon programme ---------- */
var cniv='';function gr(n){return D.grilles[n]||{coefs:{},imp:{},mat:D.matieres}}
function vCreer(){
if(prop)return vProp();
var nv=cniv&&D.grilles[cniv]?cniv:D.niveau,G=gr(nv),L=G.mat.filter(function(m){return['EPS','Musique','Arts plastiques','Informatique-TIC'].indexOf(m)<0});
var lyc=/^(2nde|1ère|Terminale)/.test(nv),col=!!G.coefs.CO,SE=nv==='2nde'?['A','C']:['A1','A2','C','D'],s0=nv==='2nde'&&D.serie[0]==='A'?'A':D.serie,se=col?'CO':G.coefs[s0]?s0:'',im=se?G.imp[se]:[],co=se&&G.coefs[se]||{},lv=D.creneaux.some(function(c){return c.matiere==='Allemand'})?'Allemand':'Espagnol',base=se?Object.keys(co).filter(function(m){return LV.indexOf(m)<0||m===lv}):['Mathématiques','Français','Physique-Chimie','SVT','Histoire-Géographie','Anglais','Philosophie'],lv2='<label class="edv"'+(co.Espagnol?'':' hidden')+'>Ma 2e langue<select name="lv2">'+opts(LV,lv)+'</select></label>',sel=function(n,v){return'<select name="'+n+'">'+[30,45,60,80,90].map(function(x){return'<option value="'+x+'"'+(x===v?' selected':'')+'>'+du(x)+'</option>'}).join('')+'</select>'};
return'<p>Réponds à ces questions : je te propose un programme d’étude équilibré. Tu pourras tout changer après.</p><form data-f="proposer">'+(D.candidat?'':'<h3>Quelle est ta classe ?</h3><p class="mu">Les matières et leurs coefficients sortent tout seuls.</p><div class="edg"><label>Ma classe<select name="niveau">'+Object.keys(D.grilles).map(function(x){return'<option'+(x===nv?' selected':'')+'>'+x+'</option>'}).join('')+'</select></label></div>')+vClasse()+'<h3>3. Quels jours peux-tu étudier à la maison ?</h3><div class="edc">'+JC.map(function(n,j){return'<label><input type="checkbox" name="jours" value="'+j+'"'+(j<(lyc||col?6:5)?' checked':'')+'>'+n+'</label>'}).join('')+
'</div><h3>4. Le soir, à quelle heure ?</h3><div class="edg"><label>Je commence à<input type="time" name="heure" required value="19:00"></label><label>Matières par jour<select name="par"><option>1</option><option selected>2</option><option>3</option></select></label></div>'+
(lyc?'<h3>5. Quelle est ta série ?</h3><p class="mu">Ton temps d’étude suit les coefficients de ta série.</p><div class="edg"><label>Ma série<select name="serie"><option value="">Choisis ta série…</option>'+(se==='A'&&nv!=='2nde'?['A']:[]).concat(SE).map(function(x){return'<option value="'+x+'"'+(x===se?' selected':'')+'>Série '+x+(x==='A'&&nv!=='2nde'?' (A1 ou A2 ?)':'')+'</option>'}).join('')+'</select></label>'+lv2+'</div>':co.Espagnol?'<h3>5. Quelle est ta 2e langue ?</h3><div class="edg">'+lv2+'</div>':'')+'<h3>6. Quelles matières veux-tu travailler ?</h3><div class="edc">'+L.map(function(m){return'<label><input type="checkbox" name="matieres" value="'+E(m)+'"'+(base.indexOf(m)>=0?' checked':'')+'>'+E(m)+coef(co[m])+'</label>'}).join('')+
'</div><h3>7. Lesquelles sont les plus importantes ?</h3><p class="mu">Elles ont les séances les plus longues.'+(lyc?' Ce sont les plus gros coefficients de ta série.':col?' Ce sont les plus gros coefficients de ta classe.':'')+'</p>'+'<div class="edc" style="margin-top:10px">'+L.map(function(m){return'<label><input type="checkbox" name="importantes" value="'+E(m)+'"'+(im.indexOf(m)>=0?' checked':'')+'>'+E(m)+coef(co[m])+'</label>'}).join('')+'</div>'+
'<h3>8. Combien de temps ?</h3><p class="mu">Conseil : '+(lyc?'1 h 20':'1 h')+' pour une matière importante (20 min de leçon, puis '+(lyc?'1 h':'40 min')+' d’exercices ou de travail écrit), 15 min de repos, puis 45 min pour une autre matière.</p><div class="edg"><label>Matière importante'+sel('imp',lyc?80:60)+'</label><label>Autre matière'+sel('autre',45)+'</label><label>Repos entre les deux<select name="pause"><option value="10">10 minutes</option><option value="15" selected>15 minutes</option><option value="20">20 minutes</option><option value="30">30 minutes</option><option value="0">Grande pause (repas, repos…)</option></select></label><label>Je commence par<select name="dabord"><option value="imp">Une importante</option><option value="autre">Une autre</option></select></label><label class="edr" hidden>Je reprends à<input type="time" name="reprise" value="22:10"></label></div>'+'<h3>9. Lesquelles sont difficiles pour toi ?</h3><p class="mu">Elles auront plus de temps.'+(D.faibles.length?' J’ai coché '+E(D.faibles.join(', '))+' d’après tes notes.':'')+'</p><div class="edc">'+L.map(function(m){return'<label><input type="checkbox" name="difficiles" value="'+E(m)+'"'+(D.faibles.indexOf(m)>=0||D.notees.indexOf(m)<0&&D.difficiles.indexOf(m)>=0?' checked':'')+'>'+E(m)+'</label>'}).join('')+'</div><div class="row" style="margin-top:18px"><button class="btn">Voir mon programme</button></div></form>'}
function vProp(){
var h='<p><b>'+(prop.notes?'Voici ton programme adapté à tes notes.':'Voici ton programme.')+'</b> Garde-le, ou reviens changer tes réponses.</p>',tt={},K=gr((prop.choix&&prop.choix.rep.niveau)||D.niveau).coefs[prop.serie]||{};prop.creneaux.forEach(function(c){tt[c.matiere]=(tt[c.matiere]||0)+mn(c.fin)-mn(c.debut)});
h+='<div class="edx"><b>Ton temps par semaine</b><div class="edt2">'+Object.keys(tt).sort(function(a,b){return(K[b]||0)-(K[a]||0)||tt[b]-tt[a]}).map(function(m){return'<span>'+E(m)+coef(K[m])+'</span><b>'+du(tt[m])+'</b>'}).join('')+'</div></div>';
J.forEach(function(n,j){var L=journee(prop.classe,j,prop.creneaux.concat(D.creneaux.filter(function(c){return c.type==='cours'})));if(L.length)h+='<div class="edj">'+n+(prop.classe?' <i class="edn">· '+libreQuand(prop.classe,j)+'</i>':'')+'</div>'+L.map(function(c){return ligneC(c)}).join('')});
if(prop.oubli.length)h+='<p class="mu">Il n’y a pas assez de place cette semaine pour : '+E(prop.oubli.join(', '))+'. Ajoute un jour ou une matière par jour pour tout mettre.</p>';
if(prop.inegal&&prop.inegal.length&&!prop.oubli.length)h+='<p class="mu">Avec ce nombre de jours, '+E(prop.inegal.join(' et '))+(prop.inegal.length>1?' ont':' a')+' un peu moins de temps qu’une autre matière de même coefficient. Ajoute ou enlève un jour pour équilibrer.</p>';
if(prop.conflits.length)h+='<p class="mu">Certaines études ne tiennent pas le '+E(prop.conflits.join(', le '))+', à cause de tes cours.</p>';
if(D.creneaux.some(function(c){return c.type==='etude'}))h+='<p class="mu">Ce programme remplacera tes heures d’étude actuelles. Tes cours ne changent pas.</p>';
return h+'<div class="row" style="margin-top:14px"><button type="button" class="btn" data-a="garder">Garder ce programme</button><button type="button" class="btn o" data-a="refaire">Changer mes réponses</button></div>'}

/* ---------- Étudier sans connexion (A12) ---------- */
var OFF=false,LOC=false,SAC=null,SORT=null,LEC={},HB=null,lect=null,sync1=0,synT=0,essai=0,hm2='',base=null;
/* petite armoire du téléphone (IndexedDB) */
function armoire(){if(base)return base;base=new Promise(function(ok,non){try{var q=indexedDB.open('jetson_edt',1);q.onupgradeneeded=function(){q.result.createObjectStore('kv')};q.onsuccess=function(){ok(q.result)};q.onerror=function(){non(q.error)}}catch(e){non(e)}});base.catch(function(){base=null});return base}
function kv(mode,f){return armoire().then(function(d){return new Promise(function(ok,non){var t=d.transaction('kv',mode),r=f(t.objectStore('kv'));t.oncomplete=function(){ok(r&&r.result)};t.onerror=t.onabort=function(){non(t.error)}})})}
function lire(k){return kv('readonly',function(s){return s.get(k)}).catch(function(){return null})}
function ecrire(k,v){return kv('readwrite',function(s){return s.put(v,k)})}
function oublier(k){return kv('readwrite',function(s){return s.delete(k)}).catch(function(){})}
function vider(){PLUS=null;CAND=0;if(window.JetsonLibre)window.JetsonLibre.oublier();inv=null;invDit='';if(X('edpar'))X('edpar').remove();CH=null;chMot='';chGarder();chServeur();SAC=null;LEC={};SORT={seances:[],agenda:[]};OFF=LOC=false;barre();return kv('readwrite',function(s){return s.clear()}).catch(function(){})}
var pret=Promise.all([lire('sac'),lire('sortie'),lire('index')]).then(function(r){SAC=r[0]||null;SORT=r[1]||{seances:[],agenda:[]};LEC=r[2]||{}});
function garderSortie(){return ecrire('sortie',SORT).catch(function(){})}
function ko(n){return n<1024*1024?Math.max(1,Math.round(n/1024))+' Ko':(n/1048576).toFixed(1).replace('.',',')+' Mo'}
function utc(){var t=new Date();return{t:t.getTime()/1000,jour:t.toISOString().slice(0,10),j:(t.getUTCDay()+6)%7,h:t.toISOString().slice(11,16)}}
/* envoie ce qui a été fait sans réseau, puis remplit le sac. Rien n'est retéléchargé si rien n'a changé. */
function synchro(force){
if(!window.S||!window.S.u||role()!=='eleve')return Promise.resolve(false);
if(sync1)return sync1;if(!force&&Date.now()-synT<6e4)return Promise.resolve(true);
sync1=pret.then(function(){var n=SORT.seances.length,m=SORT.agenda.length;if(!n&&!m)return true;
return net('/api/edt/sync',{seances:SORT.seances.slice(0,60),agenda:SORT.agenda.slice(0,60)}).then(function(x){if(!x.ok)return false;SORT.seances.splice(0,Math.min(n,60));SORT.agenda.splice(0,Math.min(m,60));return garderSortie().then(function(){return true})})})
.then(function(ok){if(!ok)return false;return net('/api/edt/hors?h='+(SAC?SAC.h:'')).then(function(x){if(!x.ok)return false;synT=Date.now();
var j=x.j,s=j.pareil?SAC:j;if(!s)return false;s.vu=utc().jour+'T'+utc().h;var autre=SAC&&SAC.uid!==s.uid;
return(autre?kv('readwrite',function(o){return o.clear()}):Promise.resolve()).then(function(){if(autre){LEC={};SORT={seances:[],agenda:[]}}SAC=s;return ecrire('sac',s)}).then(coquille).then(function(){return prendre(voulues(),false)}).then(function(){return true})})})
.catch(function(){return false}).then(function(r){sync1=0;return r});return sync1}
/* la page et ce fichier doivent aussi être dans le téléphone, sinon Jetson AI ne s'ouvre pas sans réseau */
function coquille(){if(!('caches' in window)||!navigator.serviceWorker)return;return Promise.race([navigator.serviceWorker.ready,new Promise(function(ok){setTimeout(ok,4000)})]).then(function(){return Promise.all(['/','/emploi-du-temps.js'].concat(PLUS?['/candidat-libre.js']:[]).map(function(u){return caches.match(u).then(function(m){return m||caches.keys().then(function(k){return k.length?caches.open(k[0]).then(function(c){return c.add(u)}):0})})}))}).catch(function(){})}
function eco(){try{return localStorage.getItem('edt_eco')==='1'}catch(e){return false}}
function voulues(){if(eco()||!SAC)return[];return SAC.lecons.filter(function(l){return(l.auto&&!(LEC[l.id]&&LEC[l.id].non)||LEC[l.id]&&LEC[l.id].h)&&(!LEC[l.id]||LEC[l.id].h!==l.h)})}
function prendre(L,dit){var i=0,ko1=0;function un(){if(i>=L.length)return ecrire('index',LEC).then(function(){return ko1});var l=L[i++];if(dit)dit(i,L.length);
return net('/api/edt/lecon?id='+encodeURIComponent(l.id)).then(function(x){if(!x.ok){ko1++;return x.net?ecrire('index',LEC).then(function(){return L.length}):un()}return ecrire('lecon:'+l.id,x.j).then(function(){LEC[l.id]={h:x.j.h,o:l.o};return un()})})}
return un()}
/* un appel au réseau ; 9 secondes au plus pour une lecture quand un sac existe */
function net(u,b,lim){var c=window.AbortController&&!b&&SAC?new AbortController():null,t=c&&setTimeout(function(){c.abort()},lim||9000);
return fetch(u,{method:b?'POST':'GET',credentials:'same-origin',signal:c?c.signal:undefined,headers:{'Content-Type':'application/json'},body:b?JSON.stringify(b):undefined}).then(function(r){return r.json().then(function(j){return{ok:r.ok,s:r.status,j:j}})}).catch(function(){return{ok:false,net:true,j:{error:'Connexion au serveur impossible. Réessaie.'}}}).then(function(x){if(t)clearTimeout(t);return x})}
/* le tableau du sac, remis à la date et à l'heure du téléphone */
function duSac(){var u=utc(),T=JSON.parse(JSON.stringify(SAC.tableau)),lun=ajoute(u.jour,-u.j),faites=SORT.seances.filter(function(x){return x.fin});
var memeJour=T.aujourdhui===u.jour,memeSem=ajoute(T.aujourdhui,-T.jour)===lun;
if(!memeJour){T.finis=[]}if(!memeSem){T.semaine.faites=0;T.semaine.prevues=T.creneaux.filter(function(c){return c.type==='etude'}).length}
T.aujourdhui=u.jour;T.jour=u.j;T.heure=u.h;
faites.forEach(function(x){if(x.jour===u.jour&&T.finis.indexOf(x.cr)<0)T.finis.push(x.cr);if(x.jour>=lun)T.semaine.faites++});
SORT.agenda.forEach(function(a){T.agenda.forEach(function(b){if(b.id===a.id)b.fait=a.fait})});
T.mode.revisions=T.mode.revisions.filter(function(r){return r.date>=u.jour});if(T.objectif&&T.objectif.date){T.objectif.jours=Math.round((new Date(T.objectif.date)-new Date(u.jour))/864e5);if(T.objectif.jours<0)T.objectif.manque='passe'}T.devoirs=T.devoirs.filter(function(d){return d.date>=u.jour});if(T.mode.date&&T.mode.date<u.jour)T.mode={actif:0,revisions:T.mode.revisions};
return T}
function dueSac(){if(!SAC)return null;var T=duSac(),n=mn(T.heure),R=T.mode.revisions.filter(function(r){return r.date===T.aujourdhui}),L=(R.some(function(r){return r.blanc})?R:T.creneaux.concat(R)).filter(function(c){return c.type==='etude'&&c.jour===T.jour&&T.finis.indexOf(c.id)<0&&mn(c.debut)<=n&&n<=mn(c.fin)+120}).sort(PAR);return L.length?L[L.length-1]:null}
function quandSac(){if(!SAC)return'';var v=SAC.vu||SAC.fait;return dateFr(v.slice(0,10))+' à '+H(v.slice(11,16))}
function passerOff(){if(!SAC)return false;OFF=true;essai=Date.now();return true}
/* le réseau est-il revenu ? */
function retour(){if(!OFF||role()!=='eleve'||Date.now()-essai<5000)return;essai=Date.now();net('/api/edt/maintenant').then(function(x){if(x.net)return;
if(x.s===401){if(LOC)barre();return}OFF=false;if(LOC){LOC=false;barre();if(window.S&&!window.S.u&&x.ok)net('/api/me').then(function(m){if(m.ok&&!window.S.u){window.S.u=m.j.user;window.S.r=m.j.user.role;synchro(true).then(suite)}});return}
synchro(true).then(suite)});
function suite(){var f=X('edt');if(f&&f.classList.contains('on')&&!seance&&!mq&&!lect)charger()}}
/* séance prête dans le sac */
function commencerSac(b){var u=utc(),k=u.jour+'|'+b.creneau,s=SAC.seances[k],c=dueListe(b.creneau);msg='';
if(b.creneau===undefined||!s){msg=c&&c.blanc?'L’examen blanc est composé par Jetson AI : il demande la connexion.':b.creneau===undefined?'Sans connexion, choisis une séance prévue aujourd’hui, ou lis une leçon.':'Cette séance n’a pas été préparée à temps. Ouvre Jetson AI avec du réseau au moins une fois par semaine. En attendant, lis ta leçon.';dessiner();haut();return Promise.resolve()}
var o=SORT.seances.filter(function(x){return s.cle?x.cle===s.cle:x.id===s.id})[0];seance=JSON.parse(JSON.stringify(s));seance.loc=1;
if(!o&&s.cle){o={cle:s.cle,jour:u.jour,cr:b.creneau,debut:u.t,fin:0,pasvu:[]};SORT.seances.push(o);garderSortie()}
if(o){seance.exos=seance.exos.filter(function(e){return(o.pasvu||[]).indexOf(e.ref)<0});if(o.fin)seance.fini=true;sansExo()}
dessiner();haut();bandeau();return Promise.resolve()}
function dueListe(id){return D?D.creneaux.concat(D.mode.revisions).filter(function(c){return c.id===id})[0]:null}
function sansExo(){if(!seance.exos.length&&!seance.guide)seance.guide={lecon:seance.marque?seance.marque.titre:'',partie:''}}
function finirSac(){chFini();var u=utc(),s=seance,o=SORT.seances.filter(function(x){return s.cle?x.cle===s.cle:x.id===s.id})[0];
if(!o){o={id:s.id,jour:s.jour,cr:s.creneau,debut:0,fin:0};SORT.seances.push(o)}o.fin=o.fin||u.t;
/* séance ouverte avec du réseau : les corrigés sont dans le sac */
if(!s.loc){var p=Object.keys(SAC.seances).map(function(k){return SAC.seances[k]}).filter(function(x){return x.id&&x.id===s.id})[0];if(p)s.exos=JSON.parse(JSON.stringify(p.exos));else s.exos.forEach(function(e){e.r=e.r||'Le corrigé s’affichera au retour du réseau.'})}
s.fini=true;msg='';garderSortie();dessiner();haut()}
/* actions possibles sans réseau */
var LIBRES=['vue','go','fini','pasvu','retour','fait','absent','lec','lecx','lecsup','refaire','annule','bsem','edvide','reessayer'];
function refus(){msg='Cette action demande la connexion. Ton programme, tes exercices du jour et tes leçons gardées restent disponibles.';dessiner();haut()}
function clicOff(a,t,i){
if(LIBRES.indexOf(a)<0){refus();if(t.type==='checkbox')t.checked=!t.checked;return true}
if(a==='fini'){finirSac();return true}
if(a==='pasvu'){var o=SORT.seances.filter(function(x){return seance.cle?x.cle===seance.cle:x.id===seance.id})[0];if(!seance.cle||!o){refus();return true}(o.pasvu=o.pasvu||[]).push(seance.exos[i].ref);seance.exos.splice(i,1);sansExo();garderSortie();dessiner();return true}
if(a==='fait'){var f=t.checked?1:0;SORT.agenda=SORT.agenda.filter(function(x){return x.id!==i});SORT.agenda.push({id:i,fait:f});garderSortie();D=duSac();dessiner();return true}
return false}
/* bande en haut de la fenêtre */
function vOff(){var n=SORT.seances.filter(function(x){return x.fin}).length;return OFF?'<p class="edm edof" role="status"><b>Sans connexion</b><br>Tu utilises ce qui est gardé dans ton téléphone (mis à jour '+E(quandSac())+').'+(n?' '+n+' séance'+(n>1?'s':'')+' à envoyer au retour du réseau.':'')+' <button type="button" class="lnk" data-a="reessayer">Réessayer</button></p>':''}
/* page d'accueil sans réseau : une barre pour entrer dans l'étude */
function barre(){var o=X('edo');if(!SAC||role()&&!LOC||!OFF){if(o)o.remove();return}if(o)return;o=document.createElement('div');o.id='edo';o.setAttribute('role','status');o.innerHTML='<span><b>Pas de connexion ?</b><br>'+(SAC.prenom?E(SAC.prenom)+', ton':'Ton')+' programme et tes leçons sont dans ce téléphone.</span><button type="button" class="btn">Étudier sans connexion</button>';
o.querySelector('button').onclick=function(){LOC=true;OFF=true;if(SAC.tableau.candidat)charge18(function(L){L.activer();ouvrir('jour')});else ouvrir('jour')};document.body.appendChild(o)}
function guetter(){pret.then(function(){if(!SAC||window.S&&window.S.u)return;net('/api/edt/maintenant',null,5000).then(function(x){if(window.S&&window.S.u)return;if(x.net){OFF=true;barre()}else if(!LOC){OFF=false;barre()}})})}
/* onglet « Sans connexion » */
function vHors(){
if(!('indexedDB' in window))return'<p>Ce navigateur ne permet pas de garder les leçons dans le téléphone.</p>';
if(!SAC){if(!OFF)synchro(true).then(function(r){if(vue==='hors'&&!seance)r?dessiner():(X('edc').innerHTML='<p class="err">Impossible de préparer le téléphone. Vérifie ta connexion et la place libre.</p>')});return'<p class="mu">Préparation de ton téléphone…</p>'}
var u=utc(),nb=Object.keys(SAC.seances).filter(function(k){return k.slice(0,10)>=u.jour}).length,fin=Object.keys(SAC.seances).sort().pop(),G=SAC.lecons.filter(function(l){return LEC[l.id]&&LEC[l.id].h}),pd=G.reduce(function(s,l){return s+l.o},0),M=[];
SAC.lecons.forEach(function(l){if(M.indexOf(l.matiere)<0)M.push(l.matiere)});var reste=SAC.lecons.filter(function(l){return!(LEC[l.id]&&LEC[l.id].h)}),rp=reste.reduce(function(s,l){return s+l.o},0);
var h='<div class="edx"><b>✓ Ton téléphone est prêt</b><div class="edt2"><span>Mon programme</span><b>gardé</b><span>Séances prêtes, avec les corrigés</span><b>'+nb+'</b><span>Leçons gardées</span><b>'+G.length+'</b></div><p class="mu">Mis à jour '+E(quandSac())+'.'+(fin&&nb?' Tes exercices sont prêts jusqu’au '+E(dateFr(fin.slice(0,10)))+'.':'')+' Ouvre Jetson AI avec du réseau au moins une fois par semaine.</p>'+(OFF?'':'<button type="button" class="btn o" data-a="maj">Mettre à jour maintenant</button>')+(hm2?'<p class="mu" role="status">'+E(hm2)+'</p>':'')+'</div>';
h+='<h3>Mes leçons</h3>'+(SAC.lecons.length?'<p class="mu">La leçon en cours et la suivante se gardent toutes seules, dès que tu dis où ta classe s’est arrêtée. Tu peux en garder d’autres.</p>':'<p class="mu">Je n’ai pas encore le texte des leçons de ta classe.</p>');
if(!OFF&&reste.length)h+='<div class="row" style="margin-bottom:10px"><button type="button" class="btn o" data-a="lectout" data-m="">Garder toutes les leçons ('+ko(rp)+')</button></div>';
h+=M.map(function(m){var L=SAC.lecons.filter(function(l){return l.matiere===m}),g=L.filter(function(l){return LEC[l.id]&&LEC[l.id].h}),r=L.filter(function(l){return g.indexOf(l)<0}),v=OFF?g:L;
return'<details class="edlc"'+(g.length&&M.length<4?' open':'')+'><summary>'+E(m)+' <i class="edn">· '+g.length+' gardée'+(g.length>1?'s':'')+' sur '+L.length+'</i></summary>'+(!OFF&&r.length?'<button type="button" class="lnk" data-a="lectout" data-m="'+E(m)+'">Garder tout ('+ko(r.reduce(function(s,l){return s+l.o},0))+')</button>':'')+
(v.length?v.map(function(l){var k=LEC[l.id]&&LEC[l.id].h;return'<div class="edl"><div class="inf"><b>'+E(l.titre)+'</b><small>'+(k?'✓ dans le téléphone':ko(l.o))+(l.auto?' · en ce moment':'')+'</small></div><div class="act"><button type="button" class="lnk" data-a="lec" data-m="'+l.id+'">Lire</button>'+(k?'<button type="button" class="lnk" data-a="lecsup" data-m="'+l.id+'" aria-label="Enlever du téléphone : '+E(l.titre)+'">Enlever</button>':'<button type="button" class="lnk" data-a="lecgarde" data-m="'+l.id+'" aria-label="Garder dans le téléphone : '+E(l.titre)+'">Garder</button>')+'</div></div>'}).join(''):'<p class="mu">Aucune leçon gardée dans cette matière.</p>')+'</details>'}).join('');
return h+'<p class="mu">Place utilisée par les leçons : '+(pd?ko(pd):'0 Ko')+' téléchargés. Quand tu te déconnectes, tout est effacé de ce téléphone.</p><label class="edck"><input type="checkbox" data-c="eco"'+(eco()?' checked':'')+'> Économiser mes mégas : ne garder aucune nouvelle leçon tout seul</label><p class="mu">Sans connexion, la notification « C’est l’heure d’étudier » n’arrive pas sur le téléphone. Le rappel s’affiche dans Jetson AI quand tu l’ouvres.</p>'}
function ouvrirLecon(id){msg='';return lire('lecon:'+id).then(function(l){if(l)return l;if(OFF){msg='Cette leçon n’est pas gardée dans ton téléphone.';return null}return api('/api/edt/lecon?id='+encodeURIComponent(id)).then(function(x){if(!x.ok){msg=x.j.error||'Erreur';return null}return x.j})}).then(function(l){lect=l;dessiner();haut()})}
function vLecture(){var l=lect,liste=0,h='<button type="button" class="lnk" data-a="lecx">Retour</button><p class="mu" style="margin:6px 0 0">'+E(l.matiere)+'</p><h3 style="margin-top:2px">'+E(l.titre)+'</h3>'+(l.scan||l.maths?'<p class="edm">'+(l.scan?'Ce texte a été lu automatiquement : il peut contenir des fautes.':'')+(l.maths?(l.scan?' ':'')+'Certaines formules et figures peuvent être mal affichées : vérifie-les dans ton cahier.':'')+'</p>':'');
return h+'<div class="edtx">'+l.t.map(function(t){return t.slice(0,2)==='# '?'<h4>'+E(t.slice(2))+'</h4>':/^[-•–*]\s?/.test(t)?'<p class="pu">'+E(t.replace(/^[-•–*]\s?/,''))+'</p>':'<p>'+E(t)+'</p>'}).join('')+'</div><button type="button" class="btn o" data-a="lecx">Retour</button>'}
function leconDe(m){if(!SAC)return null;var L=SAC.lecons.filter(function(l){return l.matiere===m&&l.auto});return L[0]||null}

/* ---------- Le chrono d'étude (A14) ---------- */
/* CH = {u, cr, m, et:[{q:'lecon'|'exercices'|'ecrit'|'pause', d:minutes}], i, fin (heure de fin de l'étape, en ms), reste (ms, si arrêté un moment)} */
var CH=null,CHT=0,AU=null,VE=null,chMot='',ETN={lecon:'Leçon',exercices:'Exercices',ecrit:'Travail écrit',pause:'Pause',travail:'Travail'},ETI={lecon:'📖',exercices:'✏️',ecrit:'✏️',pause:'☕',travail:'✏️'};
function chLire(){try{CH=JSON.parse(localStorage.getItem('edt_chrono')||'null')}catch(e){CH=null}if(CH&&(!CH.et||!CH.et[CH.i]||(!CH.reste&&Date.now()-CH.fin>4*36e5)))CH=null}
function chGarder(){try{CH?localStorage.setItem('edt_chrono',JSON.stringify(CH)):localStorage.removeItem('edt_chrono')}catch(e){}}
function chSon(){try{return localStorage.getItem('edt_son')!=='0'}catch(e){return true}}
/* le son doit être préparé pendant un appui sur l'écran, sinon le téléphone le refuse */
function chAudio(){try{var A=window.AudioContext||window.webkitAudioContext;if(!AU&&A)AU=new A();if(AU&&AU.state==='suspended')AU.resume()}catch(e){}}
function chSonne(n){if(navigator.vibrate)try{navigator.vibrate([400,150,400,150,600])}catch(e){}if(!chSon())return;chAudio();if(!AU||AU.state!=='running')return;
for(var k=0;k<(n||2);k++)[880,1109,1319].forEach(function(f,i){var t=AU.currentTime+.05+k*1.1+i*.22,o=AU.createOscillator(),g=AU.createGain();o.type='sine';o.frequency.value=f;g.gain.setValueAtTime(.0001,t);g.gain.exponentialRampToValueAtTime(.45,t+.02);g.gain.exponentialRampToValueAtTime(.0001,t+.5);o.connect(g);g.connect(AU.destination);o.start(t);o.stop(t+.55)});chSonne.n=(chSonne.n||0)+1}
/* garder l'écran allumé pendant l'étude */
function chVeille(){if(!CH||CH.reste){if(VE){try{VE.release()}catch(e){}VE=null}return}if(VE||!navigator.wakeLock||document.hidden)return;navigator.wakeLock.request('screen').then(function(v){VE=v;v.addEventListener('release',function(){VE=null})}).catch(function(){})}
/* le serveur prévient si le téléphone est en veille quand une étape finit */
function chServeur(){if(OFF||!window.S||!window.S.u)return;var L=[],t=CH&&!CH.reste?CH.fin:0;if(t)for(var k=CH.i;k<CH.et.length;k++){if(k>CH.i)t+=CH.et[k].d*6e4;L.push({t:t/1000,q:k+1<CH.et.length?CH.et[k+1].q:'fin'})}net('/api/edt/chrono',{matiere:CH?CH.m:'',etapes:L})}
function chEtapes(l,x,m){var L=[];if(l)L.push({q:'lecon',d:l},{q:SCI.indexOf(m)>=0?'exercices':'ecrit',d:x});else L.push({q:'travail',d:x});L.push({q:'pause',d:D&&D.pause_min||15});return L}
function chChoix(s){/* ta méthode : 20 minutes de leçon, puis les exercices */
var c=s.creneau?dueListe(s.creneau):null,d=c?mn(c.fin)-mn(c.debut):80,L=[[20,60],[20,40],[0,45],[0,30]],p=d>=60?[20,d-20]:[0,d];if(!L.some(function(x){return x[0]===p[0]&&x[1]===p[1]}))L.unshift(p);
return{L:L,v:p.join('|')}}
function chDemarrer(s,v){var x=v.split('|').map(Number);chAudio();chMot='';CH={u:SAC?SAC.uid:0,cr:s.creneau||0,m:s.matiere,et:chEtapes(x[0],x[1],s.matiere),i:0,fin:0,reste:0};CH.fin=Date.now()+CH.et[0].d*6e4;chSuite()}
function chSuite(){if(CH&&X('edb'))X('edb').remove();chGarder();chServeur();chVeille();chTic();if(!CHT)CHT=setInterval(chTic,500)}
function chMessage(q){var m=CH.m;if(q==='pause')return'C’est l’heure de la pause : '+CH.et[CH.i].d+' minutes. Bravo pour '+m+' !';if(q==='exercices')return'La leçon est finie. Ferme ton cahier et commence les exercices.';if(q==='ecrit')return'La leçon est finie. Ferme ton cahier et commence le travail écrit.';return''}
function chApres(){var n=utc().h,T=D||(SAC?duSac():null),L=T?T.creneaux.concat(T.mode.revisions.filter(function(r){return r.date===T.aujourdhui})).filter(function(c){return c.type==='etude'&&c.jour===T.jour&&T.finis.indexOf(c.id)<0&&c.id!==CH.cr&&c.fin>n}).sort(PAR):[];return'La pause est finie. '+(L[0]?'Ensuite : '+L[0].matiere+' à '+H(L[0].debut)+'.':T?'C’est tout pour maintenant, bravo !':'Regarde la suite de ton programme.')}
/* étape suivante, à l'heure ou à la main */
function chAvance(aLaMain){var der=CH.i>=CH.et.length-1,av=CH.fin;if(der){chMot=chApres();CH=null}else{CH.i++;CH.fin=(aLaMain?Date.now():av)+CH.et[CH.i].d*6e4;CH.reste=0;chMot=chMessage(CH.et[CH.i].q)}}
function chTic(){
if(!CH){if(CHT){clearInterval(CHT);CHT=0}chPeindre();return}
if(!CH.reste&&Date.now()>=CH.fin){var tard=Date.now()-CH.fin,n=0;while(CH&&Date.now()>=CH.fin&&n++<5)chAvance(false);
/* si le téléphone dormait depuis plus de 10 minutes, on n'envoie pas de sonnerie inutile */
if(tard<6e5)chSonne(2);chGarder();chServeur();chVeille();var f=X('edt');if(f&&f.classList.contains('on')&&(vue==='jour'||seance)&&!lect&&!mq){var y=f.querySelector('.pn').scrollTop;dessiner();f.querySelector('.pn').scrollTop=y}}
chPeindre()}
function chTemps(){var r=CH.reste||Math.max(0,CH.fin-Date.now()),s=Math.ceil(r/1000),h=Math.floor(s/3600),m=Math.floor(s%3600/60);return{t:(h?h+':'+('0'+m).slice(-2):m)+':'+('0'+s%60).slice(-2),p:1-r/(CH.et[CH.i].d*6e4)}}
function chPeindre(){var a=X('edcht'),f=X('edt'),ouvert=f&&f.classList.contains('on'),o=X('edcp');
if(CH&&a){var t=chTemps();a.textContent=t.t;var c=X('edchc');if(c)c.style.strokeDashoffset=326.7*t.p}
if((!CH&&!chMot)||ouvert||role()!=='eleve'){if(o)o.remove();return}
if(!o){o=document.createElement('button');o.id='edcp';o.type='button';o.onclick=function(){ouvrir('jour')};document.body.appendChild(o)}
var x=CH?ETI[CH.et[CH.i].q]+' '+chTemps().t+(CH.reste?' (arrêté)':''):'⏱ '+chMot;if(o.textContent!==x){o.textContent=x;o.setAttribute('aria-label',CH?'Chrono : '+ETN[CH.et[CH.i].q]:x)}}
/* le panneau, dans la séance et dans « Aujourd'hui » */
function vChrono(s){
var mot=chMot?'<p class="edm" role="status"><b>⏱ '+E(chMot)+'</b></p>':'';
if(!CH||s&&(CH.m!==s.matiere||CH.cr!==(s.creneau||0))){if(!s||s.fini||s.blanc)return CH?'':mot;var k=chChoix(s);
return mot+'<div class="edx edch0"><b>⏱ Mon chrono</b><div class="row" style="margin-top:8px"><label>Ma méthode<select id="edchv">'+k.L.map(function(x){return'<option value="'+x.join('|')+'"'+(x.join('|')===k.v?' selected':'')+'>'+(x[0]?du(x[0])+' de leçon, '+du(x[1])+' '+(SCI.indexOf(s.matiere)>=0?'d’exercices':'de travail écrit'):du(x[1])+' de travail')+'</option>'}).join('')+'</select></label><button type="button" class="btn" data-a="chgo">Démarrer</button></div><p class="mu">Puis '+(D&&D.pause_min||15)+' minutes de pause. Le téléphone sonne à chaque étape.'+(CH?' Ton autre chrono ('+E(CH.m)+') s’arrêtera.':'')+'</p></div>'}
var e=CH.et[CH.i],t=chTemps();
return mot+'<div class="edx edch"><div class="edchr"><svg viewBox="0 0 120 120" aria-hidden="true"><circle cx="60" cy="60" r="52"></circle><circle id="edchc" class="p'+(e.q==='pause'?' z':'')+'" cx="60" cy="60" r="52" style="stroke-dashoffset:'+326.7*t.p+'"></circle></svg><div><b id="edcht" role="timer">'+t.t+'</b><small>'+(CH.reste?'Arrêté':ETN[e.q])+'</small></div></div><div class="edchl"><b>'+E(CH.m)+'</b><ol>'+CH.et.map(function(y,i){return'<li'+(i===CH.i?' aria-current="step"':i<CH.i?' class="f"':'')+'>'+(i<CH.i?'✓ ':'')+ETN[y.q]+' : '+du(y.d)+'</li>'}).join('')+'</ol></div>'+
'<div class="row edchb"><button type="button" class="btn o" data-a="chpause">'+(CH.reste?'Reprendre':'Arrêter un moment')+'</button><button type="button" class="btn o" data-a="chplus">+ 5 min</button><button type="button" class="btn o" data-a="chsuiv">'+(CH.i<CH.et.length-1?'Étape suivante':'Finir la pause')+'</button><button type="button" class="lnk" data-a="chstop">Quitter le chrono</button></div><label class="edck"><input type="checkbox" data-c="son"'+(chSon()?' checked':'')+'> Sonner à chaque étape</label>'+(!s&&CH.cr?'<button type="button" class="lnk" data-a="go" data-i="'+CH.cr+'">Ouvrir ma séance</button>':'')+
'<p class="mu">Garde Jetson AI ouvert et monte le volume : l’écran reste allumé.'+(OFF?' Sans connexion, le chrono ne sonne pas si l’écran s’éteint.':' Si l’écran s’éteint, tu reçois une notification.')+'</p></div>'}
/* séance finie avant l'heure : la pause commence */
function chFini(){if(CH&&seance&&CH.m===seance.matiere&&CH.cr===(seance.creneau||0)&&CH.et[CH.i].q!=='pause'){CH.i=CH.et.length-1;CH.reste=0;CH.fin=Date.now()+CH.et[CH.i].d*6e4;chMot='Bravo, séance finie ! Ta pause de '+CH.et[CH.i].d+' minutes commence.';chSuite()}}
function chClic(a){
if(a==='chgo')chDemarrer(seance,X('edchv').value);
else if(!CH)return;
else if(a==='chpause'){chAudio();if(CH.reste){CH.fin=Date.now()+CH.reste;CH.reste=0}else CH.reste=Math.max(1000,CH.fin-Date.now());chSuite()}
else if(a==='chplus'){if(CH.reste)CH.reste+=3e5;else CH.fin+=3e5;CH.et[CH.i].d+=5;chMot='';chSuite()}
else if(a==='chsuiv'){chAudio();chAvance(true);chSuite()}
else if(a==='chstop'){CH=null;chMot='';chSuite()}
dessiner()}

/* ---------- Mon objectif BAC ou BEPC (A15) ---------- */
function pl(n,m){return n+' '+m+(n>1?'s':'')}
function vObj(){var O=D.objectif;if(!O)return'';var n=O.examen+' '+O.an,h='',F=function(ouvre){return'<details'+(ouvre?' open':'')+'><summary>'+(O.date?'Changer la date':'Date des épreuves')+'</summary><form data-f="odate"><div class="edg"><label>Premier jour des épreuves écrites<input type="date" name="date" min="'+ajoute(D.aujourdhui,1)+'" value="'+E(O.date||'')+'" required></label></div><div class="row" style="margin-top:10px"><button class="btn o">Enregistrer</button>'+(O.date&&!O.officielle?'<button type="button" class="lnk" data-a="ooff">Revenir à la date officielle</button>':'')+'</div></form></details>'};
if(O.manque==='serie')return'<p>Dis-moi d’abord ta série : Jetson AI choisit alors tes leçons.</p><button type="button" class="btn" data-a="vue" data-v="creer">Choisir ma série</button>';
if(O.manque)return'<p>'+(O.manque==='passe'?'Les épreuves sont passées. Bravo pour ton travail cette année !':'Je n’ai pas encore la date du '+E(n)+'. Demande-la à ton école, puis écris-la ici.')+'</p>'+F(true);
var S=O.semaine,rs=Math.max(0,S.but-S.faites),av=O.finies-O.attendu;
h+='<div class="edx edob1"><div><small class="mu">'+E(n)+'</small><div class="edbig">'+O.jours+'<small> jour'+(O.jours>1?'s':'')+'</small></div><small>avant les épreuves écrites, le '+E(dateFr(O.date))+(O.officielle?' (date officielle)':'')+'</small></div><div><small class="mu">Leçons finies</small><div class="edbig">'+O.finies+'<small> sur '+O.total+'</small></div><small>'+(O.reste?'il en reste '+O.reste:'tout est fini !')+'</small></div><span class="edba edn0" role="img" aria-label="'+O.finies+' leçons finies sur '+O.total+'"><i style="width:'+(O.total?O.finies/O.total*100:0)+'%"></i></span></div>';
if(!O.commence)h+='<p class="edm"><b>Commence par ici</b><br>Dis où ta classe s’est arrêtée, et coche les leçons déjà faites. Sinon je crois que tu n’as rien commencé. <button type="button" class="lnk" data-a="vue" data-v="lecons">Où j’en suis</button></p>';
if(!O.reste)h+='<div class="edx"><b>✓ Toutes tes leçons sont finies.</b><p>Maintenant, révise et fais des examens blancs.</p></div>';
else{h+='<div class="edx"><b>Pour être prêt à temps</b>'+(O.trop?'<p>Il reste '+pl(O.reste,'leçon')+' et '+(O.semaines>=1?'environ '+pl(Math.round(O.semaines),'semaine')+' de cours':'moins d’une semaine de cours')+'. Tout finir serait trop. Commence par les matières à gros coefficient, et demande à tes professeurs les leçons les plus importantes.</p>':'<p>Finis <b>'+pl(O.rythme,'leçon')+' par semaine</b>. Tu auras tout fini le '+E(dateFr(O.cible))+', et il te restera du temps pour réviser. Les congés ne comptent pas.</p>'+(O.commence?'<p class="mu">'+(av>0?'Tu es en avance de '+pl(av,'leçon')+'. Bravo !':av===0?'Tu es à l’heure.':'À cette date, il faudrait environ '+pl(O.attendu,'leçon')+'. Il t’en manque '+(-av)+', c’est rattrapable avec ce rythme. Si ta classe est en retard elle aussi, parles-en à ton professeur.')+'</p>':''))+'</div>';
h+='<h3>Cette semaine</h3>'+(S.conges?'<p class="mu">C’est les congés : aucune leçon à finir. Repose-toi, ou prends un peu d’avance.</p>':'<p><b>'+S.faites+' leçon'+(S.faites>1?'s':'')+' finie'+(S.faites>1?'s':'')+' sur '+S.but+'.</b> '+(rs?'':'Objectif de la semaine atteint, bravo !')+'</p>'+O.plan.map(function(p){return'<div class="edl et"><div class="inf"><b>'+E(p.matiere)+'</b><small>'+(p.id?E(p.titre):'La prochaine leçon de ton cahier')+'</small></div><div class="act">'+(p.id&&SAC&&SAC.lecons.some(function(l){return l.id===p.id})?'<button type="button" class="lnk" data-a="lec" data-m="'+p.id+'" aria-label="Lire : '+E(p.titre)+'">Lire</button>':'')+'<button type="button" class="btn o" data-a="'+(p.id?'ofin':'oplus')+'" data-m="'+E(p.id||p.matiere)+'" aria-label="J’ai fini : '+E(p.matiere)+(p.titre?', '+E(p.titre):'')+'">J’ai fini</button></div></div>'}).join(''))}
if(D.omot)h+='<p class="mu" role="status">'+E(D.omot.t)+' <button type="button" class="lnk" data-a="oannule" data-m="'+E(D.omot.id)+'">Annuler</button></p>';
h+='<h3>Mes matières</h3>'+O.matieres.map(function(m){var b=m.total?m.finies/m.total*100:0;
return'<details class="edl2"><summary><span class="edl2t"><b>'+E(m.matiere)+'</b>'+coef(m.k)+'</span><b class="edl2n">'+(m.total?m.finies+' / '+m.total:'À compléter')+'</b><span class="edba edn0" aria-hidden="true"><i style="width:'+b+'%"></i></span></summary>'+
(m.saisi?'<form data-f="ocompte" data-m="'+E(m.matiere)+'"><p class="mu">Je n’ai pas encore toute la liste des leçons de cette matière. Demande le nombre à ton professeur, ou compte dans ton livre.</p><div class="edg"><label>Leçons dans l’année<input type="number" name="total" min="1" max="60" required value="'+(m.total||'')+'"></label><label>Leçons finies<input type="number" name="finies" min="0" max="60" required value="'+(m.total?m.finies:'')+'"></label></div><button class="btn o" style="margin:10px 0">Enregistrer</button></form>':
(m.suite.length?'<p class="mu">Il en reste '+(m.total-m.finies)+'. Les prochaines :</p><ul>'+m.suite.map(function(s){return'<li>'+E(s.t)+(s.f?' ('+E(s.f)+')':'')+'</li>'}).join('')+'</ul>':'<p><b>✓ Toutes les leçons sont finies.</b></p>')+'<button type="button" class="lnk" data-a="mmaj" data-m="'+E(m.matiere)+'" data-v="">Mettre à jour mes leçons</button>')+'</details>'}).join('');
if(!O.agenda)h+='<div class="edx"><b>Réviser avant le '+E(O.examen)+'</b><p>Ajoute l’examen à ton agenda : des révisions et des examens blancs s’ajoutent pendant les deux semaines avant.</p><button type="button" class="btn o" data-a="oagenda">Ajouter à mon agenda</button></div>';
return h+F(false)}
/* petit rappel dans « Aujourd'hui » */
function vObjJour(){var O=D.objectif;if(!O||O.manque)return'';var S=O.semaine;return'<p class="edm"><b>🎓 '+E(O.examen)+' dans '+pl(O.jours,'jour')+'</b><br>'+(!O.reste?'Toutes tes leçons sont finies.':S.conges?'C’est les congés.':'Cette semaine : '+pl(S.faites,'leçon')+' finie'+(S.faites>1?'s':'')+' sur '+S.but+'.')+' <button type="button" class="lnk" data-a="vue" data-v="obj">Voir</button></p>'}
function parentObj(o){return o?'<p class="mu">🎓 '+E(o.examen)+' dans '+pl(o.jours,'jour')+' : '+(o.commence?pl(o.finies,'leçon')+' finie'+(o.finies>1?'s':'')+' sur '+o.total+'.':'votre enfant n’a pas encore indiqué ses leçons finies.')+'</p>':''}

/* ---------- Le bilan du dimanche (A13) ---------- */
var BIL=null;
function chargerBilan(s){if(OFF){BIL=SAC&&SAC.bilan;dessiner();return Promise.resolve()}return api('/api/edt/bilan'+(s?'?s='+s:'')).then(function(x){if(x.ok)BIL=x.j;else if(x.net&&SAC){BIL=SAC.bilan}else{msg=x.j.error||'Erreur'}dessiner()})}
function sem(l){var a=new Date(l+'T12:00:00'),b=new Date(ajoute(l,6)+'T12:00:00'),f={day:'numeric',month:'long'};return'du '+(a.getMonth()===b.getMonth()?a.getDate():a.toLocaleDateString('fr-FR',f))+' au '+b.toLocaleDateString('fr-FR',f)}
function corpsBilan(b,H,p){var m=b.priorite,h='<div class="edx"><small class="mu">Semaine '+E(sem(b.lundi))+(b.cours&&!p?' (jusqu’à maintenant)':'')+'</small><h4 class="edb1">1. Les séances faites</h4><div class="edbig">'+b.faites+'<small> sur '+b.prevues+' prévue'+(b.prevues>1?'s':'')+'</small></div>'+(b.faites?'<p class="mu">'+(b.exos?b.exos+' exercice'+(b.exos>1?'s':'')+', ':'')+(b.temps?b.temps+' d’étude, ':'')+'sur '+b.jours+' jour'+(b.jours>1?'s':'')+'.</p>':'')+'<p>'+E(p?b.mot_parent:b.mot)+'</p>'+
(b.matieres.length?'<div class="edt2">'+b.matieres.map(function(x){return'<span>'+E(x.matiere)+'</span><b>'+x.faites+' sur '+x.prevues+'</b>'}).join('')+'</div>':'')+'</div>';
var P=p?b.progres_parent:b.progres;h+='<div class="edx"><h4 class="edb1">2. Les progrès</h4>'+(P.length?'<ul>'+P.map(function(t){return'<li>'+E(t)+'</li>'}).join('')+'</ul>':'<p class="mu">'+(b.premiere?'C’est la première semaine : la comparaison commence la semaine prochaine.':p?'Pas de changement par rapport à la semaine d’avant. Les progrès apparaissent quand votre enfant ajoute ses notes et finit ses leçons.':'Pas de changement par rapport à la semaine d’avant. Ajoute tes notes et dis où ta classe s’est arrêtée pour voir tes progrès.')+'</p>')+'</div>';
h+='<div class="edx"><h4 class="edb1">3. La matière à travailler la semaine '+(b.cours||p?'prochaine':'d’après')+'</h4>'+(m?'<p class="edp1"><b>'+E(m.matiere)+'</b> : '+E(p?m.pourquoi_parent:m.pourquoi)+'</p>'+(m.quand||m.lecon?'<p class="mu">'+(m.quand?(p?'Première séance : ':'Ta première séance : ')+E(m.quand)+'. ':'')+(m.lecon?'Leçon en cours : '+E(m.lecon)+'.':'')+'</p>':''):'<p class="mu">Crée ton programme pour avoir un conseil.</p>')+'</div>';
var x=Math.max.apply(null,H.map(function(s){return Math.max(s.faites,s.prevues)}).concat([1]));
if(H.length>1)h+='<h3>Les dernières semaines</h3><div class="edx edhi">'+H.map(function(s){var i='<span>'+E(sem(s.lundi))+'</span><span class="edba" aria-hidden="true"><u style="width:'+s.prevues/x*100+'%"></u><i style="width:'+s.faites/x*100+'%"></i></span><b>'+s.faites+' sur '+s.prevues+'</b>';return p?'<div>'+i+'</div>':'<button type="button" data-a="bsem" data-m="'+s.lundi+'"'+(s.lundi===b.lundi?' aria-current="true"':'')+'>'+i+'</button>'}).join('')+'</div>';
return h}
function vBilan(){if(!BIL){setTimeout(function(){chargerBilan('')},0);return'<p class="mu">Chargement…</p>'}return corpsBilan(BIL.bilan,BIL.semaines,false)+'<p class="mu">Chaque dimanche à 18h, tu reçois ce bilan dans une notification. Tes parents liés le reçoivent aussi.</p>'}
function parentBilan(b){return'<p><b>Bilan de la semaine</b></p>'+(b?corpsBilan(b,b.semaines,true):'<p class="mu">Le premier bilan arrive dimanche à 18h.</p>')}

/* ---------- Mes notes et ma moyenne (A11) ---------- */
var NT=null,nmod=null,nder={matiere:'',type:'devoir',sur:20},TN={interro:'Interrogation',devoir:'Devoir',compo:'Composition'},ORD=['','1er','2e','3e'];
function vg(x,f){return x==null?'–':(f?Number(x).toFixed(2):String(Math.round(x*100)/100)).replace('.',',')}
function chargerNotes(t){if(OFF){NT={vide:1};dessiner();return Promise.resolve()}return api('/api/edt/notes?t='+(t||(NT&&NT.tri)||0)).then(function(x){if(!x.ok){msg=x.j.error||'Erreur';NT=null}else NT=x.j;dessiner()})}
function noteApi(u,b,t){msg='';return api('/api/edt/'+u,b).then(function(x){if(!x.ok){msg=x.j.error||'Erreur';dessiner();haut();return false}return charger().then(function(){return chargerNotes(t||x.j.tri)}).then(function(){return true})})}
function vNotes(){
if(!NT){setTimeout(function(){chargerNotes(0)},0);return'<p class="mu">Chargement…</p>'}
if(NT.vide)return'<p>Tes notes demandent la connexion. Ta moyenne reste enregistrée et revient avec le réseau.</p>';
var C=NT.calcul,G=NT.objectif,m=C.moyenne,av=NT.tri>1?NT.tris[NT.tri-1]:null,h='<div class="tabs">'+[1,2,3].map(function(t){return'<button type="button" class="mb'+(NT.tri===t?' on':'')+'" data-a="ntri" data-i="'+t+'" aria-pressed="'+(NT.tri===t)+'">'+ORD[t]+' trimestre</button>'}).join('')+'</div>';
h+='<div class="edx edgm"><div><small class="mu">Ma moyenne du '+ORD[NT.tri]+' trimestre</small><div class="edbig">'+(m==null?'–':vg(m,1)+'<small> /20</small>')+'</div>'+(m!=null&&av!=null?'<small>'+(m>av?'▲ +'+vg(m-av)+' depuis le':m<av?'▼ '+vg(m-av)+' depuis le':'= comme au')+' '+ORD[NT.tri-1]+' trimestre</small>':m==null?'<small class="mu">Ajoute ta première note ci-dessous.</small>':'<small class="mu">'+C.matieres.length+' matière'+(C.matieres.length>1?'s':'')+' avec une note</small>')+'</div>'+
'<form data-f="nobj"><label>Mon objectif<span class="edob"><input name="objectif" inputmode="decimal" maxlength="5" value="'+(G?vg(G):'')+'" placeholder="12"><button class="btn o">OK</button></span></label></form></div>';
h+=formN();
if(C.matieres.length){
h+='<h3>Mes matières</h3>'+C.matieres.map(function(x){var d=x.avant!=null?x.moy-x.avant:null;
return'<details class="edl2"><summary><span class="edl2t"><b>'+E(x.matiere)+'</b>'+coef(x.k)+(d?'<small>'+(d>0?' ▲ +':' ▼ ')+vg(d)+'</small>':'')+'</span><b class="edl2n">'+vg(x.moy,1)+'</b><span class="edba" aria-hidden="true"><i style="width:'+x.moy*5+'%"'+(x.moy<10?' class="b"':'')+'></i></span></summary>'+x.notes.map(function(n){return'<div class="edno"><span><b>'+vg(n.note)+'/'+vg(n.sur)+'</b> '+TN[n.type]+'<small class="mu"> · '+E(new Date(n.date+'T12:00:00').toLocaleDateString('fr-FR',{day:'numeric',month:'long'}))+'</small></span><span>'+(n.prof?'<small class="mu">Note de ton professeur</small>':'<button type="button" class="lnk" data-a="nmod" data-i="'+n.id+'">Modifier</button><button type="button" class="lnk" data-a="nsup" data-i="'+n.id+'" aria-label="Supprimer la note '+vg(n.note)+' sur '+vg(n.sur)+' en '+E(x.matiere)+'">Supprimer</button>')+'</span></div>'}).join('')+'</details>'}).join('');
h+=vPlan()+vSimu()}
if(NT.faibles.length)h+='<div class="edx"><b>À travailler davantage : '+E(NT.faibles.join(', '))+'</b><p class="mu">'+(NT.adapter?'Je peux refaire ton emploi du temps avec les mêmes réponses, et donner plus de temps à ces matières.':NT.programme?'Ton emploi du temps leur donne déjà plus de temps.':'Crée ton programme : ces matières auront plus de temps.')+'</p>'+(NT.adapter?'<button type="button" class="btn" data-a="nadapter">Adapter mon programme</button>':NT.programme?'':'<button type="button" class="btn" data-a="vue" data-v="creer">Créer mon programme</button>')+'</div>';
return h+vAbs(NT.absences)+vAnnee()+vCalcul()+vReglN()+'<p class="mu">Si tes parents sont liés à ton compte, ils voient tes moyennes, et les notes envoyées par ton professeur. Ils ne voient pas une par une les notes que tu ajoutes toi-même. Ta moyenne est une estimation : ton bulletin a toujours raison.</p>'}
function formN(){var n=nmod||nder,o=function(L){return Object.keys(L).map(function(k){return'<option value="'+k+'"'+(k===n.type?' selected':'')+'>'+L[k]+'</option>'}).join('')};
return'<form class="edx" data-f="note"><b>'+(nmod?'Modifier la note':'Ajouter une note')+'</b><div class="edg edgn" style="margin-top:8px"><label>Matière<select name="matiere">'+opts(NT.matieres,n.matiere)+'</select></label><label>Type<select name="type">'+o(TN)+'</select></label><label>Ma note<input name="note" inputmode="decimal" maxlength="6" required value="'+(nmod?vg(n.note):'')+'" placeholder="12,5"></label><label>Sur<select name="sur">'+[10,20,30,40].concat([10,20,30,40].indexOf(+n.sur)<0?[n.sur]:[]).map(function(s){return'<option'+(s===+n.sur?' selected':'')+'>'+s+'</option>'}).join('')+'</select></label><label>Date<input type="date" name="date" max="'+D.aujourdhui+'" value="'+E(n.date||D.aujourdhui)+'"></label>'+(nmod||NT.tri!==NT.cours?'<label>Trimestre<select name="tri">'+[1,2,3].map(function(t){return'<option value="'+t+'"'+(t===NT.tri?' selected':'')+'>'+ORD[t]+'</option>'}).join('')+'</select></label>':'')+'</div><div class="row" style="margin-top:10px"><button class="btn">'+(nmod?'Enregistrer':'Ajouter')+'</button>'+(nmod?'<button type="button" class="lnk" data-a="nann">Annuler</button>':'')+'</div></form>'}
function vPlan(){var P=NT.plan,G=NT.objectif;if(!G)return'<div class="edx"><b>Quelle moyenne veux-tu avoir ?</b><p class="mu">Écris ton objectif en haut : je te dis quelle note viser dans chaque matière.</p></div>';if(!P)return'';
var h='<h3>Pour avoir '+vg(G)+' de moyenne</h3><div class="edx">';
if(!P.possible)h+='<p>Avec une seule composition par matière, ta moyenne peut monter jusqu’à <b>'+vg(P.maxi,1)+'</b>. '+vg(G)+' est un objectif pour plus tard : commence par un objectif plus proche, puis augmente-le.</p>';
else{h+=P.atteint?'<p><b>✓ Objectif atteint.</b> Voici les notes qui suffisent pour le garder à la prochaine composition.</p>':'<p>À la prochaine composition, vise :</p>';
h+='<div class="edt2">'+P.viser.map(function(v){return'<span>'+E(v.matiere)+'<i class="edn"> · tu as '+vg(v.moy)+'</i></span><b>'+vg(v.note)+'</b>'}).join('')+'</div>';
if(!P.atteint&&P.effort>.35)h+='<p class="mu">C’est beaucoup d’un seul coup. Avance par étapes : vise d’abord '+vg(Math.min(G,Math.round((NT.calcul.moyenne+1)*2)/2))+'.</p>';
if(!P.atteint&&P.seule.length)h+='<p>Ou bien, si tout le reste ne bouge pas : <b>'+vg(P.seule[0].note)+' en '+E(P.seule[0].matiere)+'</b>'+(P.seule[1]?', ou '+vg(P.seule[1].note)+' en '+E(P.seule[1].matiere):'')+'.</p>'}
if(P.gains.length&&P.gains[0].gain>0)h+='<p class="mu">Là où 3 points de plus rapportent le plus : '+P.gains.filter(function(g){return g.gain>0}).map(function(g){return E(g.matiere)+' (+'+vg(g.gain)+')'}).join(', ')+'.</p>';
return h+'</div>'}
/* « et si j'avais… » : calcul dans le téléphone, avec les totaux envoyés par le serveur */
function r2(x){return Math.floor(x*100+.5+1e-9)/100}
function simuler(mat,n){var p=0,k=0;NT.calcul.matieres.forEach(function(x){var y=x.matiere===mat?r2((x.S+n*NT.compo)/(x.W+NT.compo)):x.moy;p+=x.k*y;k+=x.k});return r2(p/k)}
function vSimu(){var L=NT.calcul.matieres.filter(function(x){return x.matiere!=='Conduite'});if(!L.length)return'';return'<h3>Et si j’avais…</h3><form class="edx" data-f="simu"><div class="edg"><label>À la composition de<select name="sm" data-c="simu">'+L.map(function(x){return'<option>'+E(x.matiere)+'</option>'}).join('')+'</select></label><label>Une note de <b class="edsn">14</b> /20<input type="range" name="sn" data-c="simu" min="0" max="20" step="0.5" value="14"></label></div><p aria-live="polite" class="edsr">'+resSimu(L[0].matiere,14)+'</p></form>'}
function resSimu(m,n){var a=NT.calcul.moyenne,b=simuler(m,n),d=r2(Math.abs(b-a));return'Ma moyenne serait de <b>'+vg(b,1)+'</b>'+(b===a?' (pareil).':' ('+(b>a?'+':'−')+vg(d)+').')}
function vAnnee(){var T=NT.tris;return'<h3>Mon année</h3><div class="edx"><div class="edt2">'+[1,2,3].map(function(t){return'<span>'+ORD[t]+' trimestre<i class="edn"> · compte '+(t===1?'1 fois':'2 fois')+(NT.saisis.indexOf(t)>=0?' · bulletin':'')+'</i></span><b>'+vg(T[t],1)+'</b>'}).join('')+'<span><b>Moyenne de l’année</b></span><b>'+vg(NT.annuelle,1)+'</b></div>'+
(NT.faut!=null?'<p>'+(NT.faut>20?'Avec '+vg(NT.objectif)+' sur l’année, il faudrait plus de 20 : choisis un objectif plus proche.':NT.faut<=0?'Ton objectif de l’année est déjà atteint.':'Pour finir l’année à '+vg(NT.objectif)+', il te faut <b>'+vg(NT.faut,1)+'</b> '+(NT.reste.length>1?'à chacun des '+NT.reste.length+' trimestres qui restent':'au '+ORD[NT.reste[0]]+' trimestre')+'.</p>')+'</p>':'')+
'<details><summary>J’ai déjà mon bulletin</summary><form data-f="nbul"><div class="edg"><label>Trimestre<select name="bt2">'+[1,2,3].map(function(t){return'<option value="'+t+'"'+(t===Math.max(1,NT.cours-1)?' selected':'')+'>'+ORD[t]+'</option>'}).join('')+'</select></label><label>Moyenne écrite dessus<input name="bul" inputmode="decimal" maxlength="5" placeholder="11,45"></label></div><p class="mu">Elle passe avant mon calcul. Laisse vide pour l’enlever.</p><button class="btn o">Enregistrer</button></form></details></div>'}
function vCalcul(){var C=NT.calcul;return C.matieres.length?'<details><summary>Voir le calcul</summary><div class="edx"><div class="edt3"><small>Matière</small><small>Moyenne</small><small>Coef.</small><small>Points</small>'+C.matieres.map(function(x){return'<span>'+E(x.matiere)+'</span><b>'+vg(x.moy,1)+'</b><b>'+vg(x.k)+'</b><b>'+vg(x.moy*x.k,1)+'</b>'}).join('')+'<span><b>Total</b></span><b></b><b>'+vg(C.coefs)+'</b><b>'+vg(C.points,1)+'</b></div><p>'+vg(C.points,1)+' ÷ '+vg(C.coefs)+' = <b>'+vg(C.moyenne,1)+'</b></p></div></details>':''}
function vReglN(){var K=NT.coefs,ly=/^(2nde|1ère|Terminale)/.test(D.niveau);return'<details><summary>Mes coefficients</summary><form class="edx" data-f="nreg"><p class="mu">Compare avec ton bulletin. Si un coefficient est différent, corrige-le ici.</p><div class="edg">'+(ly?'<label>Ma série<select name="nser">'+(NT.serie===''||NT.serie==='A'?'<option value="'+NT.serie+'">'+(NT.serie?'A (A1 ou A2 ?)':'Choisis…')+'</option>':'')+['A1','A2','C','D'].map(function(s){return'<option'+(s===NT.serie?' selected':'')+'>'+s+'</option>'}).join('')+'</select></label>':'')+'<label>Une composition compte<select name="ncompo">'+[[1,'comme un devoir'],[2,'comme 2 devoirs'],[3,'comme 3 devoirs']].map(function(o){return'<option value="'+o[0]+'"'+(o[0]===NT.compo?' selected':'')+'>'+o[1]+'</option>'}).join('')+'</select></label></div><div class="edko">'+NT.matieres.map(function(m){return'<label>'+E(m)+'<input data-k="'+E(m)+'" inputmode="decimal" maxlength="4" value="'+vg(K[m])+'"></label>'}).join('')+'</div><button class="btn o">Enregistrer</button></form></details>'}
/* ---------- A17 : ce qui vient du professeur ---------- */
function ligneAbs(a){return'<div class="edno"><span>'+(a.etat==='absent'?'⚠️ <b>Absence</b>':'⏰ <b>Retard</b>')+' · '+E(a.matiere)+'</span><small class="mu">'+E(dateFr(a.jour))+' à '+H(a.heure)+'</small></div>'}
function nbAbs(A){var a=A.filter(function(x){return x.etat==='absent'}).length,r=A.length-a;return(a?a+' absence'+(a>1?'s':''):'')+(a&&r?' et ':'')+(r?r+' retard'+(r>1?'s':''):'')}
function vAbs(A){return A&&A.length?'<details class="edx"><summary>'+nbAbs(A)+' depuis la rentrée</summary>'+A.map(ligneAbs).join('')+'<p class="mu">Noté par tes professeurs. S’il y a une erreur, parle-leur.</p></details>':''}
function parentCahier(c){if(!c)return'';return'<p><b>Notes et appel des professeurs</b></p><div class="edx">'+c.notes.map(function(n){return'<div class="edno"><span><b>'+vg(n.note)+'/'+vg(n.sur)+'</b> en '+E(n.matiere)+'<small class="mu"> · '+E(n.titre)+'</small></span><small class="mu">'+E(dateFr(n.date))+'</small></div>'}).join('')+(c.absences.length?'<p><b>'+nbAbs(c.absences)+'</b> depuis la rentrée</p>'+c.absences.slice(0,5).map(ligneAbs).join(''):c.notes.length?'<p class="mu">Aucune absence signalée.</p>':'')+'</div>'}
function parentNotes(n){if(!n)return'';var m=n.tri?n.tris[n.tri]:null;return'<p><b>Ses moyennes</b></p><div class="edx">'+(m!=null?'<p><b>'+vg(m,1)+'/20</b> au '+ORD[n.tri]+' trimestre'+(n.objectif?' (son objectif : '+vg(n.objectif)+')':'')+'.</p>':'')+(n.annuelle!=null?'<p class="mu">Sur l’année : '+vg(n.annuelle,1)+'</p>':'')+'<div class="edt2">'+n.matieres.map(function(x){return'<span>'+E(x.matiere)+coef(x.k)+'</span><b>'+vg(x.moy,1)+'</b>'}).join('')+'</div><p class="mu">Estimation d’après les notes ajoutées par votre enfant et par ses professeurs.</p></div>'}

/* ---------- Séance d'exercices ---------- */
function vSeance(){
if(seance.blanc)return vBlanc(seance);
var s=seance,h='<h3 style="margin-top:4px">'+E(s.matiere)+' : ton travail de maison</h3>'+(msg?'<p class="err" role="alert">'+E(msg)+'</p>':'');
if(s.exos.length)h+=s.fini?'<p>Compare avec ton cahier et corrige tes erreurs.</p>':'<p>Fais '+(s.exos.length>1?'ces '+s.exos.length+' exercices':'cet exercice')+' dans ton cahier, sans regarder ton cours. Le corrigé s’affiche quand tu as terminé.</p>';
var cr=s.creneau&&D&&D.creneaux?D.creneaux.filter(function(c){return c.id===s.creneau})[0]:null;if(!s.fini&&cr&&partage(cr))h+='<p class="mu">⏱ '+H(cr.debut)+' à '+H(hm(mn(cr.debut)+20))+' : étudie ta leçon. Puis jusqu’à '+H(cr.fin)+' : '+(SCI.indexOf(s.matiere)>=0?'fais les exercices':'entraîne-toi par écrit (exercices, plan, rédaction)')+'.</p>';
if(s.marque)h+='<p class="edm"><b>'+E(s.marque.titre)+'</b><br>'+E(maj(s.marque.partie))+'</p>';
var le=leconDe(s.matiere);if(le&&(!OFF||LEC[le.id]&&LEC[le.id].h))h+='<p><button type="button" class="lnk" data-a="lec" data-m="'+le.id+'">Lire la leçon : '+E(le.titre)+'</button></p>';
h+=vChrono(s);
s.exos.forEach(function(e,i){h+='<div class="edx"><small class="mu">Exercice '+(i+1)+' · '+(GEN[e.genre]?GEN[e.genre]+' · ':'')+NIV[e.d]+' · '+E(e.lecon)+'</small>'+texte(e.q)+(s.fini?'<div class="sol"><b>Corrigé</b>'+texte(e.r||'')+'</div>':'<button type="button" class="lnk" data-a="pasvu" data-i="'+i+'">On n’a pas encore vu ça</button>')+'</div>'});
if(s.guide)h+=vGuide(s);
h+='<div class="row">'+(s.fini?'<b>✓ Bravo, séance terminée.</b>':'<button type="button" class="btn" data-a="fini">J’ai terminé'+(s.exos.length?', voir le corrigé':'')+'</button>')+'<button type="button" class="lnk" data-a="retour">Retour à mon emploi du temps</button></div>';
return h}
function maj(t){return String(t||'').replace(/^./,function(c){return c.toUpperCase()})}
function vGuide(s){if(s.guide.rev)return'<div class="edx"><b>Révise ton cahier</b><ol><li>Choisis la leçon de '+E(s.matiere)+' que tu connais le moins parmi celles de ta composition.</li><li>Lis-la deux fois, ferme le cahier et écris de mémoire l’essentiel.</li><li>Refais sans regarder un exercice ou un sujet déjà corrigé en classe, puis compare.</li></ol></div>';
var g=s.guide,l=g.lecon||'',p=g.partie||'',ou=p?'au '+E(p).replace(/^grand (\w+) : /,'grand $1, « ').replace(/^(partie)/,'cours, $1').replace(/^(cours, partie \d+) : /,'$1, « ')+(p.indexOf(' : ')>0?' »':''):(l?'à la leçon « '+E(l)+' »':'à la dernière leçon vue en classe');
return'<div class="edx"><b>'+(s.exos.length?'Et pour ta leçon du jour':'Travail guidé')+'</b>'+(s.exos.length?'':'<p class="mu">Je n’ai pas encore d’exercice tout prêt pour toi ici. Voici comment bien travailler ta leçon.</p>')+
'<ol><li>Ouvre ton cahier '+ou+(p&&l?' (leçon « '+E(l)+' »)':'')+', et lis deux fois.</li><li>Ferme le cahier. Écris de mémoire le titre, les idées principales et 5 mots importants avec leur sens.</li><li>Rouvre le cahier, complète avec une autre couleur, puis refais un exercice déjà corrigé en classe sans regarder la réponse.</li></ol></div>'}
function haut(){X('edt').querySelector('.pn').scrollTop=0}
/* 1) on demande où la classe s'est arrêtée ; 2) on prépare les exercices */
function lancer(b){if(OFF&&SAC)return commencerSac(b);return api('/api/edt/commencer',Object.assign({voir:1},b)).then(function(x){if(!x.ok){if(x.net&&OFF){D=duSac();return commencerSac(b)}msg=x.j.error||'Erreur';return charger()}msg='';if(x.j.nouveau){ouvrirMarque(x.j,b)}else{mq=null;seance=x.j.seance}dessiner();haut();bandeau()})}
function demarrer(){var b=Object.assign({fil:mq.fil},mq.b);return api('/api/edt/commencer',b).then(function(x){if(!x.ok){msg=x.j.error||'Erreur';mq=null;return charger()}msg='';mq=null;seance=x.j.seance;dessiner();haut();bandeau()})}

/* ---------- marque-page ---------- */
function ouvrirMarque(j,b){var f=j.fils[0],t=0;j.fils.forEach(function(k){if(j.marques[k]&&!j.marques[f])f=k});mq={j:j,b:b,fil:f};modeMarque();msg=''}
function modeMarque(){mq.mode=mq.j.marques[mq.fil]?'ask':'choix';mq.coches=null;mq.lecon='';mq.partie=0;mq.titre='';mq.libre=!filLecons().length}
function filLecons(){return mq.j.lecons.filter(function(l){return l.f===mq.fil})}
function uneLecon(id){return mq.j.lecons.filter(function(l){return l.id===id})[0]}
function nomPartie(l,p){if(p===99)return'Leçon finie';var t=l&&l.p.length&&!l.r?'Partie '+p:'Grand '+ROM[p-1];return t+(l&&l.p[p-1]?' : '+l.p[p-1]:'')}
function cocher(){/* leçons déjà faites : celles déjà notées + l'ancienne leçon ; la première fois, toutes celles d'avant dans la liste */
var L=filLecons(),o={},deja=L.some(function(l){return l.faite}),m=mq.j.marques[mq.fil],vu=false;
L.forEach(function(l){if(l.id===mq.lecon)vu=true;o[l.id]=l.id!==mq.lecon&&(l.faite||(m?m.lecon===l.id:!deja&&!vu&&!!mq.lecon))});mq.coches=o}
function vMarque(){
var j=mq.j,m=j.marques[mq.fil],L=filLecons(),h='<h3 style="margin-top:4px">'+E(j.matiere)+' : où vous êtes-vous arrêtés en classe ?</h3>'+(msg?'<p class="err" role="alert">'+E(msg)+'</p>':'');
if(j.fils.length>1)h+='<div class="tabs">'+j.fils.map(function(f,i){return'<button type="button" class="mb'+(f===mq.fil?' on':'')+'" data-a="fil" data-i="'+i+'">'+E(f||'Autre')+'</button>'}).join('')+'</div>';
if(mq.mode==='ask'){
var l=uneLecon(m.lecon),n=m.partie,max=l&&l.p.length?l.p.length:10;
h+='<p class="edm"><b>'+E(m.titre)+'</b><br>'+E(maj(m.nom))+'</p>'+(m.prof?'<p class="mu">Ton professeur a noté que cette leçon est finie.</p>':'')+'<div class="edq">';
if(n===99)h+='<button type="button" class="btn" data-a="mchange">On a commencé une autre leçon</button><button type="button" class="btn o" data-a="mgarde">Pas encore, je révise celle-ci</button>';
else{h+='<button type="button" class="btn" data-a="mgarde">Toujours au même endroit</button>';
if(n<max)h+='<button type="button" class="btn o" data-a="msuite" data-i="'+(n+1)+'">On a fait la suite : '+E(nomPartie(l,n+1).replace(/^./,function(c){return c.toLowerCase()}))+'</button>';
h+='<button type="button" class="btn o" data-a="msuite" data-i="99">On a fini cette leçon</button><button type="button" class="btn o" data-a="mchange">On a changé de leçon</button>'}
return h+'</div><div class="row"><button type="button" class="lnk" data-a="mcorrige">Corriger</button><button type="button" class="lnk" data-a="retour">Retour</button></div>'}
var x=uneLecon(mq.lecon),P=x&&x.p.length?x.p.length:5;
h+='<form data-f="marque">';
if(L.length&&!mq.libre)h+='<label>La leçon en cours<select name="lecon" data-c="lecon"><option value="">Choisis ta leçon…</option>'+L.map(function(l){return'<option value="'+l.id+'"'+(l.id===mq.lecon?' selected':'')+'>'+E(l.t)+(l.faite?' ✓':'')+'</option>'}).join('')+'</select></label><button type="button" class="lnk" data-a="mlibre">Ma leçon n’est pas dans la liste</button>';
else h+=(L.length?'':'<p class="mu">Je n’ai pas encore la liste des leçons de ta classe dans cette matière. Écris le titre comme dans ton cahier.</p>')+'<label>Titre de la leçon<input name="titre" data-c="titre" maxlength="120" value="'+E(mq.titre)+'" placeholder="Comme dans ton cahier"></label>'+(L.length?'<button type="button" class="lnk" data-a="mliste">Revenir à la liste</button>':'');
if(x||mq.libre||!L.length){h+='<h3>Vous avez fait jusqu’où ?</h3><div class="edp">';for(var i=1;i<=P;i++)h+='<label><input type="radio" name="partie" data-c="partie" value="'+i+'"'+(mq.partie===i?' checked':'')+'><span>'+E(nomPartie(x,i))+'</span></label>';
h+='<label><input type="radio" name="partie" data-c="partie" value="99"'+(mq.partie===99?' checked':'')+'><span>Toute la leçon est finie</span></label></div>'}
if(L.length&&(x||mq.libre)){if(!mq.coches)cocher();var nb=L.filter(function(l){return mq.coches[l.id]}).length;
h+='<details class="edd"><summary>Leçons déjà faites cette année : '+nb+' (à vérifier)</summary><p class="mu">Coche seulement ce que ta classe a vraiment fait. Tes révisions viennent de ces leçons.</p><div class="edk">'+L.filter(function(l){return l.id!==mq.lecon}).map(function(l){return'<label><input type="checkbox" data-c="faite" value="'+l.id+'"'+(mq.coches[l.id]||l.prof?' checked':'')+(l.prof?' disabled':'')+'><span>'+E(l.t)+(l.prof?' (notée par ton professeur)':'')+'</span></label>'}).join('')+'</div></details>'}
return h+'<div class="row" style="margin-top:14px"><button class="btn">'+(mq.b?'Avoir mes exercices':'Enregistrer')+'</button>'+(mq.b?'<button type="button" class="lnk" data-a="mpasse">Je ne sais pas, passer</button>':'')+'<button type="button" class="lnk" data-a="retour">Retour</button></div></form>'}
function poser(d){d.matiere=mq.j.matiere;d.fil=mq.fil;return api('/api/edt/marque',d).then(function(x){if(!x.ok){msg=x.j.error||'Erreur';dessiner();haut();return}msg='';if(mq.b)return demarrer();mq=null;vue='lecons';return charger()})}
function changer(e){var t=e.target;if(t.dataset&&t.dataset.c==='son'){try{localStorage.setItem('edt_son',t.checked?'1':'0')}catch(x){}if(t.checked){chAudio();chSonne(1)}return}if(t.dataset&&t.dataset.c==='eco'){try{localStorage.setItem('edt_eco',t.checked?'1':'0')}catch(x){}return}if(t.dataset&&t.dataset.c==='simu')return;if(t.name==='lv2'){[].forEach.call(t.form.querySelectorAll('[name=matieres]'),function(x){if(LV.indexOf(x.value)>=0)x.checked=x.value===t.value});return}
if(t.name==='niveau'&&t.form.dataset.f==='proposer'){cniv=t.value;dessiner();return}if(t.name==='serie'&&t.form.dataset.f==='proposer'){var G=gr(t.form.elements.niveau?t.form.elements.niveau.value:D.niveau),I=G.imp[t.value]||[],C=G.coefs[t.value],l2=t.form.elements.lv2.value;t.form.querySelector('.edv').hidden=!(C&&C.Espagnol);[].forEach.call(t.form.querySelectorAll('[name=importantes],[name=matieres]'),function(x){if(x.name==='importantes')x.checked=I.indexOf(x.value)>=0;else if(C)x.checked=!!C[x.value]&&(LV.indexOf(x.value)<0||x.value===l2);x.parentNode.querySelector('.edn').textContent=C&&C[x.value]?' · coef. '+C[x.value]:''});return}if(t.name==='pause'){var z=X('edt').querySelector('.edr');if(z)z.hidden=t.value!=='0';return}var c=t.dataset&&t.dataset.c;if(!c||!mq)return;
if(c==='lecon'){mq.lecon=t.value;mq.partie=0;mq.coches=null;msg='';dessiner()}
else if(c==='partie')mq.partie=+t.value;else if(c==='titre')mq.titre=t.value;
else if(c==='faite'){mq.coches[t.value]=t.checked;var s=X('edt').querySelector('.edd summary');if(s)s.textContent='Leçons déjà faites cette année : '+Object.keys(mq.coches).filter(function(k){return mq.coches[k]}).length+' (à vérifier)'}}
function vLecons(){
var h='<p class="mu">Ici, tu dis à Jetson AI où ta classe s’est arrêtée. Tu ne reçois jamais un exercice sur une leçon que tu n’as pas encore faite.</p>';
h+=D.marques.map(ligneM).join('')||'<p>Tu n’as encore rien indiqué. Choisis une matière pour commencer.</p>';
return h+'<h3>Mettre à jour une matière</h3><form class="row" data-f="mat"><select name="m" aria-label="Matière">'+opts(D.matieres)+'</select><button class="btn o">Ouvrir</button></form>'}
function ligneM(m){return'<div class="edl"><div class="inf"><b>'+E(m.matiere)+(m.fil?' ('+E(m.fil)+')':'')+'</b><small>'+E(m.titre)+(m.nom?' · '+E(m.nom):'')+(m.total?'<br>'+m.faites+' leçon'+(m.faites>1?'s':'')+' faite'+(m.faites>1?'s':'')+' sur '+m.total:'')+'</small></div>'+(role()==='eleve'?'<div class="act"><button type="button" class="lnk" data-a="mmaj" data-m="'+E(m.matiere)+'" data-v="'+E(m.fil)+'">Mettre à jour</button></div>':'')+'</div>'}
function voirMarque(mat,fil){return api('/api/edt/lecons?m='+encodeURIComponent(mat)).then(function(x){if(!x.ok){msg=x.j.error||'Erreur';return charger()}ouvrirMarque(x.j,null);if(fil!=null&&x.j.fils.indexOf(fil)>=0){mq.fil=fil;modeMarque()}dessiner();haut()})}

/* ---------- actions ---------- */
var D0='';
function agir(u,b,suite){msg='';D0='';return api('/api/edt/'+u,b).then(function(x){if(!x.ok)msg=x.j.error||'Erreur';else if(suite)suite(x.j);return charger()})}
function clic(e){
var t=e.target.closest('[data-a]');if(!t)return;var a=t.dataset.a,i=+t.dataset.i;
if(a.slice(0,2)==='ch'&&a!=='chrono'){chClic(a);return}if(a==='retour'||a==='go')chMot='';
if(PLUS&&PLUS.clic(a,t))return;
if(OFF&&clicOff(a,t,i))return;
if(a==='vue'){vue=t.dataset.v;NT=null;BIL=null;lect=null;hm2='';nmod=null;msg='';edit=null;prop=null;dessiner()}
else if(a==='go')lancer({creneau:i});
else if(a==='inv')inviter();
else if(a==='invf'){inv=null;dessiner()}
else if(a==='invt'){D.suivi.inviter=false;dessiner();api('/api/edt/parent-tard',{})}
else if(a==='invc'){var cp=brut(lettre()),fini=function(o){invDit=o?'Message copié. Colle-le dans ta conversation avec ton parent.':'Copie impossible ici : appuie longtemps sur le message pour le copier.';dessiner()};if(navigator.clipboard)navigator.clipboard.writeText(cp).then(function(){fini(1)},function(){fini(0)});else fini(0)}
else if(a==='mod'){edit=D.creneaux.filter(function(c){return c.id===i})[0];msg='';dessiner();X('edt').querySelector('.pn').scrollTop=0}
else if(a==='annule'){edit=null;msg='';dessiner()}
else if(a==='supC'){edit=null;agir('creneau-supprimer',{id:i})}
else if(a==='supA')agir('agenda-supprimer',{id:i});
else if(a==='fait')agir('agenda-fait',{id:i,fait:t.checked});
else if(a==='pause')agir('pause',{actif:!D.pause});
else if(a==='refaire'){prop0=prop;prop=null;dessiner()}
else if(a==='blanc')ouvrirBlanc(seance);
else if(a==='reessayer'){essai=0;t.disabled=true;t.textContent='Recherche du réseau…';retour();setTimeout(function(){if(OFF&&!seance)dessiner()},9500)}
else if(a==='lec')ouvrirLecon(t.dataset.m);
else if(a==='lecx'){lect=null;msg='';dessiner()}
else if(a==='lecsup'){oublier('lecon:'+t.dataset.m);LEC[t.dataset.m]={non:1};ecrire('index',LEC).catch(function(){});dessiner()}
else if(a==='lecgarde'||a==='lectout'){var m0=t.dataset.m,L0=SAC.lecons.filter(function(l){return!(LEC[l.id]&&LEC[l.id].h)&&(a==='lecgarde'?l.id===m0:!m0||l.matiere===m0)});t.disabled=true;prendre(L0,function(n,N){t.textContent=n+' sur '+N+'…'}).then(function(x){hm2=x?'Le réseau s’est arrêté : recommence plus tard, ce qui est déjà gardé reste.':L0.length>1?L0.length+' leçons gardées dans ton téléphone.':'';if(vue==='hors'&&!lect&&!seance)dessiner()}).catch(function(){hm2='Il n’y a plus assez de place dans ton téléphone.';dessiner()});if(navigator.storage&&navigator.storage.persist)navigator.storage.persist().catch(function(){})}
else if(a==='maj'){t.disabled=true;t.textContent='Mise à jour…';synchro(true).then(function(k){hm2=k?'C’est à jour.':'Pas de réseau pour le moment.';if(vue==='hors'&&!lect&&!seance)dessiner()})}
else if(a==='bsem')OFF?0:chargerBilan(t.dataset.m);
else if(a==='ofin')agir('lecon-finie',{id:t.dataset.m},function(){D0=t.dataset.m});
else if(a==='oplus'){var om=D.objectif.matieres.filter(function(x){return x.matiere===t.dataset.m})[0];agir('objectif',{matiere:om.matiere,finies:om.finies+1,total:om.total,plus:1})}
else if(a==='oannule'){D0='';agir('lecon-finie',{id:t.dataset.m,annuler:1})}
else if(a==='ooff')agir('objectif',{date:''});
else if(a==='oagenda')agir('agenda',{type:'examen',date:D.objectif.date,heure:'',matiere:'',titre:D.objectif.examen+' '+D.objectif.an});
else if(a==='ntri'){nmod=null;msg='';chargerNotes(i)}
else if(a==='nann'){nmod=null;msg='';dessiner()}
else if(a==='nmod'){NT.calcul.matieres.forEach(function(x){x.notes.forEach(function(n){if(n.id===i)nmod={id:n.id,matiere:x.matiere,type:n.type,note:n.note,sur:n.sur,date:n.date}})});msg='';dessiner();var z=X('edt').querySelector('[data-f=note]');if(z)z.scrollIntoView({block:'center'})}
else if(a==='nsup'){if(t.dataset.ok){nmod=null;noteApi('note-supprimer',{id:i},NT.tri)}else{t.dataset.ok=1;t.textContent='Confirmer ?'}}
else if(a==='nadapter'){t.disabled=true;api('/api/edt/notes-adapter',{x:1}).then(function(x){if(x.ok){prop=x.j;prop.serie=x.j.choix.serie;prop.notes=1;msg='';vue='creer'}else msg=x.j.error||'Erreur';dessiner();haut()})}
else if(a==='sans')agir('revisions',{sans:i});
else if(a==='rnon')agir('revision-non',{id:i});
else if(a==='absent'){absent=!absent;dessiner()}
else if(a==='part'){var z=X('edpa');if(z.children.length<7)z.insertAdjacentHTML('beforeend',lignePart())}
else if(a==='garder'){t.disabled=true;agir('appliquer',{creneaux:prop.creneaux,classe:prop.classe,choix:prop.choix,notes:prop.notes||0},function(){prop=null;vue='semaine'})}
else if(a==='fini'){t.disabled=true;api('/api/edt/terminer',{id:seance.id}).then(function(x){if(x.ok){chFini();seance=x.j.seance;msg=''}else if(x.net&&OFF&&seance){finirSac();return}else msg=x.j.error||'Erreur';dessiner();X('edt').querySelector('.pn').scrollTop=0})}
else if(a==='pasvu'){t.disabled=true;api('/api/edt/pas-vu',{id:seance.id,i:i}).then(function(x){if(x.ok){seance=x.j.seance;msg=''}else msg=x.j.error||'Erreur';dessiner()})}
else if(a==='fil'){mq.fil=mq.j.fils[i];modeMarque();msg='';dessiner()}
else if(a==='mgarde'){if(mq.b)demarrer();else{mq=null;charger()}}
else if(a==='msuite'){t.disabled=true;var m=mq.j.marques[mq.fil];poser({lecon:m.lecon,titre:m.titre,partie:i})}
else if(a==='mchange'){mq.mode='choix';mq.lecon='';mq.partie=0;mq.coches=null;dessiner()}
else if(a==='mcorrige'){var k=mq.j.marques[mq.fil];mq.mode='choix';mq.lecon=k.lecon;mq.titre=k.titre;mq.libre=!k.lecon;mq.partie=k.partie;cocher();dessiner()}
else if(a==='mlibre'){mq.libre=true;mq.lecon='';mq.coches=null;dessiner()}
else if(a==='mliste'){mq.libre=false;mq.coches=null;dessiner()}
else if(a==='mpasse')demarrer();
else if(a==='mmaj')voirMarque(t.dataset.m,t.dataset.v);
else if(a==='retour'){vue=mq&&!mq.b?'lecons':'jour';mq=null;seance=null;msg='';charger()}}
function envoi(e){
e.preventDefault();if(PLUS&&!OFF&&PLUS.envoi(e.target))return;if(OFF&&e.target.dataset.f!=='simu'){if(e.target.dataset.f==='libre')commencerSac({});else refus();return}var f=e.target,k=f.dataset.f,v=function(n){return f.elements[n].value},c=function(n){return[].filter.call(f.querySelectorAll('[name='+n+']'),function(x){return x.checked}).map(function(x){return x.value})};
if(k==='note'){var o={id:nmod?nmod.id:0,matiere:v('matiere'),type:v('type'),note:v('note'),sur:v('sur'),date:v('date'),tri:f.elements.tri?+v('tri'):0};nder={matiere:o.matiere,type:o.type,sur:+o.sur};noteApi('note',o).then(function(ok){if(ok){nmod=null;dessiner();var z=X('edt').querySelector('[data-f=note] [name=note]');if(z)z.focus({preventScroll:true})}})}
else if(k==='nobj')noteApi('notes-regler',{objectif:v('objectif')},NT.tri);
else if(k==='odate')agir('objectif',{date:v('date')});
else if(k==='ocompte')agir('objectif',{matiere:f.dataset.m,finies:+v('finies'),total:+v('total')});
else if(k==='nbul')noteApi('notes-regler',{tri:+v('bt2'),bulletin:v('bul')},NT.tri);
else if(k==='nreg'){var kk={};[].forEach.call(f.querySelectorAll('[data-k]'),function(x){kk[x.dataset.k]=x.value});var se=f.elements.nser?v('nser'):'',ch=se&&se!==NT.serie;(ch?noteApi('notes-regler',{serie:se,compo:v('ncompo')},NT.tri):noteApi('notes-regler',{coefs:kk,compo:v('ncompo')},NT.tri))}
else if(k==='simu')return;
else if(k==='libre')lancer({matiere:v('m')});
else if(k==='mat')voirMarque(v('m'));
else if(k==='marque'){if(!mq.libre&&filLecons().length&&!mq.lecon){msg='Choisis ta leçon dans la liste.';dessiner();return}if(!mq.partie){msg='Choisis la partie où vous vous êtes arrêtés.';dessiner();haut();return}
var d={partie:mq.partie};if(mq.libre||!filLecons().length)d.titre=mq.titre;else d.lecon=mq.lecon;if(mq.coches)d.faites=Object.keys(mq.coches).filter(function(k){return mq.coches[k]});poser(d)}
else if(k==='creneau'){var n={id:edit?edit.id:0,type:v('type'),jour:+v('jour'),matiere:v('matiere'),debut:v('debut'),fin:v('fin')};msg='';api('/api/edt/creneau',n).then(function(x){if(x.ok){edit=null;charger()}else{msg=x.j.error||'Erreur';edit=n;dessiner();if(!n.id)edit=null}})}
else if(k==='agenda')agir('agenda',{type:v('type'),date:v('date'),heure:v('heure'),matiere:v('matiere'),titre:v('titre')});
else if(k==='proposer')api('/api/edt/proposer',{classe:lireClasse(f),jours:c('jours').map(Number),heure:v('heure'),niveau:f.elements.niveau?v('niveau'):'',serie:f.elements.serie?v('serie'):'',dabord:v('dabord'),duree_imp:+v('imp'),duree_autre:+v('autre'),importantes:c('importantes').sort(function(a,b){var I=gr(f.elements.niveau?v('niveau'):D.niveau).imp[f.elements.serie?v('serie'):'CO']||[],x=I.indexOf(a),y=I.indexOf(b);return(x<0?99:x)-(y<0?99:y)}),pause:+v('pause')||10,reprise:v('pause')==='0'?v('reprise'):'',par_soir:+v('par'),matieres:c('matieres'),difficiles:c('difficiles')}).then(function(x){var p=X('edt').querySelector('.pn');if(x.ok){prop=x.j;prop.serie=(x.j.choix&&x.j.choix.serie)||(f.elements.serie?v('serie'):'');msg='';dessiner();p.scrollTop=0}else{var m=f.querySelector('.err')||f.appendChild(document.createElement('p'));m.className='err';m.setAttribute('role','alert');m.textContent=x.j.error||'Erreur'}})}

/* ---------- côté parent ---------- */
function parent(){
X('edti').textContent='Programme de mon enfant';var b=X('edc');b.innerHTML='<p class="mu">Chargement…</p>';
api('/api/edt/enfants').then(function(x){if(!x.ok){b.innerHTML='<p class="err">'+E(x.j.error||'Erreur')+'</p>';return}D={aujourdhui:new Date().toISOString().slice(0,10)};
b.innerHTML=x.j.enfants.length?x.j.enfants.map(function(c){var s=c.semaine;
return'<h3>'+E(c.nom)+'</h3><div data-enf="'+c.id+'"></div>'+vSoir(c)+(s.prevues?'<p><b>'+s.faites+' séance'+(s.faites>1?'s':'')+' faite'+(s.faites>1?'s':'')+'</b> depuis lundi, sur '+s.prevues+' prévue'+(s.prevues>1?'s':'')+' cette semaine.'+(s.faites<s.echues?' '+(s.echues-s.faites)+' en retard : un petit mot d’encouragement ce soir peut l’aider.':'')+'</p>'+c.creneaux.map(function(k){return ligneC(k).replace(/<small>[^<]*/,'<small>'+J[k.jour])}).join(''):'<p class="mu">'+E(c.nom)+' n’a pas encore créé son programme d’étude. Proposez-lui de le faire ensemble : bouton « Mon emploi du temps » dans son espace.</p>')+
(c.marques&&c.marques.length?'<p><b>Où en est la classe</b></p>'+c.marques.map(ligneM).join(''):'')+(c.mode.actif&&c.mode.revisions.length?'<p class="mu">🎯 Mode composition : '+c.mode.revisions.length+' révision'+(c.mode.revisions.length>1?'s':'')+' en plus avant « '+E(c.mode.titre)+' ».</p>':'')+parentObj(c.objectif)+parentCahier(c.cahier)+parentBilan(c.bilan)+parentNotes(c.notes)+(c.agenda.length?'<p><b>À venir</b></p>'+c.agenda.map(function(a){return'<div class="edl"><div class="inf"><b>'+E(a.titre)+'</b><small>'+TY[a.type]+(a.matiere?' · '+E(a.matiere):'')+' · '+E(dateFr(a.date))+' ('+dans(a.date)+')</small></div></div>'}).join(''):'')}).join(''):'<p class="mu">Aucun enfant lié pour le moment. Ajoutez-le d’abord avec le bouton « Mes enfants ».</p>';
if(x.j.enfants.length){b.innerHTML+='<div class="row" style="margin-top:16px"><span class="mu" style="flex:1 1 240px">'+(x.j.pause?'Vous ne recevez plus le bilan du dimanche dans vos notifications.':'Vous recevez le bilan chaque dimanche à 18h.')+'</span><button type="button" class="btn o" id="edpp">'+(x.j.pause?'Recevoir le bilan':'Ne plus recevoir')+'</button></div>';X('edpp').onclick=function(){this.disabled=true;net('/api/edt/pause',{actif:!x.j.pause}).then(parent)};
if(x.j.enfants.some(function(c){return c.soir})){var z=document.createElement('p');z.innerHTML='<label class="mu">Message du soir <select id="edsoir">'+[['','Selon la classe (3e et Terminale : chaque soir)'],['tous','Chaque soir d’étude'],['manque','Seulement s’il manque du travail'],['jamais','Jamais']].map(function(o){return'<option value="'+o[0]+'"'+(o[0]===x.j.soir?' selected':'')+'>'+o[1]+'</option>'}).join('')+'</select></label> <span class="mu" id="edsoirm" role="status"></span>';b.appendChild(z);X('edsoir').onchange=function(){net('/api/edt/soir',{quand:this.value}).then(function(r){X('edsoirm').textContent=r.ok?'Enregistré.':(r.j.error||'Erreur')})}}charge23(function(R){R.dans(b)})}})}

/* ---------- bandeau « C'est l'heure » ---------- */
function bandeau(){
if(role()!=='eleve'||!X('ch')||document.hidden){if(X('edb')&&(role()!=='eleve'||!X('ch')))X('edb').remove();return}
(OFF?Promise.resolve({ok:!!SAC,j:{due:dueSac()}}):api('/api/edt/maintenant').then(function(x){return x.net&&SAC?{ok:true,j:{due:dueSac()}}:x})).then(function(x){var d=x.ok&&x.j.due,o=X('edb'),f=X('edt');
var k=d?d.id+'|'+new Date().toDateString():'';try{cache=cache||sessionStorage.getItem('edt_tard')||''}catch(e){}
proposerParent(x.ok&&x.j.inviter&&!d&&!CH&&!o&&!(f&&f.classList.contains('on')));
if(!d||CH||cache===k||(f&&f.classList.contains('on'))){if(o)o.remove();return}
if(o)return;o=document.createElement('div');o.id='edb';o.setAttribute('role','status');
o.innerHTML='<span><b>📚 C’est l’heure d’étudier.</b><br>'+E(d.matiere)+', de '+H(d.debut)+' à '+H(d.fin)+'</span><button type="button" class="btn">Commencer</button><button type="button" class="lnk">Plus tard</button>';
var B=o.querySelectorAll('button');B[0].onclick=function(){o.remove();ouvrir('jour').then(function(){lancer({creneau:d.id})})};B[1].onclick=function(){cache=k;try{sessionStorage.setItem('edt_tard',k)}catch(e){}o.remove()};
document.body.appendChild(o)})}

function proposerParent(oui){var o=X('edpar');if(!oui||role()!=='eleve'||document.querySelector('.ov.on')){if(o)o.remove();return}if(o)return;o=document.createElement('div');o.id='edpar';o.setAttribute('role','status');
o.innerHTML='<span><b>👨‍👩‍👧 Ajoute ton parent.</b><br>Il pourra suivre ton travail chaque soir.</span><button type="button" class="btn">Ajouter</button><button type="button" class="lnk">Plus tard</button>';
var B=o.querySelectorAll('button');B[0].onclick=function(){o.remove();ouvrir('jour').then(inviter)};B[1].onclick=function(){o.remove();api('/api/edt/parent-tard',{})};document.body.appendChild(o)}
/* ---------- bouton du menu : remis à chaque affichage de l'espace ---------- */
function bouton(){
var r=role(),sb=document.querySelector('#ch .sbs');if(r==='enseignant'){cahier();return}if(window.S&&window.S.u&&(window.S.r==='visiteur'||window.S.u.libre)){libre(sb);if(!sb||CAND)bandeau();return}if(!sb||X('bedt')||(r!=='eleve'&&r!=='parent')){if(!sb)bandeau();return}
var b=document.createElement('button');b.type='button';b.className='btn o';b.id='bedt';b.textContent=r==='parent'?'Programme de mon enfant':'Mon emploi du temps';b.onclick=function(){ouvrir()};
if(r==='parent')setTimeout(function(){charge23(function(R){R.bouton()})},0);var nom=r==='parent'?'Mon compte':'Mon travail',d=[].filter.call(sb.querySelectorAll('details.sbg'),function(x){return x.firstChild&&x.firstChild.textContent===nom})[0];
if(d){d.insertBefore(b,d.children[1]||null);d.style.display=''}else sb.insertBefore(b,sb.firstChild);
bandeau()}
/* A18 : candidat-libre.js, chargé seulement pour un compte visiteur */
function charge18(f){if(window.JetsonLibre)return f(window.JetsonLibre);var s=X('libjs');if(s){s.addEventListener('load',function(){f(window.JetsonLibre)});return}s=document.createElement('script');s.id='libjs';s.src='/candidat-libre.js';s.onload=function(){f(window.JetsonLibre)};s.onerror=function(){s.remove()};document.head.appendChild(s)}
/* A23 : recharge-enfant.js, chargé seulement pour un parent */
function charge23(f){if(window.JetsonRecharge)return f(window.JetsonRecharge);var s=X('recjs');if(!s){s=document.createElement('script');s.id='recjs';s.src='/recharge-enfant.js';s.onerror=function(){s.remove()};document.head.appendChild(s)}s.addEventListener('load',function(){f(window.JetsonRecharge)})}
/* A24 : l'agent d'accès sur la page de connexion, et le téléphone reconnu une fois connecté */
var vuApp='';
/* A29 : « Invite un ami » : le code du lien est gardé jusqu'à la première connexion du nouvel élève */
var amiCode='';
function amiGarde(v){if(v===undefined){try{return amiCode||localStorage.getItem('edt_ami')||''}catch(e){return amiCode}}amiCode=v;try{if(v)localStorage.setItem('edt_ami',v);else localStorage.removeItem('edt_ami')}catch(e){}return v}
(function(){var m=/[?&]ami=([A-Za-z0-9]{6})(?:&|$)/.exec(location.search);if(!m)return;amiGarde(m[1].toUpperCase());try{history.replaceState(history.state,'',location.pathname+location.hash)}catch(e){}})();
function amiEleve(){return window.S&&window.S.u&&(window.S.r==='eleve'||window.S.r==='visiteur')}
function amiLier(){var c=amiGarde();if(!c||!amiEleve())return;net('/api/edt/ami-lier',{code:c}).then(function(x){if(x.net)return;amiGarde('');if(!x.ok)return;var o=document.createElement('div');o.id='edami';o.className='msg';o.setAttribute('role','status');o.style.cssText='position:fixed;left:12px;right:12px;bottom:90px;z-index:60;padding:14px;border-radius:14px;background:#0c3422;color:#fff;max-width:520px;margin:0 auto';o.innerHTML='🎁 '+E(x.j.message)+' <button type="button" class="lnk" style="color:#ffb347">D’accord</button>';o.querySelector('button').onclick=function(){o.remove()};document.body.appendChild(o)})}
function amiPage(){var f=X('f');if(!amiGarde()||!/^#inscription-(eleve|visiteur)$/.test(location.hash)||!f||X('amip'))return;var p=document.createElement('p');p.id='amip';p.className='msg';p.style.cssText='background:#fff3d6;color:#3b2500';p.textContent='🎁 Un ami t’a invité. Inscris-toi, travaille 3 jours, et vous recevez des crédits tous les deux.';var c=f.querySelector('.cols');if(c)c.insertAdjacentElement('beforebegin',p)}
var amiEnc=0;
function amiBouton(){var sb=document.querySelector('#ch .sbs');if(!sb||X('bami')||amiEnc||!amiEleve())return;amiEnc=1;net('/api/edt/ami').then(function(x){amiEnc=0;sb=document.querySelector('#ch .sbs');if(!x.ok||!x.j.actif||!sb||X('bami'))return;var b=document.createElement('button');b.type='button';b.className='btn o';b.id='bami';b.textContent='🎁 Invite un ami';
b.onclick=function(){var go=function(){window.JetsonAmi.ouvrir()};if(window.JetsonAmi)return go();var s=document.createElement('script');s.src='/invite-ami.js';s.onload=go;s.onerror=function(){s.remove()};document.head.appendChild(s)};
var d=[].filter.call(sb.querySelectorAll('details.sbg'),function(x){return x.firstChild&&x.firstChild.textContent==='Mon compte'})[0];if(d){d.appendChild(b);d.style.display=''}else sb.appendChild(b)})}
/* A30 : « Pack école » : le code de la classe du lien est gardé jusqu'à la première connexion de l'élève */
var ecCode='';
function ecGarde(v){if(v===undefined){try{return ecCode||localStorage.getItem('edt_ecole')||''}catch(e){return ecCode}}ecCode=v;try{if(v)localStorage.setItem('edt_ecole',v);else localStorage.removeItem('edt_ecole')}catch(e){}return v}
(function(){var m=/[?&]ecole=([A-Za-z0-9]{6})(?:&|$)/.exec(location.search);if(!m)return;ecGarde(m[1].toUpperCase());try{history.replaceState(history.state,'',location.pathname+location.hash)}catch(e){}})();
function ecoleEleve(){return window.S&&window.S.u&&(window.S.r==='eleve'||window.S.r==='visiteur')}
function ecoleLier(){var c=ecGarde();if(!c||!ecoleEleve())return;net('/api/edt/ecole-agir',{a:'rejoindre',code:c}).then(function(x){if(x.net)return;ecGarde('');if(!x.ok)return;var o=document.createElement('div');o.id='edecole';o.className='msg';o.setAttribute('role','status');o.style.cssText='position:fixed;left:12px;right:12px;bottom:90px;z-index:60;padding:14px;border-radius:14px;background:#0c3422;color:#fff;max-width:520px;margin:0 auto';o.innerHTML='🏫 '+E(x.j.message)+' <button type="button" class="lnk" style="color:#ffb347">D’accord</button>';o.querySelector('button').onclick=function(){o.remove()};document.body.appendChild(o)})}
function ecolePage(){var f=X('f');if(!ecGarde()||!/^#inscription-(eleve|visiteur)$/.test(location.hash)||!f||X('ecp'))return;var p=document.createElement('p');p.id='ecp';p.className='msg';p.style.cssText='background:#fff3d6;color:#3b2500';p.textContent='🏫 Ta classe t’a invité. Inscris-toi : tu rejoindras ta classe automatiquement.';var c=f.querySelector('.cols');if(c)c.insertAdjacentElement('beforebegin',p);else f.insertAdjacentElement('afterbegin',p)}
var ecEnc=0;
/* A31 : « Mon espace » : un seul bouton qui range tout le menu */
function espace(){if(window.JetsonEspace)return window.JetsonEspace.bouton();if(X('esjs'))return;var s=document.createElement('script');s.id='esjs';s.src='/mon-espace.js';s.onload=function(){if(window.JetsonEspace)window.JetsonEspace.bouton()};s.onerror=function(){s.remove()};document.head.appendChild(s)}
/* V74 : le bouton d'aide ouvre deux choix : la chaîne WhatsApp et l'aide */
var CHAINE='https://whatsapp.com/channel/0029Vb9S0uK9WtBz05Qgoa26';
function aide(){if(X('edaide'))return;var a=document.createElement('button');a.type='button';a.id='edaide';a.title='Besoin d’aide ?';a.setAttribute('aria-label','Besoin d’aide ? Ouvrir les choix');a.setAttribute('aria-expanded','false');a.setAttribute('aria-controls','edaidem');
a.innerHTML='<span id="edaidet" style="background:#fff;color:#10231a;border-radius:16px;padding:6px 10px;font:600 13px system-ui,Arial,sans-serif;box-shadow:0 2px 10px rgba(0,0,0,.3);white-space:nowrap">Besoin d’aide ?</span><span style="position:relative;display:block;width:40px;height:40px;flex:none"><img src="/icon-192.png" alt="" width="40" height="40" style="display:block;width:40px;height:40px;border-radius:50%;border:2px solid #fff;box-shadow:0 2px 10px rgba(0,0,0,.4)"><span style="position:absolute;right:-3px;bottom:-3px;background:#25d366;border:2px solid #fff;border-radius:50%;width:18px;height:18px;display:flex;align-items:center;justify-content:center;font-size:10px;line-height:1">💬</span></span>';
a.style.cssText='position:fixed;right:10px;bottom:12px;z-index:40;display:none;align-items:center;gap:8px;min-height:40px;width:auto;margin:0;padding:0;border:0;background:none;box-shadow:none;cursor:pointer';document.body.appendChild(a);
var m=document.createElement('div');m.id='edaidem';m.hidden=true;m.style.cssText='position:fixed;right:10px;z-index:41;width:270px;max-width:calc(100vw - 20px);box-sizing:border-box;padding:8px;border-radius:16px;background:#fff;box-shadow:0 6px 24px rgba(0,0,0,.35)';
var cs='display:flex;align-items:center;gap:10px;min-height:48px;box-sizing:border-box;padding:8px 12px;border-radius:11px;font:600 15px system-ui,Arial,sans-serif;text-decoration:none;';
m.innerHTML='<a id="edchaine" target="_blank" rel="noopener" href="'+CHAINE+'" style="'+cs+'background:#0c3422;color:#fff"><span aria-hidden="true">📢</span>Rejoindre la chaîne WhatsApp</a><a id="edaidew" target="_blank" rel="noopener" style="'+cs+'margin-top:6px;background:#e9f7ee;color:#10231a"><span aria-hidden="true">💬</span>Besoin d’aide ?</a>';document.body.appendChild(m);
function menu(v){m.hidden=!v;a.setAttribute('aria-expanded',v?'true':'false')}
a.onclick=function(){menu(m.hidden)};m.addEventListener('click',function(e){if(e.target.closest('a'))setTimeout(function(){menu(false)},200)});
document.addEventListener('click',function(e){if(!m.hidden&&!a.contains(e.target)&&!m.contains(e.target))menu(false)});
document.addEventListener('keydown',function(e){if(e.key==='Escape'&&!m.hidden){menu(false);a.focus()}});
function pos(){a.style.bottom=X('ch')?'104px':'12px';m.style.bottom=X('ch')?'152px':'60px'}pos();setInterval(pos,1500);
var o=window.JetsonEDT&&window.JetsonEDT.outils;(o?o.net('/api/edt/aide',{}):Promise.resolve({ok:false})).then(function(x){var n=x.ok&&x.j&&x.j.tel||'0556082847';X('edaidew').href='https://wa.me/225'+n+'?text='+encodeURIComponent('Bonjour Jetson AI, j’ai besoin d’aide.');a.style.display='flex';setTimeout(function(){var t=X('edaidet');if(t)t.style.display='none'},7000)})}
function insc(n){if(!/^#inscription-eleve/.test(location.hash))return;if(window.JetsonAnnu){if(!window.JetsonAnnu.inscription()&&(n||0)<12)setTimeout(function(){insc((n||0)+1)},250);return}if(!X('anjs')){var s=document.createElement('script');s.id='anjs';s.src='/annuaire-ecoles.js';s.onload=function(){insc(0)};s.onerror=function(){s.remove()};document.head.appendChild(s)}}
function roles(){if(!/^#inscription-/.test(location.hash))return;if(window.JetsonVoix){window.JetsonVoix.go(0);return}if(X('irjs'))return;var s=document.createElement('script');s.id='irjs';s.src='/inscription-roles.js';s.onerror=function(){s.remove()};document.head.appendChild(s)}
window.addEventListener('hashchange',function(){setTimeout(insc,80);setTimeout(roles,120)});setTimeout(aide,600);setTimeout(insc,400);setTimeout(roles,500);
function annuaire(){if(!(window.S&&/^(eleve|visiteur)$/.test(window.S.r)))return;if(window.JetsonAnnu){window.JetsonAnnu.init();window.JetsonAnnu.bouton();return}if(X('anjs'))return;var s=document.createElement('script');s.id='anjs';s.src='/annuaire-ecoles.js';s.onload=function(){if(window.JetsonAnnu){window.JetsonAnnu.init();window.JetsonAnnu.bouton()}};s.onerror=function(){s.remove()};document.head.appendChild(s)}
function ecoleBouton(){var sb=document.querySelector('#ch .sbs');if(!sb||X('becole')||ecEnc)return;ecEnc=1;net('/api/edt/ecole').then(function(x){ecEnc=0;sb=document.querySelector('#ch .sbs');if(!x.ok||!x.j.actif||!(x.j.peut_gerer||x.j.peut_rejoindre)||!sb||X('becole'))return;var b=document.createElement('button');b.type='button';b.className='btn o';b.id='becole';b.textContent=x.j.peut_gerer?'🏫 Pack école':'🏫 Ma classe';
b.onclick=function(){var go=function(){window.JetsonEcole.ouvrir()};if(window.JetsonEcole)return go();var s=document.createElement('script');s.src='/pack-ecole.js';s.onload=go;s.onerror=function(){s.remove()};document.head.appendChild(s)};
var d=[].filter.call(sb.querySelectorAll('details.sbg'),function(z){return z.firstChild&&z.firstChild.textContent==='Mon compte'})[0];if(d){d.appendChild(b);d.style.display=''}else sb.appendChild(b)})}
function acces(){var m=/^#connexion-(eleve|enseignant|parent|visiteur)$/.exec(location.hash),f=X('f');
if(window.S&&window.S.u&&X('ch')){var k=[window.S.r,window.S.u.nom,window.S.u.prenoms].join('|');if(vuApp!==k){vuApp=k;net('/api/edt/appareil',{}).then(function(x){if(!x.ok)vuApp='';else{amiLier();ecoleLier()}})}amiBouton();ecoleBouton();annuaire();espace();return}vuApp='';amiPage();ecolePage();
if(!m||!f||X('agb'))return;var b=f.querySelector('button[type=submit]');if(!b)return;var d=document.createElement('p');d.style.cssText='margin:14px 0 0;text-align:center';d.innerHTML='<button type="button" class="btn o" id="agb" style="width:100%">Je n’arrive pas à entrer</button>';b.insertAdjacentElement('afterend',d);
X('agb').onclick=function(){var z=f.elements[m[1]==='eleve'?'matricule':'tel'],k=z?z.value.trim():'',go=function(){window.JetsonAcces.ouvrir(m[1],k)};if(window.JetsonAcces)return go();var s=document.createElement('script');s.src='/agent-acces.js';s.onload=go;s.onerror=function(){s.remove()};document.head.appendChild(s)}}
function libre(sb){if(sb)charge18(function(L){L.bouton(sb)})}
/* A17 : l'écran de l'enseignant est dans un autre fichier, chargé seulement pour lui */
function cahier(){if(window.JetsonCahier){window.JetsonCahier.bouton();return}if(X('cahjs'))return;var s=document.createElement('script');s.id='cahjs';s.src='/cahier-classe.js';s.onload=function(){window.JetsonCahier&&window.JetsonCahier.bouton()};s.onerror=function(){s.remove()};document.head.appendChild(s)}
function veille(){var a=X('app');if(!a)return;new MutationObserver(function(){setTimeout(bouton,60);setTimeout(acces,60)}).observe(a,{childList:true});bouton();acces()}
document.addEventListener('click',function(e){var t=e.target.closest&&e.target.closest('.clr[data-t="etude"],.clr[data-t="agenda"],.clr[data-t="notes"],.clr[data-t="bilan"],.clr[data-t="objectif"]');if(!t)return;var c=X('clo');if(c)c.classList.remove('on');if(role()==='eleve')ouvrir(['agenda','notes','bilan'].indexOf(t.dataset.t)>=0?t.dataset.t:t.dataset.t==='objectif'?'obj':'jour');else if(role()==='parent'&&t.dataset.t==='bilan')ouvrir()});
document.addEventListener('visibilitychange',function(){if(!document.hidden)bandeau()});
setInterval(function(){bandeau();retour()},60000);
window.addEventListener('online',function(){essai=0;if(OFF)retour();else synchro(true)});
window.addEventListener('offline',function(){pret.then(function(){if(!SAC)return;if(role()==='eleve'){OFF=true;var f=X('edt');if(f&&f.classList.contains('on')&&!seance&&!mq&&!lect&&D){D=duSac();dessiner()}}else if(!role()){OFF=true;barre()}})});
/* déconnexion : on envoie ce qui reste, puis on efface tout du téléphone */
document.addEventListener('click',function(e){var t=e.target.closest&&e.target.closest('#lo');if(t){if(!OFF&&SORT&&(SORT.seances.length||SORT.agenda.length))net('/api/edt/sync',{seances:SORT.seances,agenda:SORT.agenda});vider()}},true);
window.addEventListener('hashchange',function(){if(window.S&&window.S.u&&role()==='eleve')setTimeout(function(){synchro(false)},5000)});
chLire();if(CH)chSuite();document.addEventListener('visibilitychange',function(){if(!document.hidden&&CH){chTic();chVeille()}});document.addEventListener('pointerdown',function(){if(CH)chAudio()},{passive:true});
setTimeout(guetter,300);setTimeout(function(){synchro(false)},2500);
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',veille);else veille();
window.JetsonEDT={outils:{X:X,E:E,H:H,vg:vg,net:net,fenetre:fenetre,role:role,J:J,JC:JC,du:du,mn:mn,coef:coef,opts:opts,dateFr:dateFr,dans:dans,pl:pl,haut:haut,charger:charger,dessiner:dessiner,fermer:fermer,vClasse:vClasse,ouvrirLecon:ouvrirLecon,synchro:synchro,bandeau:bandeau,bouton:bouton,
etat:function(){return{D:D,OFF:OFF,seance:seance,SAC:SAC}},aller:function(v,m){vue=v;msg=m||'';seance=null;prop=null;prop0=null;dessiner();haut()},erreur:function(m){msg=m;dessiner();haut()},plus:function(P){PLUS=P;CAND=P?1:0}},ouvrir:ouvrir,synchro:function(){return synchro(true)}};
})();
