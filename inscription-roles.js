/* Jetson AI – A43/A44 : formulaires d'inscription parent / enseignant / visiteur allégés + inscription à la voix.
   Ajout séparé : ne modifie aucun fichier existant. Chargé par emploi-du-temps.js sur #inscription-… */
(function () {
  'use strict';
  if (window.JetsonVoix) return;
  var X = function (i) { return document.getElementById(i) };
  var role = function () { var m = /^#inscription-(\w+)/.exec(location.hash); return m ? m[1] : '' };

  /* ---------- A43 : nettoyage des formulaires ---------- */
  function sup(f, n) { [].slice.call(f.querySelectorAll('[name=' + n + ']')).forEach(function (q) { var w = q.closest('fieldset') || q.closest('label'); if (w) w.remove() }) }
  function ens(f) {
    if (X('ecrens')) return;
    var fe = f.querySelector('[name=etab]'), fs = fe && fe.closest('fieldset'), lv = f.querySelector('[name=ville]'), lvl = lv && lv.closest('label'), rg = f.querySelector('[name=region]');
    if (!fs || !lvl || !rg) return;
    var le = document.createElement('label'); le.className = 'f'; le.id = 'ecrens';
    le.innerHTML = '<span>École</span><select name="ecole" style="width:100%"><option value="">Choisis ton école</option></select>';
    var ll = document.createElement('label'); ll.className = 'f'; ll.id = 'ecrensl'; ll.style.display = 'none';
    ll.innerHTML = '<span>Nom de ton école</span><input name="ecole_libre" type="text" placeholder="Écris le nom de ton école" maxlength="80" disabled>';
    var cols = fs.parentNode; var ordre = [fs, rg.closest('label'), lvl, le, ll];
    var ref = ordre[0]; ordre.slice(1).forEach(function (x) { ref.after(x); ref = x });
    var se = le.querySelector('select'), li = ll.querySelector('input'), L = [];
    function tpe() { var c = f.querySelector('[name=etab]:checked'); return c ? (c.value === 'Privé' ? 'prive' : 'public') : '' }
    function remplir() {
      var c = se.value;
      se.innerHTML = '<option value="">Choisis ton école</option>' + L.filter(function (x) { return x.type === tpe() }).map(function (x) { return '<option value="' + x.id + '"' + (String(x.id) === c ? ' selected' : '') + '>' + x.nom.replace(/</g, '&lt;') + '</option>' }).join('') + '<option value="__autre"' + (c === '__autre' ? ' selected' : '') + '>Mon école n’est pas dans la liste</option>';
      var a = se.value === '__autre'; ll.style.display = a ? '' : 'none'; li.disabled = !a
    }
    function charger() {
      if (!rg.value || !lv.value) { L = []; remplir(); return }
      fetch('/api/edt/annuaire-liste', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ region: rg.value, ville: lv.value }) }).then(function (r) { return r.json() }).then(function (j) { L = (j && j.ecoles) || []; remplir() }).catch(function () { L = []; remplir() })
    }
    [].forEach.call(f.querySelectorAll('[name=etab]'), function (r) { r.addEventListener('change', function () { se.value = ''; remplir() }) });
    rg.addEventListener('change', function () { se.value = ''; L = []; remplir() });
    lv.addEventListener('change', function () { se.value = ''; charger() });
    se.addEventListener('change', remplir);
    remplir()
  }
  function nettoyer() {
    var f = document.getElementById('f'), r = role();
    if (!f || !/^(parent|enseignant)$/.test(r)) return;
    sup(f, 'hab'); sup(f, 'email');
    if (r === 'enseignant') ens(f)
  }

  /* ---------- A44 : outils de langue ---------- */
  function norm(s) {
    s = String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’']/g, ' ').replace(/[^a-z0-9 ]/g, ' ');
    s = s.replace(/\bsixieme\b/g, '6e').replace(/\bcinquieme\b/g, '5e').replace(/\bquatrieme\b/g, '4e').replace(/\btroisieme\b/g, '3e').replace(/\bseconde?\b/g, '2nde').replace(/\bpremiere\b/g, '1ere').replace(/\b(\d)\s?(eme|e)\b/g, '$1e');
    return s.replace(/\s+/g, ' ').trim()
  }
  function lev(a, b) {
    var m = a.length, n = b.length, d = [], i, j;
    for (i = 0; i <= m; i++) { d[i] = [i]; } for (j = 1; j <= n; j++) d[0][j] = j;
    for (i = 1; i <= m; i++) for (j = 1; j <= n; j++) d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
    return d[m][n]
  }
  function score(a, b) {
    a = norm(a); b = norm(b); if (!a || !b) return 0; if (a === b) return 1;
    var s1 = 1 - lev(a, b) / Math.max(a.length, b.length), ta = a.split(' '), tb = b.split(' '), c = 0;
    ta.forEach(function (t) { if (t.length > 1 && tb.some(function (u) { return u === t || (t.length > 3 && lev(t, u) <= 1) })) c++ });
    var s2 = c / Math.max(ta.length, tb.length);
    if (b.indexOf(a) >= 0 && a.length >= 4) s2 = Math.max(s2, .8);
    return Math.max(s1, s2)
  }
  var UN = { zero: 0, un: 1, une: 1, deux: 2, trois: 3, quatre: 4, cinq: 5, six: 6, sept: 7, huit: 8, neuf: 9, dix: 10, onze: 11, douze: 12, treize: 13, quatorze: 14, quinze: 15, seize: 16, vingt: 20, trente: 30, quarante: 40, cinquante: 50, soixante: 60 };
  function nombre(t) {
    var w = norm(t).split(' ').filter(function (x) { return x && x !== 'et' }), tot = 0, cur = 0, pr = '';
    if (!w.length) return null;
    for (var i = 0; i < w.length; i++) {
      var x = w[i].replace(/^(cents|vingts)$/, function (m) { return m === 'cents' ? 'cent' : 'vingt' });
      if (/^\d+$/.test(x)) cur += +x;
      else if (x === 'vingt' && pr === 'quatre') cur = cur - 4 + 80;
      else if (x in UN) cur += UN[x];
      else if (x === 'cent') cur = (cur || 1) * 100;
      else if (x === 'mille') { tot += (cur || 1) * 1000; cur = 0 }
      else return null;
      pr = x
    }
    return tot + cur
  }
  var MOIS = ['janvier', 'fevrier', 'mars', 'avril', 'mai', 'juin', 'juillet', 'aout', 'septembre', 'octobre', 'novembre', 'decembre'];
  function date(t) {
    var n = norm(t).replace(/\b(premier|1er)\b/, '1'), j, m, a, r;
    if ((r = /^(\d{1,2}) (\d{1,2}) (\d{4})$/.exec(n))) { j = +r[1]; m = +r[2]; a = +r[3] }
    else {
      var k = -1; MOIS.forEach(function (x, i) { if (k < 0 && new RegExp('\\b' + x + '\\b').test(n)) k = i });
      if (k < 0) return null; m = k + 1;
      var p = n.split(MOIS[k]); j = nombre(p[0]); a = nombre(p[1]);
      if (a !== null && a < 100) a += a > 30 ? 1900 : 2000
    }
    var an = new Date().getFullYear();
    if (!j || !m || !a || j > 31 || m > 12 || a < 1950 || a > an) return null;
    var d = new Date(a, m - 1, j); if (d.getMonth() !== m - 1) return null;
    return { v: a + '-' + ('0' + m).slice(-2) + '-' + ('0' + j).slice(-2), dit: j + ' ' + MOIS[m - 1] + ' ' + a }
  }
  var LET = { be: 'B', bee: 'B', ce: 'C', se: 'C', de: 'D', dee: 'D', effe: 'F', ef: 'F', ge: 'G', je: 'G', ji: 'G', ache: 'H', hache: 'H', ash: 'H', ka: 'K', elle: 'L', el: 'L', emme: 'M', em: 'M', enne: 'N', en: 'N', pe: 'P', pee: 'P', ku: 'Q', cu: 'Q', erre: 'R', er: 'R', esse: 'S', es: 'S', te: 'T', tee: 'T', ve: 'V', vee: 'V', iks: 'X', ix: 'X', igrec: 'Y', zede: 'Z', zed: 'Z' };
  function alnum(t) {
    var w = norm(t).split(' '), o = '';
    for (var i = 0; i < w.length; i++) {
      var x = w[i]; if (!x) continue;
      if (/^\d+$/.test(x)) o += x;
      else if (x in UN && UN[x] < 10) o += UN[x];
      else if (x === 'double' && w[i + 1] && (/^\d$/.test(w[i + 1]) || (w[i + 1] in UN && UN[w[i + 1]] < 10))) { var q = /^\d$/.test(w[i + 1]) ? w[i + 1] : UN[w[i + 1]]; o += q + '' + q; i++ }
      else if (/^[a-z]$/.test(x)) o += x.toUpperCase();
      else if (x in LET) o += LET[x];
      else if (/^[a-z0-9]{2,}$/.test(x)) o += x.toUpperCase();
    }
    return o
  }
  function epeler(t) {
    var w = norm(t).split(' '), o = '';
    w.forEach(function (x) { if (/^[a-z]$/.test(x)) o += x; else if (x === 'a' || x === 'e' || x === 'o' || x === 'i' || x === 'u') o += x; else if (x in LET) o += LET[x].toLowerCase(); else if (x === 'tiret') o += '-' });
    return o
  }
  function majuscules(s) { return String(s).replace(/\b([a-zà-ÿ])([a-zà-ÿ'’-]*)/gi, function (m, a, b) { return a.toUpperCase() + b.toLowerCase() }).trim() }
  function ouinon(t) {
    var n = norm(t); if (!n) return null;
    if (/\b(non|pas|faux|incorrect|refaire|recommence|erreur)\b/.test(n)) return false;
    if (/\b(oui|ouais|ouai|exact|correct|d accord|ok|bon|c est ca|c est bon|voila|yes)\b/.test(n)) return true;
    return null
  }

  /* ---------- A44 : lecture du formulaire ---------- */
  var QU = {
    matricule: 'Dis ton matricule, un chiffre ou une lettre à la fois.',
    nom: 'Dis ton nom de famille.', prenoms: 'Dis tes prénoms.',
    etab: 'Ton école est publique ou privée ?', region: 'Dans quelle région se trouve ton école ?', ville: 'Dans quelle ville ou localité ?',
    ecole: 'Dis le nom de ton école.', ecole_libre: 'Dis le nom de ton école.',
    niveau: 'Tu es au collège ou au lycée ?', etudes: 'Dans quelle classe es-tu ?', serie: 'Quelle est ta série ? A, C ou D ?',
    naissance: 'Quelle est ta date de naissance ? Dis le jour, le mois et l’année.', genre: 'Es-tu un garçon ou une fille ?',
    tel: 'Dis le numéro de téléphone, un chiffre à la fois.', code_prof: 'Dis le code de validation, un chiffre ou une lettre à la fois.',
    age: 'Dans quelle tranche d’âge es-tu ?', pays: 'Dans quel pays vis-tu ?'
  };
  function question(n, r) {
    var q = QU[n] || ('Dis : ' + n);
    if (r === 'parent') q = q.replace('ton école', 'l’école de tes enfants').replace('Dans quelle région se trouve ton école', 'Dans quelle région se trouve l’école de tes enfants').replace('Dis le nom de ton école', 'Dis le nom de l’école de ton enfant').replace('Dis le numéro de téléphone', 'Dis ton numéro WhatsApp').replace('Es-tu un garçon ou une fille ?', 'Es-tu un homme ou une femme ?').replace('Dis ton nom de famille', 'Dis ton nom de famille');
    if (r === 'enseignant') q = q.replace('Es-tu un garçon ou une fille ?', 'Es-tu un homme ou une femme ?').replace('Tu es au collège ou au lycée ?', 'Tu enseignes au collège ou au lycée ?');
    if (r === 'eleve' && n === 'tel') q = 'Dis le numéro WhatsApp de ton parent, un chiffre à la fois.';
    return q
  }
  function visible(e) { return !e.disabled && e.offsetParent !== null }
  function champs(f, fait) {
    var vus = {}, L = [];
    [].forEach.call(f.elements, function (e) {
      var n = e.name; if (!n || vus[n] || fait[n] || /^(pin|pin2|charte)$/.test(n)) return;
      if (e.type === 'radio') {
        var g = [].filter.call(f.querySelectorAll('[name=' + n + ']'), visible); if (!g.length) return; vus[n] = 1;
        if (g.some(function (x) { return x.checked })) return;
        L.push({ n: n, k: 'choix', radios: g, opts: g.map(function (x) { return { v: x.value, t: x.value } }) }); return
      }
      if (!visible(e)) return; vus[n] = 1;
      if (e.tagName === 'SELECT') {
        if (e.value) return;
        L.push({ n: n, k: 'choix', el: e, opts: [].filter.call(e.options, function (o) { return o.value }).map(function (o) { return { v: o.value, t: o.textContent } }) }); return
      }
      if (e.value) return;
      L.push({ n: n, k: n === 'naissance' ? 'date' : n === 'tel' ? 'tel' : /^(matricule|code_prof)$/.test(n) ? 'code' : 'texte', el: e })
    });
    return L
  }
  function poser(el, v) {
    var p = el.tagName === 'SELECT' ? HTMLSelectElement.prototype : HTMLInputElement.prototype, d = Object.getOwnPropertyDescriptor(p, 'value');
    if (d && d.set) d.set.call(el, v); else el.value = v;
    el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true }))
  }
  function interpreter(d, t, ep) {
    var n, r;
    if (d.k === 'texte') {
      if (ep) { n = epeler(t); if (n.length < 2) return null; return { dit: n.split('').join(' '), ok: function () { poser(d.el, majuscules(n)) } } }
      n = majuscules(t.replace(/[.,;!?]/g, '')); if (n.length < 2) return null;
      return { dit: n, ok: function () { poser(d.el, n) } }
    }
    if (d.k === 'tel') {
      n = alnum(t).replace(/\D/g, ''); if (n.length !== 10) return { err: 'Il me faut 10 chiffres. J’en ai entendu ' + n.length + '.' };
      return { dit: n.split('').join(' '), ok: function () { poser(d.el, n) } }
    }
    if (d.k === 'code') {
      n = alnum(t); if (n.length < 4) return null;
      return { dit: n.split('').join(' '), ok: function () { poser(d.el, n) } }
    }
    if (d.k === 'date') {
      r = date(t); if (!r) return null;
      return { dit: r.dit, ok: function () { poser(d.el, r.v) } }
    }
    var nt = norm(t), o = d.opts.slice();
    if (d.n === 'ecole') o.push({ v: '__autre', t: 'Mon école n’est pas dans la liste' });
    if (d.n === 'genre') {
      if (/\b(garcon|masculin|homme|monsieur|papa)\b/.test(nt)) r = o.filter(function (x) { return /masc/i.test(x.t) })[0];
      else if (/\b(fille|feminin|femme|madame|maman|dame)\b/.test(nt)) r = o.filter(function (x) { return /f[ée]m/i.test(x.t) })[0]
    } else if (d.n === 'serie') {
      var m = nt.split(' ').filter(function (x) { return /^[a-z]$/.test(x) }).pop(); if (m) r = o.filter(function (x) { return norm(x.t) === m })[0]
    } else if (d.n === 'etab') {
      r = /\bpriv/.test(nt) ? o.filter(function (x) { return /priv/i.test(x.t) })[0] : /\bpubli/.test(nt) ? o.filter(function (x) { return /publi/i.test(x.t) })[0] : null
    }
    if (!r) { var b = 0; o.forEach(function (x) { var s = score(t, x.t); if (s > b) { b = s; r = x } }); if (b < .55) r = null }
    if (!r) return null;
    return { dit: r.t, ok: function () { if (d.radios) { var q = d.radios.filter(function (x) { return x.value === r.v })[0]; q.checked = true; q.dispatchEvent(new Event('input', { bubbles: true })); q.dispatchEvent(new Event('change', { bubbles: true })) } else poser(d.el, r.v) } }
  }

  /* ---------- A44 : voix (injectable pour les tests) ---------- */
  var IO = {
    ok: function () { return !!(window.SpeechRecognition || window.webkitSpeechRecognition) && !!window.speechSynthesis },
    dire: function (txt) {
      return new Promise(function (res) {
        try {
          var u = new SpeechSynthesisUtterance(txt), fin = false; u.lang = 'fr-FR'; u.rate = .92;
          var v = (speechSynthesis.getVoices() || []).filter(function (x) { return /^fr/i.test(x.lang) })[0]; if (v) u.voice = v;
          function go() { if (!fin) { fin = true; res() } }
          u.onend = go; u.onerror = go; setTimeout(go, txt.length * 110 + 2500); speechSynthesis.cancel(); speechSynthesis.speak(u)
        } catch (e) { res() }
      })
    },
    ecouter: function () {
      return new Promise(function (res) {
        var SR = window.SpeechRecognition || window.webkitSpeechRecognition, fini = false, r, to;
        function fin(t) { if (fini) return; fini = true; clearTimeout(to); try { r.stop() } catch (e) { } res(t || '') }
        try { r = new SR(); r.lang = 'fr-FR'; r.interimResults = false; r.maxAlternatives = 1; r.onresult = function (e) { fin(e.results[0][0].transcript) }; r.onerror = function () { fin('') }; r.onend = function () { fin('') }; to = setTimeout(function () { fin('') }, 11000); r.start() } catch (e) { fin('') }
      })
    }
  };
  var P = null, stop = false, saute = null, tourne = false;
  function panneau() {
    if (P) return P; P = document.createElement('div'); P.id = 'vxp'; P.setAttribute('role', 'status'); P.setAttribute('aria-live', 'polite');
    P.style.cssText = 'position:fixed;left:10px;right:10px;bottom:64px;z-index:45;background:#0c3422;color:#fff;border-radius:16px;padding:12px 14px;max-width:520px;margin:0 auto;box-shadow:0 10px 30px rgba(0,0,0,.4);font:16px/1.4 system-ui,Arial,sans-serif';
    P.innerHTML = '<div id="vxt" style="font-weight:700"></div><div id="vxd" style="opacity:.85;margin-top:4px;min-height:1.2em"></div><div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap"><button type="button" id="vxs" style="min-height:44px;padding:0 14px;border-radius:12px;border:0;background:#fff;color:#0c3422;font:700 15px system-ui">✋ Je tape moi-même</button><button type="button" id="vxx" style="min-height:44px;padding:0 14px;border-radius:12px;border:1px solid #fff;background:none;color:#fff;font:700 15px system-ui">⏹ Arrêter</button></div>';
    document.body.appendChild(P);
    X('vxs').onclick = function () { if (saute) saute() };
    X('vxx').onclick = function () { stop = true; try { speechSynthesis.cancel() } catch (e) { } if (saute) saute(); fermer() };
    return P
  }
  function fermer() { if (P) { P.remove(); P = null } tourne = false; var b = X('vxbtn'); if (b) b.disabled = false; [].forEach.call(document.querySelectorAll('[data-vx]'), function (e) { e.style.outline = ''; e.removeAttribute('data-vx') }) }
  function aff(t, d) { panneau(); X('vxt').textContent = t; X('vxd').textContent = d || '' }
  function dire(t) { aff('🔊 ' + t); return IO.dire(t) }
  function ecoute() { aff('🎤 Je t’écoute…', ''); return IO.ecouter().then(function (t) { if (t) aff('🎤 J’ai entendu : ' + t); return t }) }
  function attendre(cond, ms) { return new Promise(function (res) { var t0 = Date.now(); (function b() { if (cond() || stop || Date.now() - t0 > ms) return res(cond()); setTimeout(b, 150) })() }) }
  function surligner(d) { [].forEach.call(document.querySelectorAll('[data-vx]'), function (e) { e.style.outline = ''; e.removeAttribute('data-vx') }); var e = d.el || d.radios[0], w = e.closest('label,fieldset') || e; w.setAttribute('data-vx', '1'); w.style.outline = '3px solid #f28000'; if (w.scrollIntoView) w.scrollIntoView({ block: 'center' }) }

  async function champ(d, r) {
    surligner(d);
    if (d.k === 'choix' && d.el) { await attendre(function () { return [].filter.call(d.el.options, function (o) { return o.value }).length > 0 }, 5000); d.opts = [].filter.call(d.el.options, function (o) { return o.value }).map(function (o) { return { v: o.value, t: o.textContent } }) }
    for (var tent = 0; tent < 3 && !stop; tent++) {
      var ep = tent === 2 && d.k === 'texte';
      await dire(ep ? 'Épelle les lettres une par une.' : (tent ? 'Essayons encore. ' : '') + question(d.n, r));
      if (stop) return 'stop';
      var t = await ecoute(); if (stop) return 'stop';
      if (!t) { await dire('Je n’ai rien entendu.'); continue }
      if (/\b(je tape|je passe|moi meme)\b/.test(norm(t))) return 'main';
      var x = interpreter(d, t, ep);
      if (x && x.err) { await dire(x.err); continue }
      if (!x) { await dire('Je n’ai pas compris.'); if (d.k === 'choix' && d.opts.length <= 6 && tent === 1) await dire('Les choix sont : ' + d.opts.map(function (o) { return o.t }).join(', ') + '.'); continue }
      await dire('Tu as dit : ' + x.dit + '. C’est bien ça ?');
      var y = ouinon(await ecoute()); if (stop) return 'stop';
      if (y === null) { await dire('Dis oui ou non.'); y = ouinon(await ecoute()) }
      if (y === true) { x.ok(); aff('✅ ' + x.dit); return 'ok' }
    }
    return 'main'
  }
  async function lancer() {
    var f = document.getElementById('f'), r = role(); if (!f || tourne) return;
    tourne = true; stop = false; var b = X('vxbtn'); if (b) b.disabled = true;
    var fait = {}, pas = 0, tout = [];
    await dire('Bonjour. Je vais te poser des questions. Réponds après chaque question. Pour ton code secret, tu le tapes toi-même.');
    while (!stop) {
      await attendre(function () { return champs(f, fait).length > 0 }, 2500);
      var L = champs(f, fait); if (!L.length) break;
      var d = L[0]; fait[d.n] = 1;
      var s = await champ(d, r); if (stop) break;
      if (s === 'main') {
        await dire('Remplis ce champ toi-même. Puis appuie sur continuer.');
        aff('✋ Remplis : ' + (question(d.n, r)), 'Quand c’est fait, ça continue tout seul.');
        X('vxs').textContent = '➡️ Continuer';
        await new Promise(function (res) { var ok = function () { var e = d.el || d.radios[0]; return d.radios ? d.radios.some(function (q) { return q.checked }) : !!d.el.value }; saute = res; attendre(ok, 120000).then(res) });
        saute = null; if (X('vxs')) X('vxs').textContent = '✋ Je tape moi-même'
      }
      tout.push(d.n); if (++pas > 30) break
    }
    if (!stop) {
      aff('✅ C’est fini', 'Regarde l’écran, puis tape ton code secret.');
      await IO.dire('C’est fini. Regarde l’écran pour vérifier. Maintenant, tape ton code secret deux fois, coche la case, et appuie sur le bouton.');
      var p = f.querySelector('[name=pin]'); if (p && p.scrollIntoView) { p.scrollIntoView({ block: 'center' }); try { p.focus() } catch (e) { } }
    }
    fermer()
  }
  function bouton() {
    var f = document.getElementById('f'), r = role(); if (!f || !/^(eleve|parent|enseignant|visiteur)$/.test(r) || X('vxbtn')) return !!X('vxbtn');
    var cols = f.querySelector('.cols'); if (!cols) return false;
    var w = document.createElement('div'); w.style.cssText = 'margin:6px 0 12px';
    w.innerHTML = '<button type="button" id="vxbtn" style="display:block;width:100%;min-height:52px;border-radius:14px;border:2px solid #128048;background:#e9f7ef;color:#0c3422;font:700 17px system-ui,Arial,sans-serif">🎤 Je remplis avec ma voix</button><div id="vxmsg" style="font:14px system-ui;margin-top:6px;opacity:.8">Pour ceux qui ne savent pas lire : l’application te pose les questions et tu réponds.</div>';
    cols.before(w);
    X('vxbtn').onclick = function () { if (!IO.ok()) { X('vxmsg').textContent = 'Ton téléphone ne comprend pas la voix. Ouvre Jetson AI avec Google Chrome.'; return } lancer() };
    return true
  }
  function go(n) {
    n = n || 0; var f = document.getElementById('f');
    if (!/^#inscription-/.test(location.hash)) return;
    if (!f || !f.querySelector('.cols')) { if (n < 24) setTimeout(function () { go(n + 1) }, 250); return }
    nettoyer(); bouton();
    if (n < 16) setTimeout(function () { go(n + 1) }, 400)
  }
  window.JetsonVoix = { go: go, io: IO, norm: norm, nombre: nombre, date: date, alnum: alnum, epeler: epeler, score: score, ouinon: ouinon, lancer: lancer, majuscules: majuscules, arreter: function () { stop = true; fermer() } };
  go(0)
})();
