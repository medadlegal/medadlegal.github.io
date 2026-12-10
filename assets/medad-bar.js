(function () {
  if (document.querySelector('.md-bar')) return;
  var msg = 'السلام عليكم، أرغب في استشارة قانونية عبر مِداد للمحاماة.';
  var bar = document.createElement('div');
  bar.className = 'md-bar';
  bar.setAttribute('role', 'navigation');
  bar.setAttribute('aria-label', 'تواصل سريع');
  var wa = document.createElement('a');
  wa.className = 'md-bar-wa';
  wa.href = 'https://wa.me/201035718878?text=' + encodeURIComponent(msg);
  wa.target = '_blank';
  wa.rel = 'noopener';
  wa.textContent = 'تواصل عبر واتساب';
  var div = document.createElement('span');
  div.className = 'md-bar-div';
  div.setAttribute('aria-hidden', 'true');
  var call = document.createElement('a');
  call.className = 'md-bar-call';
  call.href = 'tel:+201035718878';
  call.setAttribute('aria-label', 'اتصال هاتفي');
  call.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.57 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.25.2 2.45.57 3.6a1 1 0 0 1-.25 1z"/></svg>';
  bar.appendChild(wa);
  bar.appendChild(div);
  bar.appendChild(call);
  document.body.appendChild(bar);
  /* الوضع العائم: بس في الصفحات اللي بتطلبه (الرئيسية) — يظهر بعد 300px سكرول */
  if (document.body.hasAttribute('data-floatbar')) {
    bar.classList.add('md-bar-float');
    var shown = false;
    function sync() {
      var y = window.pageYOffset || document.documentElement.scrollTop || 0;
      var next = y > 300;
      if (next === shown) return;
      shown = next;
      bar.classList.toggle('is-on', next);
      document.body.classList.toggle('fb-on', next);
    }
    window.addEventListener('scroll', sync, { passive: true });
    window.addEventListener('resize', sync, { passive: true });
    sync();
  }
})();
