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
