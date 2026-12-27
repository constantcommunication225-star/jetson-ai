/* Jetson AI – ajout A31 : « Mon espace ». Un seul bouton dans le menu ; il ouvre quelques grosses cases qui rangent tous les boutons existants.
Rien n'est supprimé ni refait : chaque ligne appuie sur le vrai bouton du menu. « Voir tout le menu » remet l'ancien menu. */
(function(){'use strict';
if(window.JetsonEspace)return;var O=window.JetsonEDT.outils,X=O.X,E=O.E,ouv=-1,msg='';
var st=document.createElement('style');st.textContent='#ch .sbs.esp>*:not(#bespace):not(#btout){display:none!important}#bespace{width:100%;min-height:52px;font-size:1.05rem;margin:0 0 8px}#btout{width:100%;margin:8px 0 0;font-size:.9rem}#edt .esg{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:6px 0}#edt .est{position:relative;min-height:104px;border:2px solid #f28000;border-radius:16px;background:var(--bg,#fff);color:inherit;padding:12px 8px;text-align:center;font:inherit;cursor:pointer;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px}#edt .est b{font-size:1.05rem;overflow-wrap:anywhere}#edt .est span.e{font-size:1.7rem;line-height:1}#edt .est small{opacity:.7}#edt .est i{position:absolute;top:8px;right:10px;width:12px;height:12px;border-radius:50%;background:#d93025}#edt .esr{display:block;width:100%;text-align:left;min-height:50px;margin:0 0 8px;box-sizing:border-box;overflow-wrap:anywhere}';document.head.appendChild(st);
/* Pour chaque rôle : les cases, dans l'ordre, et les boutons du menu rangés dans chacune. « becole@classe » = « Ma classe » (élève), « becole@pack » = « Pack école » (celui qui paie). */
var ELEVE=[['📅','Mon travail',['bedt','bd','br','bmem','bc']],['🏫','Ma classe',['bj','bq','bdv','ban','bdr','becole@classe','bannu','bprof']],['🛠️','Mes outils',['bx','bvid','bfo']],['🪙','Mes crédits',['bcr','bami']],['⚙️','Mon compte',['bfam','bleg','bnv','bsec']]];
var PLAN={eleve:ELEVE,visiteur:ELEVE,
parent:[['👨‍👩‍👧','Mes enfants',['bedt','bfam','brec']],['🪙','Mes crédits',['bcr','becole@pack']],['📅','Mon travail',['bd','br','bmem','bc']],['🏫','Ma classe et outils',['bj','bq','bdv','bprof','bvid','bfo']],['⚙️','Mon compte',['bleg','bnv','bsec']]],
enseignant:[['📚','Mes classes',['bcah','bk','bdv','ban','bdr']],['🪙','Mes crédits',['bcr','becole@pack']],['🛠️','Mes outils',['bl','bmem','bc','bprof','bvid','bfo']],['⚙️','Mon compte',['bleg','bnv','bsec']]]};
function sb(){return document.querySelector('#ch .sbs')}
function el(j){var i=j.split('@')[0],e=X(i);if(!e||!sb()||!sb().contains(e))return null;if(i==='becole'){var p=/Pack école/.test(e.textContent);if(j!==(p?'becole@pack':'becole@classe'))return null}return e}
function cases(){var r=window.S&&window.S.r,P=(PLAN[r]||ELEVE).map(function(c){return[c[0],c[1],c[2].map(function(j){return el(j)?j:null}).filter(Boolean)]}),vus={};
P.forEach(function(c){c[2].forEach(function(j){vus[j.split('@')[0]]=1})});vus.bespace=vus.btout=1;
var autres=[].filter.call(sb().querySelectorAll('button'),function(b){return b.id&&!vus[b.id]}).map(function(b){return b.id});
if(autres.length){var d=P[P.length-1];d[2]=d[2].concat(autres)}
return P.filter(function(c){return c[2].length})}
function pastille(c){return c[2].some(function(j){var e=el(j),m=e&&/^bcr$/.test(j)&&/(\d+)\s*$/.exec(e.textContent);return m&&+m[1]<=3})}
function vue(){var o=X('edt');if(!o||!o.classList.contains('on')||X('edti').textContent!=='Mon espace')return;var C=cases(),h='';
if(ouv<0||!C[ouv]){ouv=-1;h='<div class="esg">'+C.map(function(c,i){return'<button type="button" class="est" data-es-c="'+i+'"><span class="e" aria-hidden="true">'+c[0]+'</span><b>'+E(c[1])+'</b><small>'+c[2].length+' ›</small>'+(pastille(c)?'<i title="Presque plus de crédits"></i>':'')+'</button>'}).join('')+'</div>'}
else{var c=C[ouv];h='<p style="margin:0 0 10px"><button type="button" class="lnk" data-es-c="-1">‹ Mon espace</button></p><p style="margin:0 0 10px"><b>'+c[0]+' '+E(c[1])+'</b></p>'+c[2].map(function(j){var e=el(j);return e?'<button type="button" class="btn o esr" data-es-b="'+E(j)+'">'+E((e.textContent||'').trim())+'</button>':''}).join('')}
X('edc').innerHTML=h}
function ouvrir(){var c=X('ch');if(c)c.classList.remove('open');O.fenetre().classList.add('on');X('edti').textContent='Mon espace';ouv=-1;vue();X('edf').focus()}
document.addEventListener('click',function(e){var t=e.target.closest&&e.target.closest('#edt [data-es-c],#edt [data-es-b]');if(!t)return;
if(t.hasAttribute('data-es-c')){ouv=+t.getAttribute('data-es-c');vue();var f=X('edc').querySelector('button');if(f)f.focus({preventScroll:true});return}
var b=X(t.getAttribute('data-es-b').split('@')[0]);if(!b)return;O.fermer();setTimeout(function(){b.click()},350)});
function tout(){var s=sb();if(!s)return;var on=!s.classList.contains('esp');try{localStorage.setItem('edt_menu_tout',on?'':'1')}catch(x){}s.classList.toggle('esp',on);var t=X('btout');if(t)t.textContent=on?'Voir tout le menu':'Menu simple'}
function bouton(){var s=sb();if(!s)return;var plie=true;try{plie=!localStorage.getItem('edt_menu_tout')}catch(x){}
if(!X('bespace')){var b=document.createElement('button');b.type='button';b.className='btn';b.id='bespace';b.textContent='🏠 Mon espace';b.onclick=ouvrir;s.insertBefore(b,s.firstChild);var t=document.createElement('button');t.type='button';t.className='lnk';t.id='btout';t.onclick=tout;s.appendChild(t);s.classList.toggle('esp',plie);t.textContent=plie?'Voir tout le menu':'Menu simple'}
else if(X('btout')&&X('btout').parentNode!==s)s.appendChild(X('btout'))}
window.JetsonEspace={bouton:bouton,ouvrir:ouvrir}})();
