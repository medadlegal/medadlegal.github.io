/* دخول متتالي لكروت التخصصات — مرة واحدة، ويحترم تقليل الحركة */
(function () {
  var cards = Array.prototype.slice.call(document.querySelectorAll('.ak-grid .ak-card'));
  if (!cards.length) return;
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce || !('IntersectionObserver' in window)) {
    cards.forEach(function (c) { c.classList.add('is-in'); });
    return;
  }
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
