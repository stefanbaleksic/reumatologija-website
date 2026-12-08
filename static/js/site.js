// Мени: дугме за мобилни приказ и падајући подменији (тастатура, Escape, клик ван менија).
(function(){
  var toggle = document.querySelector('.nav-toggle');
  var nav = document.getElementById('glavna-navigacija');
  var mq = window.matchMedia('(max-width: 960px)');
  function sync(){ nav.hidden = mq.matches && toggle.getAttribute('aria-expanded') !== 'true'; }
  sync(); mq.addEventListener ? mq.addEventListener('change', sync) : mq.addListener(sync);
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
  document.addEventListener('click', function(e){ if(!mq.matches && !e.target.closest('.nav-item')) closeAll(); });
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
  forma.addEventListener('submit', function(e){ e.preventDefault(); });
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
    status.textContent = prikazi(rez.length ? 'Пронађено страница: ' + rez.length : 'Нема резултата за „' + q + '”. Покушајте другом речју.');
    rez.slice(0, 30).forEach(function(r){
      var li = document.createElement('li'), a = document.createElement('a'), p = document.createElement('p');
      a.href = r.s.u; a.textContent = prikazi(r.s.t);
      p.textContent = prikazi(isecak(r.s.x, reci) || r.s.o);
      li.appendChild(a); li.appendChild(p); lista.appendChild(li);
    });
  }
  var q0 = new URLSearchParams(location.search).get('q');
  if(q0) polje.value = q0;
  fetch(put).then(function(r){ return r.json(); }).then(function(j){ indeks = j; trazi(); })
    .catch(function(){ status.textContent = prikazi('Претрага тренутно не ради. Покушајте касније.'); });
  forma.addEventListener('submit', function(e){
    e.preventDefault();
    if(!indeks) return;
    history.replaceState(null, '', '?q=' + encodeURIComponent(polje.value.trim()));
    trazi();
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
