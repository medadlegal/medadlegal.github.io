/* مِداد — انكماش الهيدر بهدوء عند التمرير (تعديل ١١ في دليل الفخامة).
   مفيش تغيير في ترتيب الروابط: الارتفاع والخلفية بس. */
(function () {
  var h = document.querySelector('header');
  if (!h) return;
  var on = null;
  function sync() {
    var y = window.pageYOffset || document.documentElement.scrollTop || 0;
    var next = y > 40;
    if (next !== on) { on = next; h.classList.toggle('lux-scrolled', next); }
  }
  window.addEventListener('scroll', sync, { passive: true });
  sync();
})();

/* تباعد الحروف: صفر على العربي، ومسموح على اللاتيني بحد أقصى .14em (تعديل ١) */
(function () {
  var ar = /[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]/;
  var els = document.querySelectorAll('.eyebrow');
  for (var i = 0; i < els.length; i++) {
    var txt = (els[i].textContent || '').trim();
    if (txt && !ar.test(txt)) els[i].classList.add('lux-latin');
  }
})();
