/* MEDAD CMS — بيرسم محتوى الموقع من قاعدة البيانات في المتصفح.
   الصفحة بتوصل ثابتة (HTML) للزوار ومحركات البحث، وبعدين القيم
   اللي في الداتابيز بتحل محلها من غير إعادة نشر. لو الداتابيز مش
   متاحة أو الجداول لسه ما اتعملتش، الصفحة تفضل زي ما هي. */
(function () {
  'use strict';
  var SB = { url: 'https://xwkyiuuxccdrnipveoto.supabase.co', key: 'sb_publishable_b48qMm3tM46YQtYTak-Qqw_lghXD_HR' };
  var ALLOW = { P: 1, BR: 1, STRONG: 1, B: 1, EM: 1, I: 1, U: 1, UL: 1, OL: 1, LI: 1, H2: 1, H3: 1, H4: 1, A: 1, BLOCKQUOTE: 1, SPAN: 1, DIV: 1, SMALL: 1, HR: 1, TABLE: 1, THEAD: 1, TBODY: 1, TR: 1, TD: 1, TH: 1,
    /* أيقونات الخدمات جاية من الداتابيز كـ SVG، فلازم تسمح بوسوم الـSVG */
    SVG: 1, PATH: 1, G: 1, CIRCLE: 1, RECT: 1, LINE: 1, POLYLINE: 1, POLYGON: 1, ELLIPSE: 1, TITLE: 1, USE: 1, SYMBOL: 1, DEFS: 1 };

  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function digits(v) { return String(v || '').replace(/\D/g, ''); }

  /* تنظيف أي HTML جاي من الداتابيز قبل عرضه: وسوم مسموحة بس،
     بدون on* ولا style ولا javascript: */
  function clean(html) {
    var box = document.createElement('div');
    box.innerHTML = String(html || '');
    $$('*', box).forEach(function (el) {
      if (!ALLOW[String(el.tagName).toUpperCase()]) {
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
          if (key === 'home.hero.btn1' || key === 'home.services.cta' || key === 'founder.cta_btn') {
            el.setAttribute('href', '/book/');
            el.textContent = 'احجز استشارة';
          } else if (b.kind === 'link') {
            el.setAttribute('href', b.ar);
            if (b.text) el.textContent = b.text;
          } else if (b.kind === 'image') {
            el.setAttribute('src', b.ar);
            if (b.text) el.setAttribute('alt', b.text);
          } else if (el.tagName === 'UL' || el.tagName === 'OL') {
            /* قائمة: كل سطر في القيمة = عنصر li */
            el.textContent = '';
            String(b.ar).split('\n').forEach(function (line) {
              line = line.trim();
              if (!line) return;
              var li = document.createElement('li');
              li.textContent = line;
              el.appendChild(li);
            });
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
      } else if (group === 'areas' && container.hasAttribute('data-cms-chips')) {
        /* الرئيسية بقت تعرض المجالات كـ chips: الاسم والرابط بس، بدون الفقرة الطويلة */
        card = document.createElement('a');
        card.className = 'chip';
        card.setAttribute('href', it.link || '#');
        card.textContent = it.title || '';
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
      /* لينك «التطبيقات» ثابت: الداشبورد بيبني روابط الناف بار من جديد،
         فلازم يتضاف بعد البناء مش في الـHTML بس. */
      if (!nav.querySelector('a[href="/apps/"]')) {
        var appsLink = document.createElement('a');
        appsLink.setAttribute('href', '/apps/');
        appsLink.textContent = '\u0627\u0644\u062a\u0637\u0628\u064a\u0642\u0627\u062a';
        var anchors = [].slice.call(nav.querySelectorAll('a'));
        var afterTools = anchors.filter(function (x) {
          return (x.getAttribute('href') || '').replace(/\/+$/, '') === '/tools';
        })[0];
        if (afterTools) nav.insertBefore(appsLink, afterTools.nextSibling);
        else if (anchors.length > 2) nav.insertBefore(appsLink, anchors[2]);
        else nav.insertBefore(appsLink, keep.length ? keep[0] : null);
      }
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
      /* البحث ثابت في الفوتر: قائمة الفوتر بتتحدث من الداشبورد، واللينك ده مايتشالش معاها */
      if (!foot.querySelector('a[href="/search/"]')) {
        var sLink = document.createElement('a');
        sLink.setAttribute('href', '/search/');
        sLink.textContent = '\u0628\u062d\u062b';
        var firstLink = foot.querySelector('a');
        foot.insertBefore(sLink, firstLink ? firstLink.nextSibling : null);
      }
      icons.forEach(function (a) { foot.appendChild(a); });
    }
  }

  var REVIEW_CAP = 3;

  function renderTestimonials(list, sections) {
    var rows = (list || []).filter(function (t) { return (t.quote || '').trim(); });
    var featured = rows.filter(function (t) { return t.featured; });
    var shown = (featured.length ? featured : rows).slice(0, REVIEW_CAP);
    var host = document.querySelector('[data-cms-list="testimonials"]');
    var sec = document.querySelector('section[data-section="reviews"]') ||
              document.querySelector('section[data-section="testimonials"]');
    var hiddenByAdmin = false;
    (sections || []).forEach(function (s) {
      if ((s.key === 'reviews' || s.key === 'testimonials') && !s.visible) hiddenByAdmin = true;
    });
    if (sec && !hiddenByAdmin) {
      if (shown.length) {
        sec.removeAttribute('hidden');
        sec.style.removeProperty('display');
      } else {
        sec.setAttribute('hidden', '');
        sec.style.display = 'none';
      }
    }
    var countEl = sec ? sec.querySelector('.rev-home-count') : null;
    if (countEl) {
      countEl.textContent = '';
      if (shown.length) {
        var rated = rows.filter(function (t) { return typeof t.rating === 'number' && t.rating > 0; });
        var parts = [];
        if (rated.length) {
          var sum = rated.reduce(function (s, t) { return s + t.rating; }, 0);
          parts.push('متوسط التقييم ' + String(Math.round(sum / rated.length * 10) / 10) + ' من 5');
        }
        parts.push('عدد التقييمات: ' + rows.length);
        countEl.textContent = parts.join(' · ');
      }
    }
    if (!host) return;
    host.textContent = '';
    shown.forEach(function (t) {
      var card = document.createElement('div');
      card.className = 'card';
      var rating = t.rating;
      if (typeof rating === 'number' && rating > 0 && rating <= 5) {
        var p = document.createElement('p');
        p.className = 'rev-home-stars';
        p.setAttribute('style', 'margin:0 0 10px;display:flex;align-items:center;gap:8px;line-height:1');
        p.setAttribute('aria-label', rating + ' من 5');
        var st = document.createElement('span');
        st.setAttribute('aria-hidden', 'true');
        st.setAttribute('style', 'color:#B18A55;letter-spacing:2px;font-size:1rem');
        st.textContent = new Array(rating + 1).join('\u2605') + new Array(6 - rating).join('\u2606');
        var sc = document.createElement('span');
        sc.setAttribute('style', 'font-size:.9rem;color:var(--ink-soft)');
        sc.textContent = rating + ' من 5';
        p.appendChild(st); p.appendChild(sc);
        card.appendChild(p);
      }
      var q = document.createElement('blockquote');
      q.setAttribute('style', 'margin:0 0 10px;line-height:1.9');
      q.textContent = t.quote;
      card.appendChild(q);
      var who = (t.name || '').trim();
      var meta = [(t.role || '').trim(), (t.service || '').trim()].filter(function (x) { return x; }).join(' \u00b7 ');
      if (who || meta) {
        var f = document.createElement('footer');
        if (who) {
          var b = document.createElement('b');
          b.textContent = who;
          f.appendChild(b);
        }
        if (who && meta) {
          var d = document.createElement('span');
          d.setAttribute('style', 'margin:0 .35em;opacity:.6');
          d.textContent = '\u2014';
          f.appendChild(d);
        }
        if (meta) f.appendChild(document.createTextNode(meta));
        card.appendChild(f);
      }
      if (t.id) card.setAttribute('data-rev-id', t.id);
      host.appendChild(card);
    });
    creditSources(host);
  }

  /* المصدر: التقييم اللي جاي من جوجل أو منصة تانية لازم يتكتب مصدره.
     الحقل مش راجع من public_content، فبنجيبه من الجدول مباشرة للكروت المعروضة بس. */
  function creditSources(host) {
    var cards = $$('[data-rev-id]', host);
    if (!cards.length) return;
    var ids = cards.map(function (c) { return c.getAttribute('data-rev-id'); });
    var url = SB.url + '/rest/v1/testimonials?select=id,source_ar&id=in.(' + ids.join(',') + ')';
    try {
      fetch(url, { headers: { apikey: SB.key, Authorization: 'Bearer ' + SB.key } })
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (rows) {
          if (!rows || !rows.length) return;
          var byId = {};
          rows.forEach(function (r) { byId[r.id] = (r.source_ar || '').trim(); });
          cards.forEach(function (card) {
            var src = byId[card.getAttribute('data-rev-id')];
            if (!src) return;
            var f = card.querySelector('footer');
            if (!f) { f = document.createElement('footer'); card.appendChild(f); }
            if (f.textContent.indexOf('المصدر:') !== -1) return;
            f.appendChild(document.createTextNode((f.textContent.trim() ? ' \u00b7 ' : '') + 'المصدر: ' + src));
          });
        })
        .catch(function () {});
    } catch (e) {}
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
    renderTestimonials(data.testimonials, data.sections);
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
