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
  document.body.classList.add('has-md-bar');

  // يظهر بعد نزول ~65% من الشاشة الأولى، أو بعد أول قسم في المقالات الطويلة. يختفي لو رجع لفوق.
  var isArticle = /^\/articles\/[^/]+\/?/.test(location.pathname);
  var ticking = false;
  function threshold() {
    if (isArticle) {
      var h = document.querySelector('article h2, main h2, h2');
      if (h) return h.getBoundingClientRect().top + window.pageYOffset;
    }
    return window.innerHeight * 0.65;
  }
  function update() {
    ticking = false;
    var on = window.pageYOffset > threshold();
    bar.classList.toggle('is-on', on);
  }
  function onScroll() { if (!ticking) { ticking = true; requestAnimationFrame(update); } }
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll);
  update();
})();
