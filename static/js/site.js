/* --- Панел „Приказ и приступачност” (исте опције као на новом ОРС сајту, ors-website static/js/site.js).
   Опције су класе на <html>; избор се памти у localStorage (кључеви ri-*), не шаље се никоме.
   Скрипта у <head> (prikaz.py, GLAVA_SKRIPTA) их примењује пре првог приказа. --- */
(function(){
  var html = document.documentElement;
  var prozor = document.getElementById('prikaz-prozor');
  var dugmad = document.querySelectorAll('.prikaz-dugme');
  function procitaj(k){ try { return localStorage.getItem(k); } catch(e){ return null; } }
  function sacuvaj(k, v){ try { localStorage.setItem(k, v); } catch(e){} }
  function obrisi(k){ try { localStorage.removeItem(k); } catch(e){} }
  var OPCIJE = {
    disleksija: ['disleksija', 'ri-disleksija'], kontrast: ['visok-kontrast', 'ri-kontrast'],
    razmak: ['razmak', 'ri-razmak'], levo: ['levo', 'ri-levo'], linkovi: ['istaknuti-linkovi', 'ri-linkovi'],
    mirno: ['mirno', 'ri-mirno'], kursor: ['veliki-kursor', 'ri-kursor'],
    lenjir: ['lenjir-ukljucen', 'ri-lenjir'], slike: ['bez-slika', 'ri-slike'], citanje: ['rezim-citanja', 'ri-citanje'],
    citljiv: ['citljiv-font', 'ri-citljiv'], mete: ['velike-mete', 'ri-mete'],
    naglas: ['naglas', 'ri-naglas'], maska: ['maska-ukljucena', 'ri-maska'], pojmovi: ['pojmovi-otvoreni', 'ri-pojmovi']
  };
  var VIDOVI = ['sivo', 'prigusene', 'tople', 'jace', 'crveno-zelena', 'plavo-zuta'];
  var PROFILI = {
    vid: { velicina: 2, opcije: ['kontrast', 'linkovi', 'kursor'] },
    disleksija: { opcije: ['disleksija', 'razmak', 'levo', 'lenjir'] },
    migrena: { opcije: ['mirno', 'slike'], vid: 'prigusene' },
    ruke: { opcije: ['mete', 'kursor', 'mirno'] },
    stariji: { velicina: 1, opcije: ['citljiv', 'razmak', 'linkovi', 'kursor'] }
  };
  var mqTema = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;
  var mqPokret = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  var lenjirEl = null;

  function oznaci(sel, da){ if(!prozor) return; var b = prozor.querySelector(sel); if(b) b.setAttribute('aria-pressed', da ? 'true' : 'false'); }
  function postaviOpciju(ime, da, pamti){
    html.classList.toggle(OPCIJE[ime][0], da);
    oznaci('[data-opcija="' + ime + '"]', da);
    if(pamti) sacuvaj(OPCIJE[ime][1], da ? '1' : '0');
    if(ime === 'lenjir' || ime === 'maska') lenjir(html.classList.contains('lenjir-ukljucen') || html.classList.contains('maska-ukljucena'));
    if(ime === 'naglas' || ime === 'pojmovi') document.dispatchEvent(new CustomEvent('ri-' + ime));
    if(ime === 'disleksija' || ime === 'citljiv' || ime === 'mete') document.dispatchEvent(new CustomEvent('ri-velicina'));
    if(ime === 'mirno'){
      if(pamti) html.classList.toggle('pokreti', !da);
      document.dispatchEvent(new CustomEvent('ri-pokreti'));
    }
  }
  function postaviVid(v, pamti){
    if(VIDOVI.indexOf(v) < 0) v = '';
    VIDOVI.forEach(function(x){ html.classList.toggle('vid-' + x, x === v); });
    if(prozor) prozor.querySelectorAll('[data-vid]').forEach(function(b){ b.setAttribute('aria-pressed', b.getAttribute('data-vid') === v ? 'true' : 'false'); });
    if(pamti){ if(v) sacuvaj('ri-vid', v); else obrisi('ri-vid'); }
  }
  function trenutnaVelicina(){ return html.classList.contains('ogroman-tekst') ? 3 : html.classList.contains('najveci-tekst') ? 2 : html.classList.contains('veci-tekst') ? 1 : 0; }
  function postaviVelicinu(n, pamti){
    /* 4. величина (Највећа) задржава и класу najveci-tekst, па важе сва правила за преламање менија и текста */
    html.classList.toggle('veci-tekst', n === 1); html.classList.toggle('najveci-tekst', n >= 2); html.classList.toggle('ogroman-tekst', n === 3);
    if(prozor) prozor.querySelectorAll('[data-velicina]').forEach(function(b){ b.setAttribute('aria-pressed', +b.getAttribute('data-velicina') === n ? 'true' : 'false'); });
    if(pamti) sacuvaj('ri-velicina', String(n));
    document.dispatchEvent(new CustomEvent('ri-velicina'));
  }
  /* Тамни режим: прати систем док посетилац не изабере сам (data-theme у style.css) */
  function tamna(){ var t = html.getAttribute('data-theme'); return t === 'dark' || (t !== 'light' && !!(mqTema && mqTema.matches)); }
  function postaviTemu(da, pamti){
    if(pamti){ html.setAttribute('data-theme', da ? 'dark' : 'light'); sacuvaj('ri-tema', da ? 'tamna' : 'svetla'); }
    oznaci('[data-opcija="tema"]', tamna());
    var tc = document.querySelector('meta[name="theme-color"]');
    if(tc) tc.setAttribute('content', tamna() ? '#18171D' : '#B5010C');
  }
  /* Лењир за читање: трака прати миш, прст или фокус тастатуре */
  function pomeri(y){ if(lenjirEl) lenjirEl.style.transform = 'translateY(' + Math.round(y - lenjirEl.offsetHeight / 2) + 'px)'; }
  function naPokret(e){ pomeri(e.clientY); }
  function naFokus(e){ var r = e.target.getBoundingClientRect && e.target.getBoundingClientRect(); if(r && !(prozor && prozor.contains(e.target))) pomeri(r.top + Math.min(r.height, 60) / 2); }
  function lenjir(da){
    if(da && !lenjirEl){
      lenjirEl = document.createElement('div'); lenjirEl.className = 'lenjir'; lenjirEl.setAttribute('aria-hidden', 'true');
      document.body.appendChild(lenjirEl); pomeri(window.innerHeight / 3);
      document.addEventListener('pointermove', naPokret, { passive: true });
      document.addEventListener('pointerdown', naPokret, { passive: true });
      document.addEventListener('focusin', naFokus);
    } else if(!da && lenjirEl){
      lenjirEl.remove(); lenjirEl = null;
      document.removeEventListener('pointermove', naPokret); document.removeEventListener('pointerdown', naPokret); document.removeEventListener('focusin', naFokus);
    }
  }
  function profilUkljucen(ime){
    var p = PROFILI[ime];
    if(p.velicina && trenutnaVelicina() !== p.velicina) return false;
    if(p.vid && !html.classList.contains('vid-' + p.vid)) return false;
    return p.opcije.every(function(o){ return html.classList.contains(OPCIJE[o][0]); });
  }
  function osveziProfile(){
    if(prozor) prozor.querySelectorAll('[data-profil]').forEach(function(b){ b.setAttribute('aria-pressed', profilUkljucen(b.getAttribute('data-profil')) ? 'true' : 'false'); });
  }
  function postaviProfil(ime, da){
    var p = PROFILI[ime];
    p.opcije.forEach(function(o){ postaviOpciju(o, da, true); });
    if(p.velicina) postaviVelicinu(da ? p.velicina : 0, true);
    if(p.vid) postaviVid(da ? p.vid : '', true);
  }

  /* Читање наглас ради само где прегледач има speechSynthesis; иначе се прекидач не приказује */
  if(prozor && !('speechSynthesis' in window)){ var nb = prozor.querySelector('[data-opcija="naglas"]'); if(nb) nb.hidden = true; }
  /* Почетно стање (класе је већ поставила скрипта у <head>; овде се усклађују дугмад и лењир) */
  Object.keys(OPCIJE).forEach(function(ime){ postaviOpciju(ime, html.classList.contains(OPCIJE[ime][0]), false); });
  postaviVid(procitaj('ri-vid') || '', false);
  postaviVelicinu(trenutnaVelicina(), false);
  postaviTemu(tamna(), false);
  if(mqTema && mqTema.addEventListener) mqTema.addEventListener('change', function(){ postaviTemu(tamna(), false); });
  /* системско „смањи покрете” важи док посетилац сам не изабере */
  if(mqPokret && mqPokret.addEventListener) mqPokret.addEventListener('change', function(e){ if(procitaj('ri-mirno') === null){ postaviOpciju('mirno', e.matches, false); osveziProfile(); } });
  osveziProfile();

  /* Пријава проблема: имејл са адресом странице (без образаца и спољних сервиса) */
  document.querySelectorAll('[data-prijava-problem]').forEach(function(a){
    var en = !!a.closest('[lang="en"]'), lat = html.lang === 'sr-Latn';
    var adresa = a.getAttribute('href').replace(/^mailto:/, '').split('?')[0];
    var tema = en ? 'Accessibility problem on the Institute website' : lat ? 'Problem sa pristupačnošću sajta' : 'Проблем са приступачношћу сајта';
    var telo = (en ? 'Page: ' : lat ? 'Stranica: ' : 'Страница: ') + location.href + '\n\n' +
               (en ? 'What I cannot read or use:' : lat ? 'Šta ne mogu da pročitam ili koristim:' : 'Шта не могу да прочитам или користим:') + '\n';
    a.href = 'mailto:' + adresa + '?subject=' + encodeURIComponent(tema) + '&body=' + encodeURIComponent(telo);
  });

  /* Излаз из режима читања (дугме у горњој траци) */
  document.querySelectorAll('[data-citanje-izlaz]').forEach(function(b){
    b.addEventListener('click', function(){
      postaviOpciju('citanje', false, true); osveziProfile();
      var g = document.getElementById('sadrzaj'); if(g) g.focus();
    });
  });

  /* Прозор: <dialog> са showModal() држи фокус унутра, Esc затвара, фокус се враћа на дугме које га је отворило */
  if(!prozor || !prozor.showModal){ dugmad.forEach(function(d){ d.hidden = true; }); return; }
  var otvorio = dugmad[0], status = prozor.querySelector('.pr-status'), poruka = prozor.querySelector('.pr-poruka');
  function javi(t){ if(!status || !t) return; status.textContent = ''; setTimeout(function(){ status.textContent = t; }, 50); }
  dugmad.forEach(function(d){
    d.addEventListener('click', function(){
      otvorio = d; prozor.showModal(); d.setAttribute('aria-expanded', 'true');
      var prvi = prozor.querySelector('.pr-segment [aria-pressed="true"]'); if(prvi) prvi.focus();
    });
  });
  prozor.addEventListener('close', function(){
    prozor.classList.remove('is-closing'); otvorio.setAttribute('aria-expanded', 'false'); if(status) status.textContent = '';
    if(otvorio.offsetParent !== null) otvorio.focus();
  });
  function zatvori(){
    if(!prozor.open || prozor.classList.contains('is-closing')) return;
    if(html.classList.contains('mirno')){ prozor.close(); return; }
    prozor.classList.add('is-closing');
    var gotovo = false, kraj = function(){ if(gotovo) return; gotovo = true; prozor.removeEventListener('animationend', naKraj); prozor.close(); };
    var naKraj = function(e){ if(e.target === prozor) kraj(); };
    prozor.addEventListener('animationend', naKraj);
    setTimeout(kraj, 400);
  }
  prozor.addEventListener('cancel', function(e){ if(!html.classList.contains('mirno')){ e.preventDefault(); zatvori(); } });
  prozor.addEventListener('click', function(e){
    if(e.target === prozor){ zatvori(); return; }
    var b = e.target.closest('button'); if(!b) return;
    if(b.hasAttribute('data-profil')){
      var da = b.getAttribute('aria-pressed') !== 'true'; postaviProfil(b.getAttribute('data-profil'), da);
      var pp = prozor.querySelector('.pr-poruka-profil');
      javi(da ? b.getAttribute('data-poruka') : (pp ? pp.textContent : ''));
    }
    else if(b.hasAttribute('data-zatvori')) zatvori();
    else if(b.hasAttribute('data-velicina')) postaviVelicinu(+b.getAttribute('data-velicina'), true);
    else if(b.hasAttribute('data-vid')) postaviVid(b.getAttribute('data-vid'), true);
    else if(b.getAttribute('data-opcija') === 'tema') postaviTemu(!tamna(), true);
    else if(b.hasAttribute('data-opcija')){ var ime = b.getAttribute('data-opcija'); postaviOpciju(ime, b.getAttribute('aria-pressed') !== 'true', true); }
    else if(b.classList.contains('pr-vrati')){
      Object.keys(OPCIJE).forEach(function(ime){ obrisi(OPCIJE[ime][1]); postaviOpciju(ime, ime === 'mirno' && !!(mqPokret && mqPokret.matches), false); });
      html.classList.remove('pokreti');
      obrisi('ri-velicina'); obrisi('ri-tema'); html.removeAttribute('data-theme');
      postaviVelicinu(0, false); postaviTemu(tamna(), false); postaviVid('', true);
      if(poruka) javi(poruka.textContent);
    }
    osveziProfile();
  });
})();

/* --- Читање наглас (панел Приказ, опција „Читање наглас”).
   Користи само гласове инсталиране на уређају (speechSynthesis, voice.localService): текст се не шаље ни једном сервису.
   Редослед гласова: српски, па хрватски или босански (ћирилица се тада пресловљава у латиницу); на en.html енглески.
   Чита главни садржај блок по блок (наслови, пасуси, ставке) и истиче блок који се чита; ако је текст означен, чита само њега. --- */
(function(){
  var traka = document.getElementById('citac');
  var ss = window.speechSynthesis;
  if(!traka || !ss || !window.SpeechSynthesisUtterance) return;
  var html = document.documentElement;
  function procitaj(k){ try { return localStorage.getItem(k); } catch(e){ return null; } }
  function sacuvaj(k, v){ try { localStorage.setItem(k, v); } catch(e){} }
  function T(k){ return traka.getAttribute('data-t-' + k) || ''; }
  var pusti = traka.querySelector('[data-citac="pusti"]'), stani = traka.querySelector('[data-citac="stani"]');
  var brzinaB = traka.querySelector('[data-citac="brzina"]'), status = traka.querySelector('.citac-status');
  var BRZINE = [0.8, 1, 1.25], imena = T('brzine').split('|');
  var bi = parseInt(procitaj('ri-brzina'), 10); if(!(bi >= 0 && bi < 3)) bi = 1;
  var en = traka.getAttribute('lang') === 'en', lat = html.lang === 'sr-Latn';
  var glas = null, hrvatski = false, gotovoGlasovi = false;
  var red = [], ri = 0, stanje = 'mir', tekuci = null, oznacen = null, izbor = '';

  function izaberiGlas(){
    var svi = ss.getVoices().filter(function(v){ return v.localService; });
    function nadji(prefiksi){
      for(var i = 0; i < prefiksi.length; i++){
        var p = prefiksi[i], g = svi.filter(function(v){ return (v.lang || '').toLowerCase().replace('_', '-').indexOf(p) === 0; });
        if(g.length) return g.filter(function(v){ return v.default; })[0] || g[0];
      }
      return null;
    }
    hrvatski = false;
    if(en) glas = nadji(['en']);
    else { glas = nadji(['sr']); if(!glas){ glas = nadji(['hr', 'bs', 'sh']); hrvatski = !!glas; } }
    if(svi.length) gotovoGlasovi = true;
    osveziStatus();
  }
  function osveziStatus(){
    if(stanje !== 'mir') return;
    pusti.disabled = !glas && gotovoGlasovi; traka.classList.toggle('bez-glasa', pusti.disabled);   /* без гласа остаје само порука */
    status.textContent = glas ? (hrvatski ? T('glas_hr') : T('glas')).replace('{ime}', glas.name) + ' ' + T('spremno')
                       : gotovoGlasovi ? T('nema') : T('spremno');
  }
  /* ћирилица у латиницу, за хрватски или босански глас */
  var C = 'абвгдђежзијклљмнњопрстћуфхцчџш', L = ['a','b','v','g','d','đ','e','ž','z','i','j','k','l','lj','m','n','nj','o','p','r','s','t','ć','u','f','h','c','č','dž','š'];
  function uLat(t){
    return t.replace(/[а-шђјљњћџА-ШЂЈЉЊЋЏ]/g, function(c){
      var m = c.toLowerCase(), i = C.indexOf(m); if(i < 0) return c;
      var l = L[i]; return c === m ? l : l.charAt(0).toUpperCase() + l.slice(1);
    });
  }
  var SEL = 'h1,h2,h3,h4,h5,h6,p,li,dt,dd,th,td,figcaption,blockquote,summary';
  function blokovi(){
    var main = document.getElementById('sadrzaj'); if(!main) return [];
    return Array.prototype.filter.call(main.querySelectorAll(SEL), function(el){
      if(el.closest('nav,[aria-hidden="true"],[hidden],.toc-mobilni,.sr-only,template,.citac')) return false;
      var gore = el.parentElement && el.parentElement.closest(SEL);
      if(gore && main.contains(gore)) return false;      /* пасус у ставци листе чита се уз ставку */
      return el.getClientRects().length > 0;
    });
  }
  function delovi(t){
    t = t.replace(/\s+/g, ' ').replace(/\s+([.,;:!?)»”])/g, '$1').replace(/([(«„])\s+/g, '$1').trim(); if(!t) return [];
    if(t.length < 220) return [t];
    var r = [], d = t.match(/[^.!?;:]+[.!?;:]*\s*/g) || [t], cur = '';
    d.forEach(function(x){ if((cur + x).length > 220 && cur){ r.push(cur.trim()); cur = ''; } cur += x; });
    if(cur.trim()) r.push(cur.trim());
    return r;
  }
  /* текст без скривених делова; не innerText, јер он враћа и ВЕЛИКА СЛОВА из CSS-а, која глас чита као скраћенице */
  function tekstBloka(el){
    var k = el.cloneNode(true);
    Array.prototype.forEach.call(k.querySelectorAll('[hidden],[aria-hidden="true"],template,svg,style,script'), function(x){ x.remove(); });
    Array.prototype.forEach.call(k.querySelectorAll('*'), function(x){ x.appendChild(document.createTextNode(' ')); });
    return k.textContent;
  }
  function napraviRed(){
    var r = [];
    if(izbor) delovi(izbor).forEach(function(t){ r.push({ el: null, t: t }); });
    else blokovi().forEach(function(el){ delovi(tekstBloka(el)).forEach(function(t){ r.push({ el: el, t: t }); }); });
    return r;
  }
  function istakni(el){
    if(oznacen === el) return;
    if(oznacen) oznacen.classList.remove('cita-se');
    oznacen = el;
    if(!el) return;
    el.classList.add('cita-se');
    var r = el.getBoundingClientRect();
    if(r.top < 80 || r.bottom > window.innerHeight - traka.offsetHeight - 24)
      el.scrollIntoView({ block: 'center', behavior: html.classList.contains('mirno') ? 'auto' : 'smooth' });
  }
  function dugmad(){
    traka.classList.toggle('cita', stanje === 'cita');
    pusti.querySelector('span').textContent = stanje === 'cita' ? T('pauza') : stanje === 'pauza' ? T('nastavi') : T('slusaj');
    stani.disabled = stanje === 'mir';
  }
  function govori(){
    if(ri >= red.length){ zaustavi(); status.textContent = T('kraj'); return; }
    var s = red[ri]; istakni(s.el);
    var u = new SpeechSynthesisUtterance(hrvatski && !lat ? uLat(s.t) : s.t);
    u.voice = glas; u.lang = glas.lang; u.rate = BRZINE[bi];
    u.onend = function(){ if(u !== tekuci || stanje !== 'cita') return; ri++; govori(); };
    u.onerror = function(e){ if(u !== tekuci || e.error === 'interrupted' || e.error === 'canceled') return; zaustavi(); };
    tekuci = u; ss.speak(u);
  }
  function zaustavi(){
    stanje = 'mir'; tekuci = null; ss.cancel(); istakni(null); ri = 0; red = []; dugmad(); osveziStatus();
  }
  /* означени текст се памти пре клика, јер га додир на телефону понекад поништи */
  function zapamtiIzbor(){
    var s = window.getSelection && window.getSelection(), t = s ? String(s).trim() : '';
    izbor = t.length > 1 && !(s.anchorNode && traka.contains(s.anchorNode)) ? t : '';
  }
  pusti.addEventListener('pointerdown', zapamtiIzbor);
  pusti.addEventListener('keydown', function(e){ if(e.key === 'Enter' || e.key === ' ') zapamtiIzbor(); });
  pusti.addEventListener('click', function(){
    if(!glas) return;
    if(stanje === 'cita'){ stanje = 'pauza'; tekuci = null; ss.cancel(); dugmad(); return; }   /* пауза: настави од почетка истог блока */
    if(stanje === 'mir'){ ss.cancel(); red = napraviRed(); ri = 0; izbor = ''; if(!red.length) return; }
    stanje = 'cita'; dugmad(); status.textContent = ''; govori();
  });
  stani.addEventListener('click', function(){ zaustavi(); pusti.focus(); });
  function prikaziBrzinu(){ brzinaB.querySelector('span').textContent = imena[bi] || ''; }
  brzinaB.addEventListener('click', function(){
    bi = (bi + 1) % 3; sacuvaj('ri-brzina', String(bi)); prikaziBrzinu();
    if(stanje === 'cita'){ tekuci = null; ss.cancel(); govori(); }
  });
  traka.querySelector('[data-citac="zatvori"]').addEventListener('click', function(){
    var p = document.querySelector('#prikaz-prozor [data-opcija="naglas"]'); if(p) p.click();
    var g = document.getElementById('sadrzaj'); if(g) g.focus();
  });
  function prikazi(){
    var da = html.classList.contains('naglas');
    if(!da && stanje !== 'mir') zaustavi();
    traka.hidden = !da;
    if(da) izaberiGlas();
  }
  prikaziBrzinu(); izaberiGlas();
  if(ss.addEventListener) ss.addEventListener('voiceschanged', izaberiGlas); else ss.onvoiceschanged = izaberiGlas;
  setTimeout(function(){ gotovoGlasovi = true; osveziStatus(); }, 1500);   /* неки прегледачи не јаве voiceschanged кад гласова нема */
  prikazi(); document.addEventListener('ri-naglas', prikazi);
  window.addEventListener('pagehide', function(){ ss.cancel(); });
  document.addEventListener('keydown', function(e){ if(e.key === 'Escape' && stanje === 'cita' && !document.querySelector('dialog[open]')) pusti.click(); });
})();

/* --- Речник појмова (recnik.py): линк на појам отвара објашњење одмах испод речи (без JavaScript-а води на речник).
   Опција „Објашњења појмова” у панелу Приказ држи сва објашњења отворена. --- */
(function(){
  var linkovi = document.querySelectorAll('a.pojam[data-pojam]');
  if(!linkovi.length) return;
  var html = document.documentElement, parovi = [];
  function postavi(b, o, da){ b.setAttribute('aria-expanded', da ? 'true' : 'false'); o.hidden = !da; }
  /* линк остаје линк у реду текста (WCAG 2.5.8 изузетак за мете у реченици), уз role="button" и aria-expanded */
  Array.prototype.forEach.call(linkovi, function(a){
    var id = a.getAttribute('data-pojam'), t = document.getElementById('pojam-' + id);
    if(!t || !t.content) return;
    var o = document.createElement('div');
    o.className = 'pojam-objasnjenje'; o.id = 'po-' + id; o.appendChild(t.content.cloneNode(true));
    a.setAttribute('role', 'button'); a.setAttribute('aria-controls', o.id);
    /* објашњење иде после целог пасуса (или на крај ставке листе, ћелије), да не прекида реченицу */
    var blok = a.closest('p,li,dd,td,th,blockquote,figcaption') || a.parentNode, posle = blok.tagName === 'P';
    var sused = blok;
    while(posle && sused.nextSibling && sused.nextSibling.classList && sused.nextSibling.classList.contains('pojam-objasnjenje')) sused = sused.nextSibling;
    if(posle) blok.parentNode.insertBefore(o, sused.nextSibling); else blok.appendChild(o);
    postavi(a, o, false);
    a.addEventListener('click', function(e){ e.preventDefault(); postavi(a, o, a.getAttribute('aria-expanded') !== 'true'); });
    a.addEventListener('keydown', function(e){ if(e.key === ' '){ e.preventDefault(); a.click(); } });
    parovi.push([a, o]);
  });
  function svi(){ var da = html.classList.contains('pojmovi-otvoreni'); parovi.forEach(function(p){ postavi(p[0], p[1], da); }); }
  svi(); document.addEventListener('ri-pojmovi', svi);
  document.addEventListener('keydown', function(e){
    if(e.key !== 'Escape' || document.querySelector('dialog[open]')) return;
    var f = document.activeElement, p = parovi.filter(function(x){ return x[0] === f || x[1].contains(f); })[0];
    if(p && p[0].getAttribute('aria-expanded') === 'true'){ postavi(p[0], p[1], false); p[0].focus(); }
  });
})();

// Мени: дугме за мобилни приказ и падајући подменији (тастатура, Escape, клик ван менија).
(function(){
  var toggle = document.querySelector('.nav-toggle');
  var nav = document.getElementById('glavna-navigacija');
  var mq = window.matchMedia('(max-width: 960px)');
  /* Уз већи текст, шири фонт или већа дугмад из панела Приказ мени прелази у дугме „Мени” раније (960 px × размера текста), да заглавље не излази из екрана */
  var html = document.documentElement;
  function uzak(){ var r = (parseFloat(getComputedStyle(html).fontSize) / 16 || 1) * (html.classList.contains('disleksija') ? 1.35 : html.classList.contains('citljiv-font') ? 1.15 : 1) * (html.classList.contains('velike-mete') ? 1.12 : 1); return mq.matches || window.innerWidth / r <= 960; }
  /* за сваки случај мери и стварну ширину: ако заглавље и даље излази из екрана (нпр. већи текст + истакнути линкови), мени прелази у дугме */
  var zaglavlje = document.querySelector('.site-header');
  function prelazi(){ if(!zaglavlje) return false; var w = document.documentElement.clientWidth;
    return [].some.call(zaglavlje.querySelectorAll('.nav a, .nav button, .nav-cta'), function(e){ var r = e.getBoundingClientRect(); return r.width && r.right > w + 1; }); }
  function sync(){
    var u = uzak();
    if(!u && !mq.matches && html.classList.contains('uski-meni')){ html.classList.remove('uski-meni'); nav.hidden = false; }
    if(!u && !mq.matches) u = prelazi();
    html.classList.toggle('uski-meni', u && !mq.matches); nav.hidden = u && toggle.getAttribute('aria-expanded') !== 'true';
  }
  sync(); mq.addEventListener ? mq.addEventListener('change', sync) : mq.addListener(sync);
  window.addEventListener('resize', sync); document.addEventListener('ri-velicina', sync);
  toggle.addEventListener('click', function(){
    var open = toggle.getAttribute('aria-expanded') === 'true';
    toggle.setAttribute('aria-expanded', String(!open));
    toggle.querySelector('span').textContent = open ? 'Мени' : 'Затвори';
    toggle.querySelector('use').setAttribute('href', open ? '#i-menu' : '#i-close');
    sync();
  });
  var buttons = Array.prototype.slice.call(document.querySelectorAll('.nav-link[aria-controls]'));
  // Без JavaScript-а подменији су стално отворени; овде се затварају док их корисник не отвори.
  buttons.forEach(function(b){ document.getElementById(b.getAttribute('aria-controls')).hidden = true; });
  function closeAll(except){ buttons.forEach(function(b){ if(b!==except){ b.setAttribute('aria-expanded','false'); document.getElementById(b.getAttribute('aria-controls')).hidden = true; } }); }
  buttons.forEach(function(b){
    b.addEventListener('click', function(){
      var open = b.getAttribute('aria-expanded') === 'true';
      closeAll(b);
      b.setAttribute('aria-expanded', String(!open));
      document.getElementById(b.getAttribute('aria-controls')).hidden = open;
    });
  });
  document.addEventListener('click', function(e){ if(!uzak() && !e.target.closest('.nav-item')) closeAll(); });
  document.addEventListener('keydown', function(e){
    if(e.key !== 'Escape') return;
    var openBtn = buttons.find(function(b){ return b.getAttribute('aria-expanded') === 'true'; });
    if(openBtn){ closeAll(); openBtn.focus(); }
    else if(toggle.getAttribute('aria-expanded') === 'true'){ toggle.click(); toggle.focus(); }
  });
})();

/* Наши лекари: филтер по имену и одељењу (без JavaScript-а приказује се цео списак) */
(function(){
  var forma = document.querySelector('.lekari-filter');
  if(!forma) return;
  var ime = document.getElementById('lekar-ime');
  var odeljenje = document.getElementById('lekar-odeljenje');
  var broj = forma.querySelector('.lekari-broj');
  var grupe = Array.prototype.slice.call(document.querySelectorAll('.lekari-grupa'));
  var C = 'абвгдђежзијклљмнњопрстћуфхцчџш', L = ['a','b','v','g','d','dj','e','z','z','i','j','k','l','lj','m','n','nj','o','p','r','s','t','c','u','f','h','c','c','dz','s'];
  function normal(t){ t = t.toLowerCase().replace(/[а-шђјљњћџ]/g, function(c){ var i = C.indexOf(c); return i < 0 ? c : L[i]; });
    return t.replace(/đ/g, 'dj').normalize('NFD').replace(/[\u0300-\u036f]/g, ''); }
  function primeni(){
    var q = normal(ime.value.trim()), o = odeljenje.value, ukupno = 0;
    grupe.forEach(function(g){
      var vidljivih = 0;
      g.querySelectorAll('li').forEach(function(li){
        var ok = (!o || g.dataset.odeljenje === o) && (!q || normal(li.dataset.ime).indexOf(q) !== -1);
        li.hidden = !ok; if(ok) vidljivih++;
      });
      g.hidden = vidljivih === 0; ukupno += vidljivih;
    });
    var lat = document.documentElement.lang === 'sr-Latn';
    broj.textContent = ukupno === 0 ? (lat ? 'Nema lekara za ovu pretragu.' : 'Нема лекара за ову претрагу.')
                                    : (lat ? 'Prikazano lekara: ' : 'Приказано лекара: ') + ukupno;
  }
  ime.addEventListener('input', primeni);
  odeljenje.addEventListener('change', primeni);
  /* ?ime=…&odeljenje=… у адреси (линк или AI агент) */
  var par = new URLSearchParams(location.search);
  if(par.get('ime')) ime.value = par.get('ime');
  if(par.get('odeljenje')) odeljenje.value = par.get('odeljenje');
  forma.addEventListener('submit', function(e){
    e.preventDefault();
    primeni();
    /* WebMCP: агент добија списак лекара који одговарају филтеру */
    if(e.agentInvoked && e.respondWith) e.respondWith(Promise.resolve(grupe.filter(function(g){ return !g.hidden; }).map(function(g){
      return {odeljenje: g.querySelector('h2').textContent.trim(), adresa: g.querySelector('h2 a').href,
              lekari: Array.prototype.slice.call(g.querySelectorAll('li:not([hidden]) .lekar-tekst')).map(function(t){
                var f = t.querySelector('.lekar-funkcija'); return t.querySelector('.lekar-ime').textContent.trim() + (f ? ', ' + f.textContent.trim() : ''); })};
    })));
  });
  primeni();
})();

/* Претрага: индекс pretraga.json, упит ћирилицом или латиницом, са или без квачица */
(function(){
  var forma = document.querySelector('.pretraga-forma');
  if(!forma) return;
  var lat = document.documentElement.lang === 'sr-Latn';
  var C = 'абвгдђежзијклљмнњопрстћуфхцчџш', L = ['a','b','v','g','d','dj','e','z','z','i','j','k','l','lj','m','n','nj','o','p','r','s','t','c','u','f','h','c','c','dz','s'];
  var LP = ['a','b','v','g','d','đ','e','ž','z','i','j','k','l','lj','m','n','nj','o','p','r','s','t','ć','u','f','h','c','č','dž','š'];
  function uLat(t){ return t.replace(/[а-шђјљњћџА-ШЂЈЉЊЋЏ]/g, function(c){ var l = c.toLowerCase(), i = C.indexOf(l); if(i < 0) return c; var r = LP[i]; return c === l ? r : r.charAt(0).toUpperCase() + r.slice(1); }); }
  function norm(t){ t = t.toLowerCase().replace(/[а-шђјљњћџ]/g, function(c){ var i = C.indexOf(c); return i < 0 ? c : L[i]; });
    return t.replace(/đ/g,'dj').normalize('NFD').replace(/[\u0300-\u036f]/g, ''); }
  var polje = document.getElementById('pretraga-upit'), status = document.querySelector('.pretraga-status'), lista = document.querySelector('.pretraga-rezultati');
  var indeks = null, put = lat ? '../pretraga.json' : 'pretraga.json';
  function prikazi(t){ return lat ? uLat(t) : t; }
  function isecak(x, reci){
    var n = norm(x), poz = -1;
    reci.forEach(function(r){ var p = n.indexOf(r); if(p >= 0 && (poz < 0 || p < poz)) poz = p; });
    if(poz < 0) return '';
    var od = Math.max(0, poz - 80);
    return (od > 0 ? '… ' : '') + x.slice(od, od + 220) + ' …';
  }
  function trazi(){
    var q = polje.value.trim();
    lista.innerHTML = '';
    if(!q){ status.textContent = ''; return; }
    var reci = norm(q).split(/\s+/).filter(function(r){ return r.length > 1; });
    if(!reci.length){ status.textContent = 'Упишите бар два слова.'; return; }
    var rez = [];
    indeks.forEach(function(s){
      var t = norm(s.t), o = norm(s.o), x = norm(s.x), poeni = 0, sve = true;
      reci.forEach(function(r){
        var u = 0; if(t.indexOf(r) >= 0) u += 10; if(o.indexOf(r) >= 0) u += 4; if(x.indexOf(r) >= 0) u += 1;
        if(!u) sve = false; poeni += u;
      });
      if(sve) rez.push({s: s, p: poeni});
    });
    rez.sort(function(a, b){ return b.p - a.p; });
    poslednji = rez.slice(0, 10).map(function(r){ return {naslov: r.s.t, adresa: new URL(r.s.u, location.href).href, opis: r.s.o}; });
    status.textContent = prikazi(rez.length ? 'Пронађено страница: ' + rez.length : 'Нема резултата за „' + q + '”. Покушајте другом речју.');
    rez.slice(0, 30).forEach(function(r){
      var li = document.createElement('li'), a = document.createElement('a'), p = document.createElement('p');
      a.href = r.s.u; a.textContent = prikazi(r.s.t);
      p.textContent = prikazi(isecak(r.s.x, reci) || r.s.o);
      li.appendChild(a); li.appendChild(p); lista.appendChild(li);
    });
  }
  var poslednji = [];
  var q0 = new URLSearchParams(location.search).get('q');
  if(q0) polje.value = q0;
  fetch(put).then(function(r){ return r.json(); }).then(function(j){ indeks = j; trazi(); })
    .catch(function(){ status.textContent = prikazi('Претрага тренутно не ради. Покушајте касније.'); });
  forma.addEventListener('submit', function(e){
    e.preventDefault();
    if(!indeks) return;
    history.replaceState(null, '', '?q=' + encodeURIComponent(polje.value.trim()));
    trazi();
    /* WebMCP: кад формулар попуни AI агент (toolname у HTML-у), агент добија резултате као податке */
    if(e.agentInvoked && e.respondWith) e.respondWith(Promise.resolve({upit: polje.value.trim(), rezultati: poslednji}));
  });
})();

/* Подножје: на телефону су групе линкова затворене (отварају се додиром), на већем екрану увек отворене */
(function(){
  var grupe = Array.prototype.slice.call(document.querySelectorAll('.f-grupa'));
  if(!grupe.length) return;
  var mq = window.matchMedia('(max-width: 720px)');
  function sync(){ grupe.forEach(function(g){ g.open = !mq.matches; }); }
  sync(); mq.addEventListener ? mq.addEventListener('change', sync) : mq.addListener(sync);
  grupe.forEach(function(g){
    g.querySelector('summary').addEventListener('click', function(e){ if(!mq.matches) e.preventDefault(); });
  });
})();

/* --- Скрол као на новом ОРС сајту (stefanbaleksic/ors-website, static/js/site.js), исти параметри. --- */

/* Улазак садржаја при скролу (style.css, .scroll-reveal): пасуси, картице, ставке листе.
   Обележавају се САМО елементи који су при учитавању испод видљивог дела екрана (оно што је одмах видљиво,
   укључујући LCP, никад се не сакрива). Кад уђу у екран, израњају један за другим (60 ms, највише 6), једном.
   Елемент унутар картице која већ улази не анимира се посебно. Уз „Смањи покрете” не ради ништа. */
(function(){
  var html = document.documentElement, glavni = document.getElementById('sadrzaj');
  var mqMirno = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  /* „Смањи покрете”: системско подешавање или избор у панелу Приказ (класа mirno на <html>) */
  function mirno(){ return !mqMirno || html.classList.contains('mirno'); }
  if(!glavni || mirno() || !window.IntersectionObserver) return;
  var SEL = '.task, .vest, .case, .contact-card, .event, .sluzba, .step, .side-card, .udr-kartica, .lekari-grupa, .date-tile, ' +
            '.brojke > *, .koraci > li, details.pitanje, blockquote, figure, p, li, h2, h3';
  var BEZ = 'nav, dialog, form, table, details:not([open]), .page-head, .hero, .hero-strana, .crumbs, .toc, .toc-mobilni, ' +
            '.doc-side, .alerts, .sr-only, .skip, [data-bez-ulaza]';
  var MAX = 800, POMAK = 60, NAJVISE = 6;
  var vis = window.innerHeight, izabrani = [], skup = new Set();
  var kandidati = glavni.querySelectorAll(SEL);
  for(var i = 0; i < kandidati.length && izabrani.length < MAX; i++){
    var el = kandidati[i];
    if(el.matches('.sr-only, [data-bez-ulaza]') || (el.parentElement && el.parentElement.closest(BEZ))) continue;
    var pretek = false;
    for(var p = el.parentElement; p && p !== glavni; p = p.parentElement){ if(skup.has(p)){ pretek = true; break; } }
    if(pretek) continue;
    skup.add(el);   /* и елемент у екрану улази у скуп, да се његова деца не би анимирала посебно */
    var r = el.getBoundingClientRect();
    if(!r.height || r.top < vis) continue;
    izabrani.push(el);
  }
  if(!izabrani.length) return;
  izabrani.forEach(function(el){ el.classList.add('scroll-reveal'); });
  function ocisti(el){ el.classList.remove('scroll-reveal', 'is-revealed'); el.style.removeProperty('--scroll-reveal-delay'); }
  var io = new IntersectionObserver(function(stavke){
    var n = 0;
    stavke.forEach(function(s){
      if(!s.isIntersecting) return;
      var el = s.target; io.unobserve(el);
      if(mirno()){ ocisti(el); return; }
      var kasni = Math.min(n++, NAJVISE) * POMAK;
      el.style.setProperty('--scroll-reveal-delay', kasni + 'ms');
      el.classList.add('is-revealed');
      setTimeout(function(){ ocisti(el); }, kasni + 700);
    });
  }, { rootMargin: '0px 0px -8% 0px' });
  izabrani.forEach(function(el){ io.observe(el); });
  /* „Смањи покрете” укључен усред читања: све одмах видљиво */
  function promena(){ if(mirno()) izabrani.forEach(function(el){ io.unobserve(el); ocisti(el); }); }
  document.addEventListener('ri-pokreti', promena);
})();

/* Глатки скрол (Lenis, self-hostован у static/js/vendor/; CSP дозвољава само 'self').
   Укључује се само на уређају са мишем или тачпедом (hover + fine pointer) и без „Смањи покрете”.
   На телефону/таблету нативни скрол. Lenis глатко води само точкић миша; тастатура, фокус (Tab), skip link,
   sticky заглавље и IntersectionObserver раде на правом скролу документа. Панели који се сами скролују скролују се нативно. */
(function(){
  var html = document.documentElement;
  var mq = window.matchMedia ? window.matchMedia('(hover: hover) and (pointer: fine)') : null;
  var mqMirno = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  var skripta = document.querySelector('script[src*="js/site.js"]');
  if(!mq || !skripta || !window.requestAnimationFrame || !('IntersectionObserver' in window)) return;
  var putanja = skripta.src.replace(/site\.js.*$/, 'vendor/lenis-1.3.30.min.js');
  var lenis = null, ucitava = false;
  /* Овде Lenis не преузима точкић: дијалози, листе и све са data-lenis-prevent */
  var NATIVNO = 'dialog, [data-lenis-prevent], [role="dialog"], [role="listbox"]';
  function treba(){ return mq.matches && !html.classList.contains('mirno'); }
  function zakljucan(){ return !!document.querySelector('dialog[open]:modal'); }
  function ukljuci(){
    if(lenis || !treba()) return;
    if(!window.Lenis){
      if(ucitava) return; ucitava = true;
      var s = document.createElement('script'); s.src = putanja; s.async = true;
      s.onload = function(){ ucitava = false; ukljuci(); };
      s.onerror = function(){ ucitava = false; };
      document.head.appendChild(s); return;
    }
    lenis = new window.Lenis({
      autoRaf: false, /* петљу води vozac() испод, са уједначеним кораком времена */
      lerp: 0.12, wheelMultiplier: 1,
      respectReducedMotion: false, /* одлуку доноси treba() */
      allowNestedScroll: true, stopInertiaOnNavigate: true,
      prevent: function(el){ return el.matches && el.matches(NATIVNO); },
      /* Бочни скрол (широке табеле, Shift + точкић) остаје прегледачу */
      virtualScroll: function(d){ var e = d.event; return !(e && (e.shiftKey || (e.type === 'wheel' && Math.abs(e.deltaX) > Math.abs(e.deltaY)))); }
    });
    vozac(lenis);
    if(zakljucan()) lenis.stop();
  }
  /* Петља анимације: корак времена се заокружује на цео број фрејмова (медијана последњих 40 размака),
     па је померај равномеран и на 120 Hz екранима; испод пола пиксела до циља анимација се одмах завршава. */
  function vozac(l){
    var period = 1000 / 60, poslednje = null, vreme = 0, id = null, mirnih = 0, uzorci = [];
    function frejm(t){
      if(l !== lenis){ id = null; return; }
      if(poslednje === null){ poslednje = t; vreme = t; l.time = vreme - period; }
      var razmak = t - poslednje; poslednje = t;
      if(razmak > 0 && razmak < 50){
        uzorci.push(razmak); if(uzorci.length > 40) uzorci.shift();
        var s = uzorci.slice().sort(function(a, b){ return a - b; }); period = s[s.length >> 1];
      }
      vreme += Math.max(1, Math.round(razmak / period)) * period;
      l.raf(vreme);
      if(l.animate.isRunning && Math.abs(l.animate.to - l.animate.value) < 0.5){ vreme += 1000; l.raf(vreme); }
      mirnih = l.isScrolling === 'smooth' ? 0 : mirnih + 1;
      if(mirnih < 10) id = requestAnimationFrame(frejm); else { id = null; poslednje = null; }
    }
    function kreni(){ if(id === null) id = requestAnimationFrame(frejm); }
    l.on('virtual-scroll', kreni);
    var scrollTo = l.scrollTo.bind(l);
    l.scrollTo = function(cilj, opcije){ scrollTo(cilj, opcije); kreni(); };
  }
  function iskljuci(){ if(lenis){ lenis.destroy(); lenis = null; } }
  function osvezi(){
    if(!treba()){ iskljuci(); return; }
    ukljuci();
    if(lenis){ if(zakljucan()) lenis.stop(); else lenis.start(); }
  }
  [mq, mqMirno].forEach(function(m){ if(m) m.addEventListener ? m.addEventListener('change', osvezi) : m.addListener(osvezi); });
  document.addEventListener('ri-pokreti', osvezi);
  /* Модални <dialog>: страница иза не сме да клизи */
  new MutationObserver(function(m){
    for(var i = 0; i < m.length; i++) if(m[i].target.tagName === 'DIALOG'){ osvezi(); return; }
  }).observe(document.body, { attributes: true, attributeFilter: ['open'], subtree: true });

  /* Сидра (#) на истој страници: глатко до циља, па прави hash да би :target и фокус радили као без Lenis-а.
     Skip link и циљеви у затвореним хармоникама иду нативно (одмах). */
  document.addEventListener('click', function(e){
    if(!lenis || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var a = e.target.closest && e.target.closest('a[href*="#"]');
    if(!a || a.classList.contains('skip') || a.target || a.hasAttribute('download')) return;
    if(a.origin !== location.origin || a.pathname !== location.pathname || a.search !== location.search) return;
    var id = decodeURIComponent(a.hash.slice(1)); if(!id) return;
    var cilj = document.getElementById(id);
    if(!cilj || cilj.closest('details:not([open])') || !cilj.getClientRects().length) return;
    e.preventDefault();
    lenis.scrollTo(cilj, { onComplete: function(){
      if(location.hash === a.hash) history.replaceState(history.state, '', location.pathname + location.search);
      location.hash = a.hash;
      if(cilj.matches('a[href], button, input, select, textarea, summary, [tabindex]')) cilj.focus({ preventScroll: true });
    } });
  });

  ukljuci();
})();

/* --- Вести: филтер по врсти (Све / Обавештења / Вести / Огласи). Без JS-а се виде све вести. --- */
(function(){
  var grupa = document.querySelector('.vesti-filter');
  if(!grupa) return;
  var poruka = document.querySelector('[data-filter-poruka]');
  var dugmad = grupa.querySelectorAll('[data-filter]');
  grupa.hidden = false;
  function primeni(vrsta, objavi){
    var ukupno = 0;
    document.querySelectorAll('.vesti-godina').forEach(function(sekcija){
      var vidljivih = 0;
      sekcija.querySelectorAll('.vest').forEach(function(v){
        var da = vrsta === 'sve' || v.getAttribute('data-vrsta') === vrsta;
        v.hidden = !da; if(da) vidljivih++;
      });
      sekcija.hidden = vidljivih === 0; ukupno += vidljivih;
    });
    dugmad.forEach(function(b){ b.setAttribute('aria-pressed', b.getAttribute('data-filter') === vrsta ? 'true' : 'false'); });
    if(objavi && poruka){
      var b = grupa.querySelector('[data-filter="' + vrsta + '"]');
      poruka.textContent = (b ? b.textContent : '') + ': ' + ukupno;
    }
  }
  dugmad.forEach(function(b){ b.addEventListener('click', function(){
    var v = b.getAttribute('data-filter');
    primeni(v, true);
    history.replaceState(history.state, '', v === 'sve' ? location.pathname : location.pathname + '#' + v);
  }); });
  var pocetna = location.hash.slice(1);
  if(grupa.querySelector('[data-filter="' + pocetna + '"]')) primeni(pocetna, false);
})();

/* --- Дугме „Одштампај упутство” (странице са stampa: true у CMS-у) --- */
(function(){
  document.querySelectorAll('[data-stampaj]').forEach(function(b){
    b.hidden = false;
    b.addEventListener('click', function(){ window.print(); });
  });
})();

/* --- Преглед нацрта (pregled-nacrta.html, pregled.py): одговори лекара у овом прегледачу и извештај --- */
(function(){
  var alat = document.querySelector('[data-pregled]');
  if(!alat) return;
  alat.hidden = false;
  var KLJUC = 'pregled-nacrta', podaci = {};
  try { podaci = JSON.parse(localStorage.getItem(KLJUC) || '{}'); } catch(e){ podaci = {}; }
  podaci.o = podaci.o || {};
  var ime = document.getElementById('pregled-ime');
  var stanje = alat.querySelector('[data-pregled-stanje]');
  var polja = Array.prototype.slice.call(document.querySelectorAll('[data-pregled-stavka]'));
  function sacuvaj(){ try { localStorage.setItem(KLJUC, JSON.stringify(podaci)); } catch(e){} }
  function osvezi(){
    var gotovo = 0, ispraviti = 0;
    polja.forEach(function(p){
      var o = podaci.o[p.getAttribute('data-pregled-stavka')] || {};
      if(o.v) gotovo++;
      if(o.v === 'ispraviti') ispraviti++;
      p.closest('.pregled-stavka').setAttribute('data-stanje', o.v || '');
    });
    stanje.textContent = 'Прегледано ' + gotovo + ' од ' + polja.length + (ispraviti ? ', за исправку ' + ispraviti : '') + '.';
  }
  ime.value = podaci.ime || '';
  ime.addEventListener('input', function(){ podaci.ime = ime.value; sacuvaj(); });
  polja.forEach(function(p){
    var id = p.getAttribute('data-pregled-stavka'), o = podaci.o[id] || {};
    var tekst = p.querySelector('textarea');
    p.querySelectorAll('input[type=radio]').forEach(function(r){
      r.checked = r.value === o.v;
      r.addEventListener('change', function(){ (podaci.o[id] = podaci.o[id] || {}).v = r.value; sacuvaj(); osvezi(); });
    });
    tekst.value = o.n || '';
    tekst.addEventListener('input', function(){ (podaci.o[id] = podaci.o[id] || {}).n = tekst.value; sacuvaj(); });
  });
  alat.querySelector('[data-pregled-stampaj]').addEventListener('click', function(){ window.print(); });
  var skr = alat.querySelector('[data-pregled-skriveno]');
  skr.addEventListener('click', function(){
    var da = skr.getAttribute('aria-pressed') !== 'true';
    skr.setAttribute('aria-pressed', da ? 'true' : 'false');
    document.body.classList.toggle('pregled-sakrij-tacno', da);
  });
  alat.querySelector('[data-pregled-obrisi]').addEventListener('click', function(){
    if(!window.confirm('Обрисати све ваше одговоре на овом рачунару?')) return;
    podaci = {o: {}}; sacuvaj(); location.reload();
  });
  alat.querySelector('[data-pregled-preuzmi]').addEventListener('click', function(){
    var red = ['ПРЕГЛЕД НАЦРТА, сајт Института за реуматологију',
               'Прегледао/ла: ' + (ime.value || '(није уписано)'),
               'Датум: ' + new Date().toLocaleDateString('sr-RS'), stanje.textContent, ''];
    var grupe = {ispraviti: 'ТРЕБА ИСПРАВИТИ', tacno: 'ТАЧНО', '': 'НИЈЕ ПРЕГЛЕДАНО'};
    ['ispraviti', 'tacno', ''].forEach(function(v){
      var st = polja.filter(function(p){ return ((podaci.o[p.getAttribute('data-pregled-stavka')] || {}).v || '') === v; });
      if(!st.length) return;
      red.push('== ' + grupe[v] + ' (' + st.length + ') ==');
      st.forEach(function(p){
        var li = p.closest('.pregled-stavka'), o = podaci.o[p.getAttribute('data-pregled-stavka')] || {};
        red.push('- ' + li.getAttribute('data-tekst'));
        red.push('  ' + new URL(li.getAttribute('data-link'), location.href).href);
        red.push('  У CMS-у: ' + li.getAttribute('data-cms'));
        if(o.n) red.push('  Напомена: ' + o.n.replace(/\s+/g, ' '));
      });
      red.push('');
    });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([red.join('\r\n')], {type: 'text/plain;charset=utf-8'}));
    a.download = 'pregled-nacrta-' + new Date().toISOString().slice(0, 10) + '.txt';
    document.body.appendChild(a); a.click(); a.remove();
  });
  osvezi();
})();

/* --- Бројање посета (Cloudflare Web Analytics): без колачића, без localStorage-а, без праћења између сајтова.
   Укључено само кад build.py добије токен (<meta name="analitika">). Не учитава се ако је у прегледачу укључено
   „Не прати ме” (Do Not Track) или Global Privacy Control. Детаљи: страница privatnost.html и NADZOR.md. --- */
(function(){
  var m = document.querySelector('meta[name="analitika"]');
  if (!m || !/^[0-9a-f]{32}$/.test(m.content)) return;
  if (navigator.globalPrivacyControl === true || navigator.doNotTrack === '1' || window.doNotTrack === '1') return;
  var s = document.createElement('script');
  s.defer = true;
  s.src = 'https://static.cloudflareinsights.com/beacon.min.js';
  s.setAttribute('data-cf-beacon', JSON.stringify({ token: m.content, spa: false }));
  document.head.appendChild(s);
})();
