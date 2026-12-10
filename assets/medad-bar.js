(function () {
  var msg = 'السلام عليكم، أرغب في استشارة قانونية عبر مِداد للمحاماة.';
  var WA = 'https://wa.me/201035718878?text=' + encodeURIComponent(msg);
  var WA_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M12 2a10 10 0 0 0-8.6 15L2 22l5.2-1.4A10 10 0 1 0 12 2zm0 18a8 8 0 0 1-4.1-1.1l-.3-.2-3 .8.8-2.9-.2-.3A8 8 0 1 1 12 20zm4.5-5.8c-.2-.1-1.4-.7-1.6-.8-.2-.1-.4-.1-.5.1l-.7.9c-.1.2-.3.2-.5.1a6.5 6.5 0 0 1-3.2-2.8c-.1-.2 0-.4.1-.5l.6-.7c.1-.2.1-.3 0-.5l-.7-1.6c-.1-.3-.3-.3-.5-.3h-.5c-.2 0-.5.1-.7.3-.7.7-.9 1.6-.6 2.6.6 1.9 2.9 4.2 4.8 4.8 1 .3 1.9.1 2.6-.6.2-.2.3-.5.3-.7v-.5c0-.2 0-.4-.3-.5z"/></svg>';

  /* ---------- شريط آخر الصفحة (زي ما هو) ---------- */
  if (!document.querySelector('.md-bar')) {
    var bar = document.createElement('div');
    bar.className = 'md-bar';
    bar.setAttribute('role', 'navigation');
    bar.setAttribute('aria-label', 'تواصل سريع');
    var wa = document.createElement('a');
    wa.className = 'md-bar-wa';
    wa.href = WA;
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
  }

  /* ---------- بانر «احجز استشارة» فوق الفوتر ---------- */
  var isBookPage = /^\/book\/?$/.test(location.pathname);
  if (!isBookPage && !document.querySelector('.md-ctaband')) {
    var foots = document.querySelectorAll('footer');
    var foot = foots.length ? foots[foots.length - 1] : null;   /* فوتر الصفحة هو الأخير، مش فوتر اقتباس آراء العملاء */
    if (foot && foot.parentNode) {
      var band = document.createElement('section');
      band.className = 'md-ctaband';
      band.setAttribute('aria-label', 'احجز استشارة');
      band.innerHTML = '<div class="md-ctaband-in"><p>محتاج استشارة قانونية؟</p><a href="/book/">احجز استشارة</a></div>';
      foot.parentNode.insertBefore(band, foot);
    }
  }

  /* ---------- زرار واتساب العائم ---------- */
  if (document.querySelector('.md-fab')) return;

  var fab = document.createElement('a');
  fab.className = 'md-fab';
  fab.href = WA;
  fab.target = '_blank';
  fab.rel = 'noopener';
  fab.setAttribute('aria-label', 'تواصل عبر واتساب');
  fab.innerHTML = WA_SVG;
  document.body.appendChild(fab);

  /* أقسام لما تبان في الشاشة الزرار يختفي: النموذج، التواصل، الفوتر، شريط آخر الصفحة */
  var HIDE_SEL = 'footer, #contact, .contact-block, .foot-contact, #bk, form, .md-bar';
  var nearEnd = false;

  function menuOpen() {
    return document.body.classList.contains('md-open') ||
      !!document.querySelector('.md-drawer[data-open="true"]') ||
      !!document.querySelector('.mh-drawer[data-open="true"]') ||
      !!document.querySelector('#navLinks.open');
  }

  var showOnUp = false;
  var lastY = window.pageYOffset || document.documentElement.scrollTop || 0;

  function apply() {
    var y = window.pageYOffset || document.documentElement.scrollTop || 0;
    var on = showOnUp && y > 300 && !nearEnd && !menuOpen();
    if (on === fab.classList.contains('is-on')) return;
    fab.classList.toggle('is-on', on);
  }

  function onScroll() {
    var y = window.pageYOffset || document.documentElement.scrollTop || 0;
    var dy = y - lastY;
    if (Math.abs(dy) > 4) showOnUp = dy < 0;   /* لفوق = يظهر، لتحت = يختفي */
    if (y <= 300) showOnUp = false;            /* أول 300px مخفي دايمًا */
    lastY = y;
    apply();
  }

  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll, { passive: true });

  if ('IntersectionObserver' in window) {
    var seen = [];
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        var i = seen.indexOf(en.target);
        if (en.isIntersecting && i === -1) seen.push(en.target);
        else if (!en.isIntersecting && i !== -1) seen.splice(i, 1);
      });
      nearEnd = seen.length > 0;
      apply();
    }, { threshold: 0 });
    Array.prototype.forEach.call(document.querySelectorAll(HIDE_SEL), function (el) {
      io.observe(el);
    });
  }

  /* القائمة مفتوحة = الزرار مخفي */
  if ('MutationObserver' in window) {
    var mo = new MutationObserver(apply);
    mo.observe(document.body, { attributes: true, attributeFilter: ['class'] });
    Array.prototype.forEach.call(
      document.querySelectorAll('#medadDrawer, .md-drawer, .mh-drawer, #navLinks'),
      function (el) { mo.observe(el, { attributes: true, attributeFilter: ['class', 'data-open'] }); }
    );
  }

  apply();
})();
