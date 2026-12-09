/* قائمة الموبايل: همبرجر واحد يفتح درج التنقل — الروابط الأفقية للديسكتوب فقط */
(function () {
  var nav = document.getElementById('navLinks');
  if (!nav) return;
  var bar = nav.parentElement;
  var btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'mh-navtoggle';
  btn.setAttribute('aria-label', 'فتح القائمة');
  btn.setAttribute('aria-expanded', 'false');
  btn.setAttribute('aria-controls', 'navLinks');
  btn.innerHTML = '&#9776;';
  bar.appendChild(btn);
  var bd = document.createElement('div');
  bd.className = 'mh-navbackdrop';
  bd.hidden = true;
  document.body.appendChild(bd);
  function setOpen(open) {
    nav.classList.toggle('open', open);
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    btn.setAttribute('aria-label', open ? 'إغلاق القائمة' : 'فتح القائمة');
    btn.innerHTML = open ? '&times;' : '&#9776;';
    bd.hidden = !open;
    document.body.style.overflow = open ? 'hidden' : '';
    if (open) { var f = nav.querySelector('a'); if (f) f.focus(); }
  }
  btn.addEventListener('click', function () { setOpen(!nav.classList.contains('open')); });
  bd.addEventListener('click', function () { setOpen(false); });
  nav.addEventListener('click', function (e) { if (e.target.closest('a')) setOpen(false); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') setOpen(false); });
})();
