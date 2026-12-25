/* MEDAD SEO — بيكتب عنوان الصفحة ووصفها من جدول page_seo، للصفحات المفعّلة بس.
   لو الجدول مش متاح أو الصفحة مش مفعّلة، العنوان والوصف بيفضلوا زي ما هما في الصفحة. */
(function () {
  'use strict';
  var SB = { url: 'https://xwkyiuuxccdrnipveoto.supabase.co', key: 'sb_publishable_b48qMm3tM46YQtYTak-Qqw_lghXD_HR' };
  var key = location.pathname.replace(/index\.html$/, '').replace(/^\/+|\/+$/g, '');
  if (!key) key = 'home';
  var en = ((document.documentElement.lang || 'ar').slice(0, 2) === 'en');
  function meta(name, prop) {
    var sel = prop ? 'meta[property="' + name + '"]' : 'meta[name="' + name + '"]';
    var el = document.head.querySelector(sel);
    if (!el) {
      el = document.createElement('meta');
      if (prop) el.setAttribute('property', name); else el.setAttribute('name', name);
      document.head.appendChild(el);
    }
    return el;
  }
  fetch(SB.url + '/rest/v1/page_seo?page=eq.' + encodeURIComponent(key) + '&enabled=eq.true&select=*',
    { headers: { apikey: SB.key, Authorization: 'Bearer ' + SB.key } })
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (rows) {
      if (!Array.isArray(rows) || !rows.length) return;
      var r = rows[0];
      var t = en ? (r.title_en || r.title_ar) : r.title_ar;
      var d = en ? (r.description_en || r.description_ar) : r.description_ar;
      if (t) {
        document.title = t;
        meta('og:title', true).setAttribute('content', t);
        meta('twitter:title', false).setAttribute('content', t);
      }
      if (d) {
        meta('description', false).setAttribute('content', d);
        meta('og:description', true).setAttribute('content', d);
        meta('twitter:description', false).setAttribute('content', d);
      }
    }).catch(function () {});
})();
