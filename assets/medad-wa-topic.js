/* قبل فتح واتساب: يختار نوع الموضوع، والرسالة الجاهزة تشيل النوع واسم الصفحة.
   من غير جافاسكريبت: اللينك الأصلي شغال زي ما هو. */
(function () {
  var TOPICS = ['مدني', 'جنائي', 'أسرة', 'عمل', 'عقاري', 'عقود', 'تعويضات', 'تأسيس شركات', 'أخرى'];
  var links = [];
  var pending = null, back = null, sheet = null, lastFocus = null;

  function pageLabel() {
    var t = (document.title || '').split(/[—|·–]/)[0].trim();
    return t || location.pathname;
  }

  function build(href, topic) {
    var u;
    try { u = new URL(href, location.href); } catch (e) { return href; }
    var base = u.searchParams.get('text') || '';
    var extra = 'نوع الموضوع: ' + topic + '\nالصفحة: ' + pageLabel();
    u.searchParams.set('text', base ? base + '\n\n' + extra : extra);
    return u.toString();
  }

  function close() {
    if (!sheet) return;
    sheet.classList.remove('mwt-on');
    back.classList.remove('mwt-on');
    var s = sheet, b = back;
    setTimeout(function () { s.remove(); b.remove(); }, 280);
    sheet = back = null;
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }

  function open(href) {
    pending = href;
    lastFocus = document.activeElement;
    back = document.createElement('div');
    back.className = 'mwt-back';
    back.addEventListener('click', close);
    sheet = document.createElement('div');
    sheet.className = 'mwt-sheet';
    sheet.setAttribute('role', 'dialog');
    sheet.setAttribute('aria-modal', 'true');
    sheet.setAttribute('aria-label', 'نوع الموضوع');
    var h = document.createElement('h2');
    h.textContent = 'نوع الموضوع إيه؟';
    var sub = document.createElement('p');
    sub.className = 'mwt-sub';
    sub.textContent = 'اختار النوع، وهنفتح واتساب برسالة فيها النوع والصفحة.';
    var grid = document.createElement('div');
    grid.className = 'mwt-grid';
    TOPICS.forEach(function (t) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'mwt-opt';
      b.textContent = t;
      b.addEventListener('click', function () {
        var url = build(pending, t);
        close();
        window.open(url, '_blank', 'noopener');
      });
      grid.appendChild(b);
    });
    var foot = document.createElement('p');
    foot.className = 'mwt-foot';
    var plain = document.createElement('a');
    plain.href = href;
    plain.textContent = 'افتح واتساب من غير اختيار';
    plain.setAttribute('rel', 'noopener');
    var hint = document.createElement('span');
    hint.textContent = 'الرسالة بتوصل للمكتب مباشرة';
    foot.appendChild(plain);
    foot.appendChild(hint);
    var x = document.createElement('button');
    x.type = 'button';
    x.className = 'mwt-close';
    x.setAttribute('aria-label', 'إغلاق');
    x.textContent = '×';
    x.addEventListener('click', close);
    sheet.appendChild(x);
    sheet.appendChild(h);
    sheet.appendChild(sub);
    sheet.appendChild(grid);
    sheet.appendChild(foot);
    document.body.appendChild(back);
    document.body.appendChild(sheet);
    requestAnimationFrame(function () {
      back.classList.add('mwt-on');
      sheet.classList.add('mwt-on');
      var first = sheet.querySelector('.mwt-opt');
      if (first) first.focus({ preventScroll: true });
    });
    document.addEventListener('keydown', onKey);
  }

  function onKey(e) {
    if (e.key === 'Escape') { document.removeEventListener('keydown', onKey); close(); }
  }

  function onClick(e) {
    if (e.defaultPrevented) return;
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button === 1) return;
    var a = e.target && e.target.closest ? e.target.closest('a[href*="wa.me/"], a[href*="api.whatsapp.com"]') : null;
    if (!a) return;
    if (a.hasAttribute('data-mwt-skip')) return;
    e.preventDefault();
    open(a.getAttribute('href'));
  }

  document.addEventListener('click', onClick);

})();
