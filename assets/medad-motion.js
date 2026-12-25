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

  var vh = w.innerHeight || 800;

  /* ---- 1) الأقسام: بس اللي تحت الشاشة، وكل قسم بيظهر مرة واحدة ---- */
  var secs = main.querySelectorAll('section');
  var queue = [], i, el, r;
  for (i = 0; i < secs.length; i++) {
    el = secs[i];
    if (el.classList.contains('mh')) continue;      /* الهيرو له ظهوره الخاص في CSS */
    if (el.hasAttribute('data-mo')) continue;
    r = el.getBoundingClientRect();
    if (r.top < vh * 0.9) continue;                 /* ظاهر أو جزء منه ظاهر: ما نلمسوش */
    el.setAttribute('data-mo', '');
    queue.push(el);
  }
  if (queue.length) {
    var io = new IntersectionObserver(function (entries) {
      for (var k = 0; k < entries.length; k++) {
        if (entries[k].isIntersecting) {
          entries[k].target.classList.add('mo-in');
          io.unobserve(entries[k].target);
        }
      }
    }, { rootMargin: '0px 0px -6% 0px', threshold: 0 });
    for (i = 0; i < queue.length; i++) io.observe(queue[i]);
    setTimeout(function () {                        /* شبكة أمان: كل حاجة تظهر بعد 8 ثواني مهما حصل */
      for (var n = 0; n < queue.length; n++) queue[n].classList.add('mo-in');
    }, 8000);
  }

  /* ---- 2) صور الأقسام اللي تحت الشاشة: fade عند التحميل ---- */
  var imgs = main.querySelectorAll('img');
  var pending = [], im, done;
  for (i = 0; i < imgs.length; i++) {
    im = imgs[i];
    if (im.complete && im.naturalWidth) continue;   /* محمّلة خلاص */
    if (im.getBoundingClientRect().top < vh) continue; /* اللي فوق الشاشة يظهر على طول */
    im.setAttribute('data-mo-img', '');
    pending.push(im);
    done = function (e) { e.currentTarget.classList.add('mo-img-in'); };
    im.addEventListener('load', done);
    im.addEventListener('error', done);
  }
  if (pending.length) setTimeout(function () {
    for (var n = 0; n < pending.length; n++) pending[n].classList.add('mo-img-in');
  }, 6000);
})();
