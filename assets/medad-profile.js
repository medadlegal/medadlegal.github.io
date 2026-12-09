/* مِداد — سلوك صفحات المؤسس: قائمة جانبية + تبديل الوضع الليلي/الصباحي */
(function () {
  var drawer = document.getElementById('mhDrawer');
  var overlay = document.getElementById('mhOverlay');
  var burger = document.getElementById('mhBurger');
  var closeBtn = document.getElementById('mhClose');

  function setOpen(open) {
    if (!drawer || !overlay || !burger) return;
    drawer.setAttribute('data-open', open ? 'true' : 'false');
    drawer.setAttribute('aria-hidden', open ? 'false' : 'true');
    overlay.setAttribute('data-open', open ? 'true' : 'false');
    burger.setAttribute('aria-expanded', open ? 'true' : 'false');
    document.body.style.overflow = open ? 'hidden' : '';
    if (open) {
      var first = drawer.querySelector('a.dr-link, button');
      if (first) first.focus();
    } else {
      burger.focus();
    }
  }

  if (burger) burger.addEventListener('click', function () { setOpen(true); });
  if (closeBtn) closeBtn.addEventListener('click', function () { setOpen(false); });
  if (overlay) overlay.addEventListener('click', function () { setOpen(false); });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && drawer && drawer.getAttribute('data-open') === 'true') setOpen(false);
  });
  if (drawer) {
    drawer.addEventListener('click', function (e) {
      if (e.target.closest('a.dr-link')) setOpen(false);
    });
  }

  var KEY = 'medad-theme';
  function label(t) {
    var dark = t === 'dark';
    document.querySelectorAll('[data-theme-toggle]').forEach(function (btn) {
      btn.setAttribute('aria-pressed', dark ? 'true' : 'false');
      var span = btn.querySelector('[data-theme-label]');
      if (span) span.textContent = dark ? 'الوضع الصباحي' : 'الوضع الليلي';
      btn.setAttribute('aria-label', dark ? 'التبديل إلى الوضع الصباحي' : 'التبديل إلى الوضع الليلي');
    });
  }
  function apply(t, save) {
    document.documentElement.setAttribute('data-theme', t);
    if (save) { try { localStorage.setItem(KEY, t); } catch (e) {} }
    label(t);
  }
  document.querySelectorAll('[data-theme-toggle]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      apply(next, true);
    });
  });
  label(document.documentElement.getAttribute('data-theme') || 'dark');
})();
