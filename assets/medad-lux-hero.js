/* ==========================================================================
   medad-lux-hero.js — homepage only.
   1. the search icon opens an in-page search that filters the site sections
      while the visitor types (instead of leaving the page for /search/);
   2. Esc and a click outside close it;
   3. the three header icons are kept in the order the spec asks for:
      menu, theme, search.
   The drawer itself is built by medad-drawer.js from #navLinks.
   ========================================================================== */
(function () {
  'use strict';

  var LINKS = [
    ['/', 'الرئيسية'],
    ['/articles/', 'المقالات القانونية'],
    ['/situations/', 'اعرف موقفك القانوني'],
    ['/book/', 'احجز استشارة'],
    ['/legal/', 'مجالات العمل'],
    ['/tools/', 'الأدوات'],
    ['/library/', 'المكتبة القانونية'],
    ['/apps/', 'التطبيقات'],
    ['/videos/', 'الفيديوهات'],
    ['/about/', 'عن مِداد'],
    ['/founder/', 'المؤسس'],
    ['/contact/', 'تواصل']
  ];

  /* بحث عربي مرن: تشكيل وتطويل وأشكال الألف والياء والتاء المربوطة */
  function norm(s) {
    return String(s || '')
      .replace(/[\u064B-\u0652\u0670\u0640]/g, '')
      .replace(/[أإآٱ]/g, 'ا')
      .replace(/ى/g, 'ي')
      .replace(/ة/g, 'ه')
      .replace(/\s+/g, ' ')
      .trim()
      .toLowerCase();
  }

  var searchBtn = null;
  var panel = null;
  var input = null;
  var list = null;
  var empty = null;
  var lastFocus = null;

  function build() {
    panel = document.createElement('div');
    panel.className = 'lx-search';
    panel.setAttribute('data-open', 'false');
    panel.setAttribute('role', 'dialog');
    panel.setAttribute('aria-modal', 'true');
    panel.setAttribute('aria-label', 'بحث في الموقع');
    panel.hidden = false;

    var box = document.createElement('div');
    box.className = 'lx-search-box';

    input = document.createElement('input');
    input.type = 'text';
    input.setAttribute('inputmode', 'search');
    input.autocomplete = 'off';
    input.setAttribute('aria-label', 'ابحث في صفحات الموقع');
    input.setAttribute('placeholder', 'ابحث في صفحات الموقع…');

    list = document.createElement('ul');
    list.className = 'lx-search-list';
    list.setAttribute('aria-label', 'نتائج البحث');

    empty = document.createElement('p');
    empty.className = 'lx-search-empty';
    empty.textContent = 'مفيش قسم بالاسم ده. جرّب كلمة تانية.';

    LINKS.forEach(function (it) {
      var li = document.createElement('li');
      var a = document.createElement('a');
      a.href = it[0];
      a.textContent = it[1];
      a.setAttribute('data-q', norm(it[1] + ' ' + it[0]));
      li.appendChild(a);
      list.appendChild(li);
    });

    box.appendChild(input);
    box.appendChild(list);
    box.appendChild(empty);
    panel.appendChild(box);
    document.body.appendChild(panel);

    input.addEventListener('input', filter);
    panel.addEventListener('mousedown', function (e) {
      if (e.target === panel) close();
    });
    panel.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { e.stopPropagation(); close(); }
    });
  }

  function filter() {
    var q = norm(input.value);
    var shown = 0;
    Array.prototype.forEach.call(list.children, function (li) {
      var a = li.firstChild;
      var hit = !q || a.getAttribute('data-q').indexOf(q) !== -1;
      li.style.display = hit ? '' : 'none';
      if (hit) shown++;
    });
    empty.setAttribute('data-show', shown ? 'false' : 'true');
  }

  function open() {
    if (!panel) build();
    lastFocus = document.activeElement;
    panel.setAttribute('data-open', 'true');
    input.value = '';
    filter();
    document.body.style.overflow = 'hidden';
    setTimeout(function () { input.focus(); }, 30);
  }

  function close() {
    if (!panel) return;
    panel.setAttribute('data-open', 'false');
    document.body.style.overflow = '';
    if (searchBtn && searchBtn.focus) searchBtn.focus();
    else if (lastFocus && lastFocus.focus) lastFocus.focus();
  }

  /* the search icon in the header: open the panel instead of navigating */
  document.addEventListener('click', function (e) {
    var t = e.target.closest ? e.target.closest('.md-searchhead') : null;
    if (!t) return;
    e.preventDefault();
    searchBtn = t;
    open();
  }, true);

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && panel && panel.getAttribute('data-open') === 'true') close();
  });

  /* keep the three icons in the order the spec asks for, whatever order
     the other scripts appended them in: menu, theme, search */
  function orderIcons() {
    var bar = document.querySelector('header .container.nav') || document.querySelector('header .mh-bar');
    if (!bar) return;
    var burger = bar.querySelector('.md-burger');
    var theme = bar.querySelector('.md-themehead');
    var search = bar.querySelector('.md-searchhead');
    if (!burger || !theme || !search) return;
    bar.appendChild(burger);
    bar.appendChild(theme);
    bar.appendChild(search);
  }
  orderIcons();
  window.addEventListener('load', orderIcons);
  setTimeout(orderIcons, 600);
})();

/* «أ/» جزء ثابت من القالب، مش من المحتوى: أي تحديث CMS بيكتب نص الـh1 من
   الداتابيز ويمسح الأبناء، فبنتأكد إن البادئة موجودة بعده. */
(function(){
  var PREFIX = 'أ/';
  function ensure(){
    var h = document.getElementById('lx-hero-name') || document.querySelector('.lx-copy h1');
    if (!h) return;
    if (h.querySelector('.lx-hon')) return;
    var t = (h.textContent || '').replace(/\s+/g, ' ').trim();
    if (t.indexOf(PREFIX) === 0) t = t.slice(PREFIX.length).trim();
    var s = document.createElement('span');
    s.className = 'lx-hon';
    s.textContent = PREFIX;
    h.textContent = '';
    h.appendChild(s);
    if (t) h.appendChild(document.createTextNode(' ' + t));
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', ensure);
  ensure();
  setTimeout(ensure, 600); setTimeout(ensure, 1800); setTimeout(ensure, 3500);
  try { new MutationObserver(ensure).observe(document.body, { childList: true, subtree: true }); } catch (e) {}
})();
