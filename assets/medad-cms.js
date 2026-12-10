/* MEDAD CMS — بيرسم محتوى الموقع من قاعدة البيانات في المتصفح.
   الصفحة بتوصل ثابتة (HTML) للزوار ومحركات البحث، وبعدين القيم
   اللي في الداتابيز بتحل محلها من غير إعادة نشر. لو الداتابيز مش
   متاحة أو الجداول لسه ما اتعملتش، الصفحة تفضل زي ما هي. */
(function () {
  'use strict';
  var SB = { url: 'https://xwkyiuuxccdrnipveoto.supabase.co', key: 'sb_publishable_b48qMm3tM46YQtYTak-Qqw_lghXD_HR' };
  var ALLOW = { P: 1, BR: 1, STRONG: 1, B: 1, EM: 1, I: 1, U: 1, UL: 1, OL: 1, LI: 1, H2: 1, H3: 1, H4: 1, A: 1, BLOCKQUOTE: 1, SPAN: 1, DIV: 1, SMALL: 1, HR: 1, TABLE: 1, THEAD: 1, TBODY: 1, TR: 1, TD: 1, TH: 1 };

  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function digits(v) { return String(v || '').replace(/\D/g, ''); }

  /* تنظيف أي HTML جاي من الداتابيز قبل عرضه: وسوم مسموحة بس،
     بدون on* ولا style ولا javascript: */
  function clean(html) {
    var box = document.createElement('div');
    box.innerHTML = String(html || '');
    $$('*', box).forEach(function (el) {
      if (!ALLOW[el.tagName]) {
        var text = document.createTextNode(el.textContent || '');
        el.parentNode.replaceChild(text, el);
        return;
      }
      Array.prototype.slice.call(el.attributes).forEach(function (a) {
        var n = a.name.toLowerCase();
        if (n.indexOf('on') === 0 || n === 'style' || n === 'srcdoc') { el.removeAttribute(a.name); return; }
        if ((n === 'href' || n === 'src') && /^\s*(javascript|data|vbscript):/i.test(a.value)) el.removeAttribute(a.name);
      });
    });
    return box.innerHTML;
  }

  function setRich(el, value) {
    el.textContent = '';
    String(value).split('\n\n').forEach(function (para, pi) {
      if (pi) el.appendChild(document.createElement('br'));
      if (pi) el.appendChild(document.createElement('br'));
      para.split('\n').forEach(function (line, li) {
        if (li) el.appendChild(document.createElement('br'));
        el.appendChild(document.createTextNode(line));
      });
    });
  }

  function applyBlocks(blocks) {
    Object.keys(blocks || {}).forEach(function (key) {
      var b = blocks[key];
      if (!b || !b.ar) return;
      var els = $$('[data-cms="' + key.replace(/"/g, '\\"') + '"]');
      els.forEach(function (el) {
        try {
          if (b.kind === 'link') {
            el.setAttribute('href', b.ar);
            if (b.text) el.textContent = b.text;
          } else if (b.kind === 'image') {
            el.setAttribute('src', b.ar);
            if (b.text) el.setAttribute('alt', b.text);
          } else if (b.kind === 'html') {
            el.innerHTML = clean(b.ar);
          } else {
            setRich(el, b.ar);
          }
        } catch (e) { /* عنصر واحد ما يوقفش الصفحة */ }
      });
    });
  }

  function applySettings(s) {
    if (!s) return;
    var phone = s.phone_primary && s.phone_primary.ar;
    var wa = s.whatsapp && s.whatsapp.ar;
    var mail = s.email && s.email.ar;
    if (phone) {
      $$('a[href^="tel:"]').forEach(function (a) {
        a.setAttribute('href', 'tel:+20' + digits(phone).replace(/^0/, ''));
        if (/^اتصال/.test(a.getAttribute('aria-label') || '')) a.setAttribute('aria-label', 'اتصال على ' + phone);
        if (/^اتصال/.test(a.getAttribute('title') || '')) a.setAttribute('title', 'اتصال على ' + phone);
      });
    }
    if (wa) {
      var waNum = digits(wa).replace(/^0/, '');
      $$('a[href*="wa.me"]').forEach(function (a) {
        // بنغيّر الرقم بس، ونحافظ على نص الرسالة اللي في الرابط
        var href = a.getAttribute('href') || '';
        a.setAttribute('href', href.replace(/^(https?:\/\/wa\.me\/)\d+/, '$1' + waNum));
      });
    }
    if (mail) {
      $$('a[href^="mailto:"]').forEach(function (a) { a.setAttribute('href', 'mailto:' + mail); });
    }
    var root = document.documentElement;
    if (s.color_primary && s.color_primary.ar) {
      root.style.setProperty('--burgundy', s.color_primary.ar);
      root.style.setProperty('--charcoal', s.color_primary.ar);
    }
    if (s.color_accent && s.color_accent.ar) root.style.setProperty('--gold', s.color_accent.ar);
    if (s.seo_title && s.seo_title.ar && isHome()) document.title = s.seo_title.ar;
    if (s.seo_description && s.seo_description.ar) {
      var m = document.querySelector('meta[name="description"]');
      if (m && isHome()) m.setAttribute('content', s.seo_description.ar);
    }
  }

  function isHome() {
    var p = location.pathname.replace(/index\.html$/, '');
    return p === '/' || p === '' || p === '/medad/';
  }

  function applySections(list) {
    if (!list || !list.length) return;
    var byKey = {};
    list.forEach(function (s) { byKey[s.key] = s; });
    $$('section[data-section]').forEach(function (el) {
      var s = byKey[el.getAttribute('data-section')];
      if (!s) return;
      if (!s.visible) { el.hidden = true; el.style.display = 'none'; }
    });
    // الترتيب: جوه نفس الأب بس (الأقسام متداخلة في الصفحة)
    var parents = {};
    list.forEach(function (s) {
      var el = document.querySelector('section[data-section="' + s.key + '"]');
      if (el && el.parentNode) {
        var id = s.key;
        parents[id] = el;
      }
    });
    Object.keys(parents).forEach(function (key) {
      var el = parents[key];
      var sibs = $$('section[data-section]', el.parentNode);
      if (sibs.length < 2) return;
      sibs.sort(function (a, b) {
        var ka = byKey[a.getAttribute('data-section')], kb = byKey[b.getAttribute('data-section')];
        return (ka ? ka.order : 0) - (kb ? kb.order : 0);
      });
      sibs.forEach(function (sib) { el.parentNode.appendChild(sib); });
    });
  }

  function renderItems(container, group, items) {
    var rows = (items || []).filter(function (i) { return i.grp === group; });
    if (!rows.length) return;
    rows.sort(function (a, b) { return (a.order || 0) - (b.order || 0); });
    container.textContent = '';
    rows.forEach(function (it) {
      var card;
      if (group === 'services') {
        card = document.createElement('a');
        card.className = 'card' + (it.highlight ? ' feat' : '');
        card.setAttribute('href', it.link || '#');
        var ico = document.createElement('span');
        ico.className = 'ico';
        ico.innerHTML = it.icon ? clean(it.icon) : '';
        card.appendChild(ico);
        var h3 = document.createElement('h3');
        h3.textContent = it.title || '';
        if (it.tag) {
          var tag = document.createElement('span');
          tag.className = 'feat-tag';
          tag.textContent = it.tag;
          h3.appendChild(document.createTextNode(' '));
          h3.appendChild(tag);
        }
        card.appendChild(h3);
        var p = document.createElement('p');
        p.textContent = it.desc || '';
        card.appendChild(p);
      } else if (group === 'areas') {
        card = document.createElement('a');
        card.className = 'card';
        card.setAttribute('href', it.link || '#');
        var t = document.createElement('h3'); t.textContent = it.title || '';
        var d = document.createElement('p'); d.textContent = it.desc || '';
        card.appendChild(t); card.appendChild(d);
      } else {
        card = document.createElement('div');
        card.className = 'card';
        var n = document.createElement('span'); n.className = 'stepn'; n.textContent = String(Math.round((it.order || 10) / 10));
        var th = document.createElement('h3'); th.textContent = it.title || '';
        var dp = document.createElement('p'); dp.textContent = it.desc || '';
        card.appendChild(n); card.appendChild(th); card.appendChild(dp);
      }
      container.appendChild(card);
    });
  }

  function renderFaqs(container, faqs) {
    if (!faqs || !faqs.length) return;
    container.textContent = '';
    faqs.slice().sort(function (a, b) { return (a.order || 0) - (b.order || 0); }).forEach(function (f) {
      var d = document.createElement('details');
      d.className = 'faq-item';
      var s = document.createElement('summary');
      s.textContent = f.q || '';
      var p = document.createElement('p');
      p.textContent = f.a || '';
      d.appendChild(s); d.appendChild(p);
      container.appendChild(d);
    });
  }

  function renderMenus(menus) {
    if (!menus) return;
    var nav = document.querySelector('#navLinks');
    if (nav && menus.top && menus.top.length) {
      var keep = $$('button', nav);
      var frag = document.createDocumentFragment();
      menus.top.slice().sort(function (a, b) { return (a.order || 0) - (b.order || 0); }).forEach(function (m) {
        var a = document.createElement('a');
        a.setAttribute('href', m.url || './');
        a.textContent = m.label || '';
        frag.appendChild(a);
      });
      nav.textContent = '';
      nav.appendChild(frag);
      keep.forEach(function (b) { nav.appendChild(b); });
    }
    var foot = document.querySelector('.foot-links');
    if (foot && menus.footer && menus.footer.length) {
      var icons = $$('a', foot).filter(function (a) { return a.querySelector('svg'); });
      var f2 = document.createDocumentFragment();
      menus.footer.slice().sort(function (a, b) { return (a.order || 0) - (b.order || 0); }).forEach(function (m) {
        var a = document.createElement('a');
        a.setAttribute('href', m.url || './');
        a.textContent = m.label || '';
        f2.appendChild(a);
      });
      foot.textContent = '';
      foot.appendChild(f2);
      icons.forEach(function (a) { foot.appendChild(a); });
    }
  }

  function renderTestimonials(list) {
    var rows = (list || []).filter(function (t) { return t.quote; });
    if (!rows.length) return;
    var host = document.querySelector('[data-cms-list="testimonials"]');
    if (!host) {
      var faq = document.querySelector('section[data-section="faq"]');
      if (!faq || !faq.parentNode) return;
      var sec = document.createElement('section');
      sec.className = 'section container';
      sec.setAttribute('data-section', 'testimonials');
      sec.innerHTML = '<div class="section-head"><div><span class="eyebrow">TESTIMONIALS</span>' +
        '<h2>آراء العملاء</h2></div></div><div class="grid grid-3" data-cms-list="testimonials"></div>';
      faq.parentNode.insertBefore(sec, faq);
      host = sec.querySelector('[data-cms-list="testimonials"]');
    }
    host.textContent = '';
    rows.sort(function (a, b) { return (a.order || 0) - (b.order || 0); }).forEach(function (t) {
      var card = document.createElement('div');
      card.className = 'card';
      var q = document.createElement('p');
      q.textContent = '«' + t.quote + '»';
      var n = document.createElement('strong');
      n.textContent = t.name || '';
      var r = document.createElement('small');
      r.textContent = t.role || '';
      card.appendChild(q); card.appendChild(n);
      if (t.role) card.appendChild(r);
      host.appendChild(card);
    });
  }

  function apply(data) {
    if (!data) return;
    applySettings(data.settings);
    applyBlocks(data.blocks);
    applySections(data.sections);
    var svc = document.querySelector('[data-cms-list="home_items:services"]');
    if (svc) renderItems(svc, 'services', data.items);
    var ar = document.querySelector('[data-cms-list="home_items:areas"]');
    if (ar) renderItems(ar, 'areas', data.items);
    var how = document.querySelector('[data-cms-list="home_items:how"]');
    if (how) renderItems(how, 'how', data.items);
    var faq = document.querySelector('[data-cms-list="faqs"]');
    if (faq) renderFaqs(faq, data.faqs);
    renderMenus(data.menus);
    renderTestimonials(data.testimonials);
  }

  function load() {
    try {
      fetch(SB.url + '/rest/v1/rpc/public_content', {
        method: 'POST',
        headers: { apikey: SB.key, Authorization: 'Bearer ' + SB.key, 'Content-Type': 'application/json' },
        body: '{}'
      }).then(function (r) { return r.ok ? r.json() : null; })
        .then(function (d) { if (d && d.v) { try { apply(d); } catch (e) {} } })
        .catch(function () {});
    } catch (e) {}
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', load);
  else load();
})();
