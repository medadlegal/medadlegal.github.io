(function () {
  var SB = { url: 'https://xwkyiuuxccdrnipveoto.supabase.co', key: 'sb_publishable_b48qMm3tM46YQtYTak-Qqw_lghXD_HR' };
  var WA = '201035718878';
  var f = document.getElementById('bk');
  if (!f) return;
  var $ = function (id) { return document.getElementById(id); };
  var dayEl = $('bk-d'), slotEl = $('bk-t'), err = $('bk-err'), go = $('bk-go');
  var busy = false;
  var CONS = 'استشارة قانونية';
  /* مدة الاستشارة بالدقايق — القيمة الوحيدة اللي تتغير في مكان واحد. null = السطر مخفي */
  var DURATION_MIN = null;
  var TYPES = { phone: { label: 'بالتليفون أو واتساب', price: null }, office: { label: 'في المكتب', price: null } };
  /* المواعيد وأنواع الاستشارات بقت من لوحة التحكم؛ دي قيم احتياطية لو الداتابيز مش متاحة */
  var HOURS = null, BLOCKED = {};
  function loadSchedule() {
    try {
      fetch(SB.url + '/rest/v1/rpc/public_content', {
        method: 'POST',
        headers: { apikey: SB.key, Authorization: 'Bearer ' + SB.key, 'Content-Type': 'application/json' },
        body: '{}'
      }).then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
        if (!d) return;
        if (d.consult_types && d.consult_types.length) {
          TYPES = {};
          d.consult_types.forEach(function (t) { TYPES[t.id] = { label: t.label, price: t.price }; });
          renderTypes();
          refreshPrice();
          if (confRefresh) confRefresh();
        }
        if (d.hours && d.hours.length) HOURS = d.hours;
        if (d.blocked_days) d.blocked_days.forEach(function (x) { BLOCKED[String(x).slice(0, 10)] = 1; });
      }).catch(function () {});
    } catch (e) {}
  }
  loadSchedule();
  var cw = $('bk-cw'), cEl = $('bk-c'), priceEl = $('bk-price');
  /* السعر في اسم الاختيار وفي السطر اللي تحته بياخدوا من نفس القيمة (TYPES[x].price) */
  function fmtPrice(n) {
    if (n === null || n === undefined || n === '') return '';
    var v = Number(n);
    if (!isFinite(v) || v === 0) return '';
    return (Math.round(v * 100) / 100).toString().replace(/\.00$/, '') + ' جنيه';
  }
  function typeText(t) {
    if (!t) return '';
    return (t.price === null || t.price === undefined || t.price === '') ? t.label : t.label + ' — ' + fmtPrice(t.price);
  }
  function renderTypes() {
    var opts = '<option value="">اختر نوع الاستشارة</option>';
    Object.keys(TYPES).forEach(function (k) { opts += '<option value="' + k + '">' + typeText(TYPES[k]) + '</option>'; });
    cEl.innerHTML = opts;
  }
  renderTypes();
  function refreshPrice() {
    var isCons = f.s.value === CONS;
    cw.hidden = !isCons;
    var txt = '';
    if (isCons && TYPES[cEl.value]) { var pp = fmtPrice(TYPES[cEl.value].price); txt = pp ? ('سعر الاستشارة ' + TYPES[cEl.value].label + ': ' + pp) : ''; }
    else if (f.s.value && !isCons) txt = 'الأتعاب حسب الحالة';
    priceEl.textContent = txt; priceEl.hidden = !txt;
  }
  f.s.addEventListener('change', refreshPrice);
  cEl.addEventListener('change', refreshPrice);

  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function iso(d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  var today = new Date(), max = new Date(); max.setDate(max.getDate() + 60);
  dayEl.min = iso(today); dayEl.max = iso(max);

  // ساعات العمل المنشورة في صفحة التواصل: السبت-الخميس 10-18، الجمعة 17-22 (TODO: يؤكدها المكتب)
  function slotsFor(dateStr) {
    var d = new Date(dateStr + 'T12:00:00');
    if (isNaN(d)) return [];
    if (BLOCKED[dateStr]) return [];
    var from, to;
    if (HOURS) {
      var day = HOURS.filter(function (h) { return Number(h.weekday) === d.getDay(); })
        .sort(function (a, b) { return String(a.from).localeCompare(String(b.from)); });
      if (!day.length) return [];
      from = parseInt(String(day[0].from).slice(0, 2), 10);
      to = parseInt(String(day[0].to).slice(0, 2), 10);
    } else {
      from = d.getDay() === 5 ? 17 : 10;
      to = d.getDay() === 5 ? 22 : 18;
    }
    var out = [];
    for (var h = from; h < to; h++) out.push(pad(h) + ':00');
    return out;
  }
  function label(t) {
    var h = parseInt(t, 10), s = h >= 12 ? 'م' : 'ص', h12 = h % 12 === 0 ? 12 : h % 12;
    return h12 + ':00 ' + s;
  }
  dayEl.addEventListener('change', function () {
    var s = slotsFor(dayEl.value);
    slotEl.innerHTML = '';
    var o = document.createElement('option'); o.value = ''; o.textContent = s.length ? 'اختر الساعة' : 'اختر اليوم أولًا'; slotEl.appendChild(o);
    s.forEach(function (t) { var x = document.createElement('option'); x.value = t; x.textContent = label(t); slotEl.appendChild(x); });
    slotEl.disabled = !s.length;
  });

  function latin(s) {
    return String(s).replace(/[\u0660-\u0669]/g, function (c) { return c.charCodeAt(0) - 0x660; })
                    .replace(/[\u06F0-\u06F9]/g, function (c) { return c.charCodeAt(0) - 0x6F0; });
  }
  var AR_D = ['الأحد', 'الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت'];
  var AR_M = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];
  var confRefresh = null;
  function arDate(s) {
    var d = new Date(String(s) + 'T12:00:00');
    if (isNaN(d)) return String(s);
    return AR_D[d.getDay()] + ' ' + d.getDate() + ' ' + AR_M[d.getMonth()] + ' ' + d.getFullYear();
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function show(msg) { err.textContent = msg; err.style.display = msg ? 'block' : 'none'; }
  var MSG = {
    phone: 'رقم الموبايل غير صحيح. اكتب رقمًا مصريًا مثل 01012345678.',
    name: 'اكتب الاسم (حرفان على الأقل).',
    service: 'اختر نوع الخدمة.',
    day: 'اختر يومًا من اليوم وحتى 60 يومًا قادمة.',
    slot: 'اختر الساعة.',
    notes: 'الملاحظات طويلة (الحد الأقصى 500 حرف).',
    duplicate: 'استلمنا طلبًا بنفس الرقم منذ دقائق. انتظر 10 دقائق أو تواصل معنا على واتساب.'
  };
  function waLink(v, svc) {
    var t = 'السلام عليكم، أرغب في حجز استشارة عبر مِداد للمحاماة:\n' +
      'الاسم: ' + v.n + '\nالموبايل: ' + v.p + '\nالخدمة: ' + svc + (TYPES[f.c.value] && v.s === CONS && fmtPrice(TYPES[f.c.value].price) ? ' (' + fmtPrice(TYPES[f.c.value].price) + ')' : '') + '\nاليوم: ' + v.d + '\nالساعة: ' + label(v.t) +
      (v.m ? '\nملاحظات: ' + v.m : '');
    return 'https://wa.me/' + WA + '?text=' + encodeURIComponent(t);
  }

  f.addEventListener('submit', function (e) {
    e.preventDefault();
    if (busy) return;
    var v = {
      n: f.n.value.trim(), p: latin(f.p.value).replace(/[^0-9+]/g, ''), s: f.s.value,
      d: f.d.value, t: f.t.value, m: f.m.value.trim(), w: f.website.value
    };
    var digits = v.p.replace(/^\+?(0020|20)/, '0').replace(/\D/g, '');
    if (v.n.length < 2) return show(MSG.name);
    if (!/^01[0125][0-9]{8}$/.test(digits)) return show(MSG.phone);
    if (!v.s) return show(MSG.service);
    var ct = f.c.value;
    if (v.s === CONS && !TYPES[ct]) return show('اختر نوع الاستشارة: بالتليفون أو في المكتب.');
    var svcFull = v.s === CONS ? CONS + ' - ' + TYPES[ct].label : v.s;
    if (!v.d) return show(MSG.day);
    if (!v.t) return show(MSG.slot);
    if (v.m.length > 500) return show(MSG.notes);
    v.p = digits;
    show('');
    busy = true; go.disabled = true; go.textContent = 'جارٍ الإرسال...';
    var ctl = new AbortController(), to = setTimeout(function () { ctl.abort(); }, 15000);
    fetch(SB.url + '/rest/v1/rpc/submit_booking', {
      method: 'POST', signal: ctl.signal,
      headers: { apikey: SB.key, Authorization: 'Bearer ' + SB.key, 'Content-Type': 'application/json' },
      body: JSON.stringify({ p_name: v.n, p_phone: v.p, p_service: svcFull, p_day: v.d, p_slot: v.t, p_notes: v.m || null, p_hp: v.w })
    }).then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
      .then(function (res) {
        if (res.ok && res.j && res.j.ok) {
          f.style.display = 'none';
          var rows = $('bk-req-rows');
          if (rows) rows.innerHTML =
            '<div><dt>نوع الاستشارة</dt><dd>' + esc(svcFull) + '</dd></div>' +
            '<div><dt>اليوم المطلوب</dt><dd>' + esc(arDate(v.d)) + '</dd></div>' +
            '<div><dt>الساعة</dt><dd>' + esc(label(v.t)) + '</dd></div>';
          $('bk-wa').href = waLink(v, svcFull);
          var ok = $('bk-ok'); ok.style.display = 'block'; ok.focus();
        } else if (res.j && res.j.error && MSG[res.j.error]) {
          show(MSG[res.j.error]);
        } else {
          throw new Error('x');
        }
      })
      .catch(function () {
        show('تعذّر إرسال الطلب الآن. يمكنك إرسال التفاصيل مباشرة على واتساب.');
        var a = $('bk-fallback');
        if (!a) {
          a = document.createElement('a'); a.id = 'bk-fallback'; a.target = '_blank'; a.rel = 'noopener';
          a.textContent = 'أرسل التفاصيل على واتساب'; a.style.cssText = 'display:inline-flex;align-items:center;min-height:44px;color:var(--gold-text)';
          err.parentNode.insertBefore(a, go);
        }
        a.href = waLink(v, svcFull);
      })
      .then(function () { clearTimeout(to); busy = false; go.disabled = false; go.textContent = 'أرسل طلب الحجز'; });
  });

  /* لينك تأكيد الموعد اللي المكتب بيبعته للعميل:
     /book/?c=1&d=2026-12-12&t=13:00&k=office  (k = office أو phone) */
  (function () {
    var q = new URLSearchParams(location.search);
    if (q.get('c') !== '1' || !q.get('d') || !q.get('t')) return;
    var k = q.get('k') === 'phone' ? 'phone' : 'office';
    /* أنواع الاستشارات بقت من لوحة التحكم ومعرّفاتها UUID، فاللينك بيفضل بيستخدم
       office / phone ونطابق النوع بالاسم: أول حاجة المعرّف القديم، وبعده الكلمة في العنوان */
    function typeByKind(kind) {
      if (TYPES[kind]) return TYPES[kind];
      var re = kind === 'phone' ? /تليفون|هاتف|واتس/ : /مكتب/;
      var keys = Object.keys(TYPES);
      for (var i = 0; i < keys.length; i++) {
        var t = TYPES[keys[i]];
        if (t && re.test(t.label || '')) return t;
      }
      return null;
    }
    function paint() {
      var t = typeByKind(k);
      if (!t) return;
      var line = 'استشارة قانونية — ' + t.label;
      $('bk-conf-kind').textContent = line;
      $('bk-conf-type').textContent = line;
      $('bk-conf-total').textContent = fmtPrice(t.price) || '';
      var dur = $('bk-conf-dur'), durRow = $('bk-conf-dur-row');
      if (dur && durRow) {
        if (DURATION_MIN) { dur.textContent = DURATION_MIN + ' دقيقة'; durRow.hidden = false; }
        else { dur.textContent = ''; durRow.hidden = true; }
      }
    }
    $('bk-conf-day').textContent = arDate(q.get('d'));
    $('bk-conf-time').textContent = label(q.get('t'));
    paint();
    confRefresh = paint;
    f.style.display = 'none';
    $('bk-req').hidden = true;
    $('bk-conf').hidden = false;
    var ok = $('bk-ok'); ok.style.display = 'block';
  })();

  document.addEventListener('click', function (e) {
    var t = e.target;
    var b = t.closest ? t.closest('.mpay-btn') : null;
    if (b) {
      var w = b.closest('.mpay');
      var open = w.classList.toggle('is-open');
      b.setAttribute('aria-expanded', open ? 'true' : 'false');
      return;
    }
    var c = t.closest ? t.closest('.mpay-copy') : null;
    if (c) {
      var done = function () { c.textContent = 'تم النسخ'; setTimeout(function () { c.textContent = 'نسخ الرقم'; }, 1600); };
      var num = c.getAttribute('data-copy') || '';
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(num).then(done, done);
      else done();
    }
  });
})();
