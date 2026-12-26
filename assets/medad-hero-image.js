/* صورة الهيرو القابلة للتعديل من لوحة التحكم.
   بيقرأ الإعداد المحفوظ في site_settings (المفتاح hero_bg) ويطبّقه على .lx-hero:
   الصورة، والتكبير، ونقطة الارتكاز. لو مفيش إعداد أو الإعداد مقفول، مفيش أي
   تغيير — CSS الافتراضي بيفضل شغال زي ما هو، والصفحة ما بتتأثرش.
   الطبقات التانية (الجلو، السكريم، الفينييت) بتفضل من الـCSS زي ما هي؛
   بنستبدل طبقة الصورة بس. */
(function () {
  'use strict';
  var SB = 'https://xwkyiuuxccdrnipveoto.supabase.co';
  var KEY = 'sb_publishable_b48qMm3tM46YQtYTak-Qqw_lghXD_HR';
  var cfg = null, hero = null, nat = { w: 0, h: 0 }, srcLoaded = '', raf = 0, lastW = 0;

  /* تقسيم قيمة CSS متعددة الطبقات على الفواصل العليا فقط (الفاصلة جوه الأقواس بتخص الدالة) */
  function splitLayers(v) {
    var out = [], depth = 0, cur = '';
    for (var i = 0; i < v.length; i++) {
      var c = v[i];
      if (c === '(') depth++;
      else if (c === ')') depth--;
      if (c === ',' && depth === 0) { out.push(cur.trim()); cur = ''; }
      else cur += c;
    }
    if (cur.trim()) out.push(cur.trim());
    return out;
  }

  function isMobile() {
    return !!(window.matchMedia && window.matchMedia('(max-width:980px)').matches);
  }
  function pickSrc() {
    var mobile = isMobile();
    if (cfg.grade !== false) return mobile && cfg.grade_mobile_url ? cfg.grade_mobile_url : (cfg.grade_url || cfg.url);
    return mobile && cfg.mobile_url ? cfg.mobile_url : cfg.url;
  }

  function apply() {
    if (!cfg || cfg.on !== true || !hero || !nat.w) return;
    var src = pickSrc();
    if (!src) return;
    if (src !== srcLoaded) return;          /* الصورة الجديدة لسه بتتحمّل */
    var w = hero.clientWidth, h = hero.clientHeight;
    if (!w || !h) return;
    var cs = getComputedStyle(hero);
    var layers = splitLayers(cs.backgroundImage || '');
    if (!layers.length) return;
    layers[layers.length - 1] = 'url("' + src + '")';
    var zoom = Math.max(1, Math.min(3, Number(cfg.zoom) || 1));
    var scale = Math.max(w / nat.w, h / nat.h) * zoom;
    var sizes = [], poss = [];
    for (var i = 0; i < layers.length - 1; i++) { sizes.push('auto'); poss.push('center'); }
    sizes.push((nat.w * scale).toFixed(1) + 'px ' + (nat.h * scale).toFixed(1) + 'px');
    poss.push((Number(cfg.fx) || 0) + '% ' + (Number(cfg.fy) || 0) + '%');
    hero.style.setProperty('background-image', layers.join(','), 'important');
    hero.style.setProperty('background-size', sizes.join(','), 'important');
    hero.style.setProperty('background-position', poss.join(','), 'important');
    hero.style.setProperty('background-repeat', 'no-repeat', 'important');
    lastW = w;
  }

  function loadImage(src, done) {
    if (src === srcLoaded && nat.w) { done(); return; }
    var img = new Image();
    img.onload = function () {
      nat.w = img.naturalWidth || img.width;
      nat.h = img.naturalHeight || img.height;
      srcLoaded = src;
      done();
    };
    img.onerror = function () { srcLoaded = ''; };
    img.src = src;
  }

  function boot(raw) {
    try { cfg = typeof raw === 'string' ? JSON.parse(raw) : raw; } catch (e) { cfg = null; }
    if (!cfg || cfg.on !== true) return;
    hero = document.querySelector('.lx-hero');
    if (!hero) return;
    var src = pickSrc();
    if (!src) return;
    loadImage(src, apply);
  }

  function schedule() {
    if (raf) return;
    raf = requestAnimationFrame(function () {
      raf = 0;
      if (!hero || !cfg) return;
      if (pickSrc() !== srcLoaded) { loadImage(pickSrc(), apply); return; }
      if (hero.clientWidth !== lastW) apply();
    });
  }

  window.addEventListener('resize', schedule, { passive: true });
  window.addEventListener('orientationchange', schedule, { passive: true });

  /* الإعداد بيتقرأ مرة واحدة عند التحميل، من غير ما يعطّل الصفحة */
  var url = SB + '/rest/v1/site_settings?select=value_ar&key=eq.hero_bg';
  if (window.fetch) {
    fetch(url, { headers: { apikey: KEY, Authorization: 'Bearer ' + KEY }, cache: 'no-store' })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (rows) { if (rows && rows[0]) boot(rows[0].value_ar); })
      .catch(function () { /* مفيش إعداد — نسيب الـCSS زي ما هو */ });
  }
})();
