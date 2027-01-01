/* ============================================================
   MEDAD — motion layer
   ظهور الأقسام مع النزول + نعومة تحميل الصور. مفيش مكتبات.
   الصفحة مقروءة بالكامل لو الجافاسكريبت متعطل: كل الإخفاء بيتحط من هنا،
   والجافاسكريبت بيشتغل بس على العناصر اللي تحت الشاشة أصلاً.
   ============================================================ */
/* حماية من التأطير: لو الصفحة اتحطت جوّه إطار على موقع تاني */
try{if(window.self!==window.top){try{window.top.location.href=window.self.location.href;}catch(e){document.documentElement.style.display="none";}}}catch(e){}
(function () {
  var d = document, w = window;
  if (!('IntersectionObserver' in w)) return;
  if (w.matchMedia && w.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  var main = d.getElementById('app') || d.getElementById('main-content') || d.querySelector('main');
  if (!main) return;

  var io = new IntersectionObserver(function (entries) {
    for (var k = 0; k < entries.length; k++) {
      if (entries[k].isIntersecting) {
        entries[k].target.classList.add('mo-in');
        io.unobserve(entries[k].target);
      }
    }
  }, { rootMargin: '0px 0px -6% 0px', threshold: 0 });

  /* كل نداء بيلم اللي لسه متخفي ومش متشاف. بنعيدها كذا مرة لأن ترتيب
     أقسام الصفحة بيتغير بعد التحميل، والعناصر الجديدة محتاجة مراقب جديد. */
  function scan() {
    var vh = w.innerHeight || 800;
    var secs = main.querySelectorAll('section:not([data-mo])');
    for (var i = 0; i < secs.length; i++) {
      var el = secs[i];
      if (el.classList.contains('mh') || el.classList.contains('lx-hero')) continue;
      if (el.getBoundingClientRect().top < vh * 0.9) continue;
      el.setAttribute('data-mo', '');
      io.observe(el);
    }
  }

  /* شبكة أمان ثانية: أي حاجة بقت جوه الشاشة بتظهر فورًا، من غير ما نعتمد
     على المراقب. بتشتغل مع السكرول والتحجيم، ومش بتلمس أي حاجة ظاهرة. */
  var ticking = false;
  function sweep() {
    ticking = false;
    var vh = w.innerHeight || 800;
    var pend = main.querySelectorAll('[data-mo]:not(.mo-in)');
    for (var i = 0; i < pend.length; i++) {
      if (pend[i].getBoundingClientRect().top < vh * 0.94) pend[i].classList.add('mo-in');
    }
  }
  function onScroll() { if (!ticking) { ticking = true; w.requestAnimationFrame(sweep); } }

  scan();
  setTimeout(scan, 350);
  setTimeout(scan, 1200);
  setTimeout(scan, 2600);
  w.addEventListener('scroll', onScroll, { passive: true });
  w.addEventListener('resize', onScroll, { passive: true });
  setTimeout(sweep, 3000);

  /* شبكة أمان أخيرة: لو المراقب أو السكرول ماشتغلوش لأي سبب، مفيش قسم يفضل مخفي. */
  function revealAll() {
    var pend = main.querySelectorAll('[data-mo]:not(.mo-in)');
    for (var i = 0; i < pend.length; i++) pend[i].classList.add('mo-in');
  }
  setTimeout(revealAll, 6000);
  w.addEventListener('error', revealAll);
  w.addEventListener('pageshow', function (e) { if (e.persisted) revealAll(); });

  /* صور الأقسام اللي تحت الشاشة: fade عند التحميل. اللي فوق الشاشة بيظهر على طول. */
  var imgs = main.querySelectorAll('img');
  var pending = [], i, im;
  for (i = 0; i < imgs.length; i++) {
    im = imgs[i];
    if (im.complete && im.naturalWidth) continue;
    if (im.getBoundingClientRect().top < (w.innerHeight || 800)) continue;
    im.setAttribute('data-mo-img', '');
    pending.push(im);
    im.addEventListener('load', function (e) { e.currentTarget.classList.add('mo-img-in'); });
    im.addEventListener('error', function (e) { e.currentTarget.classList.add('mo-img-in'); });
  }
  if (pending.length) setTimeout(function () {
    for (var n = 0; n < pending.length; n++) pending[n].classList.add('mo-img-in');
  }, 6000);
})();

/* ============================================================
   بارالاكس الهيرو — 7 بكسل للبرواز، والنص عكسها بنسبة أثلث.
   المستمع على المستند مش على الهيرو، لأن ترتيب الصفحة بيتغير بعد التحميل
   وبعض العناصر بتتبدل. transform فقط: مفيش إعادة تخطيط ومفيش أي حاجة بتختفي.
   ============================================================ */
(function () {
  var d = document, w = window;
  if (!w.matchMedia || !w.requestAnimationFrame) return;
  if (w.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  if (w.innerWidth < 900) return;

  var MAX = 7, tx = 0, ty = 0, cx = 0, cy = 0, raf = 0, cached = null;

  function hero() {
    if (cached && d.contains(cached)) return cached;
    cached = d.querySelector('.lx-hero');
    return cached;
  }
  function apply() {
    var h = hero();
    if (!h) return;
    h.style.setProperty('--lx-px', cx.toFixed(2) + 'px');
    h.style.setProperty('--lx-py', cy.toFixed(2) + 'px');
  }
  function tick() {
    cx += (tx - cx) * 0.16;
    cy += (ty - cy) * 0.16;
    apply();
    if (Math.abs(tx - cx) > 0.08 || Math.abs(ty - cy) > 0.08) {
      raf = w.requestAnimationFrame(tick);
    } else {
      cx = tx; cy = ty; apply(); raf = 0;
    }
  }
  function kick() { if (!raf) raf = w.requestAnimationFrame(tick); }

  d.addEventListener('pointermove', function (e) {
    if (e.pointerType === 'touch') return;
    var h = hero();
    if (!h) return;
    var r = h.getBoundingClientRect();
    var inside = e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom;
    if (!inside) {
      if (tx || ty) { tx = 0; ty = 0; kick(); }
      return;
    }
    var nx = (e.clientX - r.left) / r.width - 0.5;
    var ny = (e.clientY - r.top) / r.height - 0.5;
    tx = -nx * MAX; ty = -ny * MAX * 0.7;
    kick();
  }, { passive: true });

  d.addEventListener('pointerleave', function () { tx = 0; ty = 0; kick(); }, true);
  w.addEventListener('blur', function () { tx = 0; ty = 0; kick(); });
})();
