/* مِداد — انكماش الهيدر بهدوء عند التمرير (تعديل ١١ في دليل الفخامة).
   مفيش تغيير في ترتيب الروابط: الارتفاع والخلفية بس. */
/* حماية من التأطير: لو الصفحة اتحطت جوّه إطار على موقع تاني */
try{if(window.self!==window.top){try{window.top.location.href=window.self.location.href;}catch(e){document.documentElement.style.display="none";}}}catch(e){}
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

/* حقل التاريخ في صفحة الحجز: بديل عربي بدل mm/dd/yyyy */
(function () {
  var d = document.getElementById('bk-d');
  if (!d || !d.parentNode || d.parentNode.classList.contains('lux-date-wrap')) return;
  var w = document.createElement('span');
  w.className = 'lux-date-wrap';
  d.parentNode.insertBefore(w, d);
  w.appendChild(d);
  var ph = document.createElement('span');
  ph.className = 'lux-date-ph';
  ph.setAttribute('aria-hidden', 'true');
  ph.textContent = 'يوم / شهر / سنة';
  w.appendChild(ph);
  function sync() { w.classList.toggle('is-empty', !d.value); }
  d.addEventListener('input', sync);
  d.addEventListener('change', sync);
  sync();
})();
