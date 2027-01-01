/* دخول متتالي لكروت التخصصات — مرة واحدة، ويحترم تقليل الحركة.
   الأمان: الكروت مخفية بالـCSS بس لو السكربت ده اشتغل فعلاً (html.js-reveal)،
   فلو الملف ماوصلش أو حصل خطأ، الكروت بتبان عادي. وفيه مؤقت احتياطي بيكشف كل حاجة. */
(function () {
  var cards = Array.prototype.slice.call(document.querySelectorAll('.ak-grid .ak-card'));
  if (!cards.length) return;

  function revealAll() {
    for (var i = 0; i < cards.length; i++) cards[i].classList.add('is-in');
  }

  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce || !('IntersectionObserver' in window)) { revealAll(); return; }

  var root = document.documentElement;
  root.classList.add('js-reveal');

  // احتياطي: لو الحركة ماشتغلتش لأي سبب، كل الكروت تبان بعد ٢.٥ ثانية.
  window.setTimeout(function () {
    var hidden = 0;
    for (var i = 0; i < cards.length; i++) {
      if (!cards[i].classList.contains('is-in')) hidden++;
    }
    if (hidden) revealAll();
  }, 2500);

  // احتياطي تاني: أي خطأ في الصفحة بعد كده مايسيبش حاجة مخفية.
  window.addEventListener('error', revealAll);
  window.addEventListener('pageshow', function (e) { if (e.persisted) revealAll(); });

  var io = new IntersectionObserver(function (entries) {
    var batch = entries.filter(function (e) { return e.isIntersecting; });
    batch.sort(function (a, b) {
      return cards.indexOf(a.target) - cards.indexOf(b.target);
    });
    batch.forEach(function (e, i) {
      var el = e.target;
      el.style.transitionDelay = (i * 70) + 'ms';
      el.classList.add('is-in');
      io.unobserve(el);
      window.setTimeout(function () { el.style.transitionDelay = ''; }, 900 + i * 70);
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.12 });
  cards.forEach(function (c) { io.observe(c); });
})();
