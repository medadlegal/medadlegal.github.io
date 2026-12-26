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
  /* روابط القوائم جاية من لوحة التحكم بمسارات نسبية زي "legal/"، ومن صفحة
     زي /book/ كانت بتتحول لـ /book/legal/ وتعمل 404. نحوّلها دايمًا لمسار
     من جذر الموقع. */
  function rootHref(u) {
    u = String(u == null ? '' : u).trim();
    if (!u) return '/';
    if (/^(?:[a-z][a-z0-9+.-]*:|\/\/|#|\?)/i.test(u)) return u;
    return '/' + u.replace(/^\.?\/*/, '');
  }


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
    /* ألوان الهوية بقت في مكان واحد: assets/medad-brand.css.
       مفيش override للعنابي/الفحمي/الذهبي من محتوى الداشبورد هنا،
       عشان القيمة القديمة ما ترجعش تظهر أول ما حد يفتح الصفحة. */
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
        a.setAttribute('href', rootHref(m.url));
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
      var seenFoot = {};
      menus.footer.slice().sort(function (a, b) { return (a.order || 0) - (b.order || 0); }).forEach(function (m) {
        var href = rootHref(m.url);
        var key = String(href || '').replace(/\/+$/, '');
        var label = String(m.label || '').trim();
        if (label === '\u0625\u0634\u0639\u0627\u0631 \u0642\u0627\u0646\u0648\u0646\u064a') return; /* التسمية القديمة اتشالت */
        if (!key || seenFoot[key]) return;   /* نفس الوجهة مرتين في الفوتر: مرة واحدة بس */
        seenFoot[key] = 1;
        var a = document.createElement('a');
        a.setAttribute('href', href);
        a.textContent = label;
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
    gateLibraryLink();
    setTimeout(gateLibraryLink, 900);
    setTimeout(gateLibraryLink, 2400);
  }

  /* مكتبة الملفات: لينك الفوتر بيظهر بس لو فيه ملف PDF منشور فعلًا.
     القاعدة عرضية بالكامل: مفيش تعديل بيانات، وأول ما ينشر ملف بيرجع يظهر لوحده. */
  function gateLibraryLink() {
    /* كل لينكات المكتبة، مش الفوتر بس: صفحة /library/ فاضية فعلاً (مفيش ملف
       منشور في الداتابيز)، فمينفعش القائمة تعد بواحد. أول ما ينشر ملف
       اللينكات ترجع لوحدها. */
    var links = $$('a[href]').filter(function (a) {
      var h = String(a.getAttribute('href') || '').replace(/\/+$/, '');
      return h === '/library' || h === 'library' || /\/library$/.test(h);
    });
    if (!links.length) return;
    fetch(SB.url + '/rest/v1/library_files?select=id&published=eq.true&limit=1', {
      headers: { apikey: SB.key, Authorization: 'Bearer ' + SB.key }
    }).then(function (r) { return r.ok ? r.json() : null; }).then(function (rows) {
      if (!rows) return;                       /* لو الداتابيز ما ردتش، اللينك يفضل زي ما هو */
      var hasFiles = rows.length > 0;
      links.forEach(function (a) {
        if (hasFiles) { a.removeAttribute('hidden'); a.style.removeProperty('display'); }
        else { a.setAttribute('hidden', ''); a.style.display = 'none'; }
      });
    }).catch(function () {});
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

  /* روابط التواصل الاجتماعي: الداشبورد بيكتبها في جدول contact_links،
     والموقع ما كانش بيقرا الجدول ده خالص — فالروابط كانت بتتحفظ وما تظهرش.
     بنقراها هنا وبنضيفها في الفوتر بنفس شكل أيقونات الفوتر التانية. */
  var SOCIAL_ICONS = {
    facebook: 'M24 12.07C24 5.44 18.63.07 12 .07S0 5.44 0 12.07c0 5.99 4.39 10.95 10.13 11.85v-8.38H7.08v-3.47h3.05V9.43c0-3.01 1.79-4.67 4.53-4.67 1.31 0 2.69.24 2.69.24v2.95h-1.51c-1.49 0-1.96.93-1.96 1.87v2.25h3.33l-.53 3.47h-2.8v8.38C19.61 23.02 24 18.06 24 12.07z',
    linkedin: 'M20.45 20.45h-3.55v-5.57c0-1.33-.03-3.04-1.85-3.04-1.85 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28zM5.34 7.43a2.06 2.06 0 1 1 0-4.13 2.06 2.06 0 0 1 0 4.13zm1.78 13.02H3.56V9h3.56v11.45zM22.22 0H1.77C.79 0 0 .77 0 1.73v20.54C0 23.23.79 24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.73V1.73C24 .77 23.2 0 22.22 0z',
    youtube: 'M23 12s0-3.8-.5-5.6c-.3-1-1.1-1.8-2.1-2C18.7 3.9 12 3.9 12 3.9s-6.7 0-8.4.5c-1 .3-1.8 1-2.1 2C1 8.2 1 12 1 12s0 3.8.5 5.6c.3 1 1.1 1.8 2.1 2 1.7.5 8.4.5 8.4.5s6.7 0 8.4-.5c1-.3 1.8-1 2.1-2 .5-1.7.5-5.6.5-5.6zM9.8 15.6V8.4l6.1 3.6-6.1 3.6z',
    tiktok: 'M12.53.02c1.31-.02 2.61-.01 3.91-.02.08 1.53.63 3.09 1.75 4.17 1.12 1.11 2.7 1.62 4.24 1.79v4.03c-1.44-.05-2.89-.35-4.2-.97-.57-.26-1.1-.59-1.62-.93-.01 2.92.01 5.84-.02 8.75-.08 1.4-.54 2.79-1.35 3.94-1.31 1.92-3.58 3.17-5.91 3.21-1.43.08-2.86-.31-4.08-1.03-2.02-1.19-3.44-3.37-3.65-5.71-.02-.5-.03-1-.01-1.49.18-1.9 1.12-3.72 2.58-4.96 1.66-1.44 3.98-2.13 6.15-1.72.02 1.48-.04 2.96-.04 4.44-.99-.32-2.15-.23-3.02.37-.63.41-1.11 1.04-1.36 1.75-.21.51-.15 1.07-.14 1.61.24 1.64 1.82 3.02 3.5 2.87 1.12-.01 2.19-.66 2.77-1.61.19-.33.4-.67.41-1.06.1-1.79.06-3.57.07-5.36.01-4.03-.01-8.05.02-12.07z',
    instagram: 'M12 0C8.74 0 8.33.02 7.05.07 5.78.13 4.9.33 4.14.63c-.79.31-1.46.72-2.13 1.38S.94 3.35.63 4.14C.33 4.9.13 5.78.07 7.05.02 8.33 0 8.74 0 12s.02 3.67.07 4.95c.06 1.28.26 2.15.56 2.91.31.79.72 1.46 1.38 2.13s1.34 1.08 2.13 1.38c.76.3 1.64.5 2.91.56C8.33 23.99 8.74 24 12 24s3.67-.02 4.95-.07c1.28-.06 2.15-.26 2.91-.56.79-.31 1.46-.72 2.13-1.38s1.08-1.34 1.38-2.13c.3-.76.5-1.64.56-2.91.06-1.28.07-1.69.07-4.95s-.02-3.67-.07-4.95c-.06-1.28-.26-2.15-.56-2.91-.31-.79-.72-1.46-1.38-2.13S20.65.94 19.86.63c-.76-.3-1.64-.5-2.91-.56C15.67.02 15.26 0 12 0zm0 2.16c3.2 0 3.58.02 4.85.07 1.17.05 1.8.25 2.23.42.56.22.96.48 1.38.9.42.42.68.82.9 1.38.16.42.36 1.06.41 2.23.06 1.27.07 1.65.07 4.85s-.02 3.58-.07 4.85c-.06 1.17-.25 1.8-.42 2.23-.22.56-.48.96-.9 1.38-.42.42-.82.68-1.38.9-.42.16-1.07.36-2.24.41-1.27.06-1.65.07-4.86.07s-3.59-.02-4.86-.07c-1.17-.06-1.82-.26-2.24-.42-.57-.22-.96-.48-1.38-.9-.42-.42-.69-.82-.9-1.38-.17-.42-.36-1.07-.42-2.24-.05-1.26-.06-1.65-.06-4.84s.02-3.59.06-4.86c.06-1.17.26-1.81.42-2.23.21-.57.48-.96.9-1.38.42-.42.81-.69 1.38-.9.42-.17 1.05-.36 2.22-.42 1.28-.05 1.65-.06 4.86-.06zm0 3.68a6.16 6.16 0 1 0 0 12.32 6.16 6.16 0 0 0 0-12.32zM12 16a4 4 0 1 1 0-8 4 4 0 0 1 0 8zm7.85-10.41a1.44 1.44 0 1 1-2.88 0 1.44 1.44 0 0 1 2.88 0z',
    x: 'M18.9 1.15h3.68l-8.04 9.19L24 22.85h-7.41l-5.8-7.58-6.64 7.58H.47l8.6-9.83L0 1.15h7.59l5.24 6.93zM17.61 20.64h2.04L6.49 3.24H4.3z',
    telegram: 'M11.94 0A12 12 0 0 0 0 12a12 12 0 0 0 12 12 12 12 0 0 0 12-12A12 12 0 0 0 12 0zm4.96 7.22c.1 0 .32.02.47.14a.5.5 0 0 1 .17.33c.02.09.04.3.02.47-.18 1.9-.96 6.5-1.36 8.63-.17.9-.5 1.2-.82 1.23-.7.06-1.23-.46-1.9-.9-1.06-.7-1.65-1.13-2.68-1.8-1.19-.78-.42-1.21.26-1.91.17-.18 3.25-2.98 3.31-3.23 0-.03.01-.15-.06-.21-.07-.06-.17-.04-.25-.02-.1.02-1.79 1.14-5.06 3.35-.48.33-.91.49-1.3.48-.43-.01-1.25-.24-1.87-.44-.75-.25-1.35-.37-1.3-.79.03-.22.33-.44.9-.66 3.5-1.53 5.83-2.53 7-3.02 3.33-1.39 4.03-1.63 4.48-1.64z'
  };

  function normUrl(u) {
    return String(u || '').trim().replace(/^https?:\/\//i, '').replace(/^www\./i, '').replace(/\/+$/, '').toLowerCase();
  }

  /* كل رابط اجتماعي منشور في اللوحة يظهر في الفوتر مرة واحدة بس،
     وما نكررش اللي موجود بالفعل في الفوتر (زي يوتيوب وواتساب في الرئيسية). */
  function renderSocialLinks() {
    var host = document.querySelector('.foot-links');
    if (!host) return;
    var url = SB.url + '/rest/v1/contact_links?select=id,label_ar,label_en,url,kind,sort_order&published=eq.true&order=sort_order';
    fetch(url, { headers: { apikey: SB.key, Authorization: 'Bearer ' + SB.key } })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (rows) {
        if (!rows || !rows.length) return;
        var seen = {};
        $$('footer a').forEach(function (a) { seen[normUrl(a.getAttribute('href'))] = 1; });
        rows.forEach(function (l) {
          var kind = String(l.kind || '').toLowerCase();
          var path = SOCIAL_ICONS[kind] || (kind === 'twitter' ? SOCIAL_ICONS.x : '');
          var href = String(l.url || '').trim();
          /* واتساب والإيميل والهاتف لهم أماكنهم في الفوتر والموقع بالفعل */
          if (!path || !/^https?:\/\//i.test(href)) return;
          if (seen[normUrl(href)] || host.querySelector('[data-social="' + kind + '"]')) return;
          var label = String(l.label_ar || l.label_en || kind).trim();
          var a = document.createElement('a');
          a.setAttribute('data-social', kind);
          a.setAttribute('href', href);
          a.setAttribute('target', '_blank');
          a.setAttribute('rel', 'noopener');
          a.setAttribute('aria-label', label);
          a.setAttribute('title', label);
          a.setAttribute('style', 'display:inline-flex;align-items:center');
          a.innerHTML = '<svg aria-hidden="true" fill="currentColor" height="14" width="14" viewBox="0 0 24 24" style="vertical-align:-2px;margin-inline-end:5px;flex:none"><path d="' + path + '"></path></svg>';
          a.appendChild(document.createTextNode(label));
          host.appendChild(a);
          seen[normUrl(href)] = 1;
        });
      })
      .catch(function () {});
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
    renderSocialLinks();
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
