/* نموذج طلب استشارة: يرفع المرفقات على bucket خاص، يحفظ الطلب عبر RPC، ويفتح واتساب بملخص. */
(function () {
  var SB = { url: 'https://xwkyiuuxccdrnipveoto.supabase.co', key: 'sb_publishable_b48qMm3tM46YQtYTak-Qqw_lghXD_HR' };
  var WA = '201035718878';
  var BUCKET = 'consult-uploads';
  var MAX_FILES = 5, MAX_SIZE = 10 * 1024 * 1024;
  var f = document.getElementById('crq');
  if (!f) return;
  var $ = function (id) { return document.getElementById(id); };
  var errBox = $('crq-err'), go = $('crq-go'), fileEl = $('crq-f'), listEl = $('crq-fl'), done = $('crq-done');
  var busy = false;

  function say(msg) {
    if (!errBox) return;
    errBox.textContent = msg || '';
    if (msg) errBox.setAttribute('data-show', 'true'); else errBox.removeAttribute('data-show');
  }
  function bad(el, msg) {
    if (el) { el.setAttribute('aria-invalid', 'true'); try { el.focus(); } catch (e) {} }
    say(msg);
    return false;
  }
  function clear(el) { if (el) el.removeAttribute('aria-invalid'); }
  function picked() { return fileEl && fileEl.files ? Array.prototype.slice.call(fileEl.files) : []; }
  function sizeText(n) {
    if (n < 1024) return n + ' بايت';
    if (n < 1048576) return (Math.round(n / 1024)) + ' ك.ب';
    return (Math.round(n / 1048576 * 10) / 10) + ' م.ب';
  }
  function renderList() {
    var fs = picked();
    if (!listEl) return;
    listEl.innerHTML = '';
    fs.forEach(function (file) {
      var d = document.createElement('div');
      d.innerHTML = '<b>' + file.name.replace(/[<>&]/g, '') + '</b> — ' + sizeText(file.size);
      listEl.appendChild(d);
    });
    if (fs.length > MAX_FILES) say('الحد الأقصى ٥ ملفات.');
    else if (fs.length) say('');
  }
  if (fileEl) fileEl.addEventListener('change', renderList);

  function ext(name, type) {
    var m = /\.([a-z0-9]{2,5})$/i.exec(name || '');
    if (m) return m[1].toLowerCase();
    if (type === 'application/pdf') return 'pdf';
    if (type === 'image/png') return 'png';
    if (type === 'image/webp') return 'webp';
    if (type === 'image/heic') return 'heic';
    return 'jpg';
  }
  function rand() {
    var a = new Uint8Array(6);
    (window.crypto || window.msCrypto).getRandomValues(a);
    return Array.prototype.map.call(a, function (x) { return ('0' + x.toString(16)).slice(-2); }).join('');
  }
  function upload(file) {
    var path = 'inbox/' + Date.now() + '-' + rand() + '.' + ext(file.name, file.type);
    return fetch(SB.url + '/storage/v1/object/' + BUCKET + '/' + path, {
      method: 'POST',
      headers: {
        apikey: SB.key,
        Authorization: 'Bearer ' + SB.key,
        'Content-Type': file.type || 'application/octet-stream',
        'x-upsert': 'false'
      },
      body: file
    }).then(function (r) {
      if (!r.ok) throw new Error('upload ' + r.status);
      return { path: path, name: file.name, size: file.size, type: file.type || '' };
    });
  }
  function summary(d) {
    var lines = ['السلام عليكم،', 'طلب استشارة من الموقع.', '', 'الاسم: ' + d.name];
    if (d.location) lines.push('المكان: ' + d.location);
    lines.push('نوع الموضوع: ' + d.topic);
    lines.push('طريقة التواصل المفضلة: ' + d.pref);
    if (d.files.length) lines.push('مرفقات: ' + d.files.length + ' ملف (محفوظة عند المكتب)');
    lines.push('', 'التفاصيل:', d.details);
    if (d.id) lines.push('', 'رقم الطلب: ' + String(d.id).slice(0, 8));
    return 'https://wa.me/' + WA + '?text=' + encodeURIComponent(lines.join('\n'));
  }

  f.addEventListener('submit', function (e) {
    e.preventDefault();
    if (busy) return;
    say('');
    ['crq-n', 'crq-p', 'crq-l', 'crq-k', 'crq-d', 'crq-ok'].forEach(function (id) { clear($(id)); });

    var name = ($('crq-n').value || '').trim();
    var phone = ($('crq-p').value || '').trim();
    var loc = ($('crq-l').value || '').trim();
    var topic = ($('crq-k').value || '').trim();
    var details = ($('crq-d').value || '').trim();
    var pref = ($('crq-c').value || '').trim();
    var ok = $('crq-ok').checked;
    var hp = $('crq-hp') ? $('crq-hp').value : '';
    var fs = picked();

    if (name.length < 2) return bad($('crq-n'), 'اكتب اسمك (حرفين على الأقل).');
    if (!/^01[0125][0-9]{8}$/.test(phone.replace(/[^0-9]/g, '').replace(/^(0020|20)/, '0'))) return bad($('crq-p'), 'اكتب رقم موبايل مصري صحيح، مثال 01012345678.');
    if (loc.length < 2) return bad($('crq-l'), 'اكتب المحافظة أو المدينة.');
    if (!topic) return bad($('crq-k'), 'اختر نوع الموضوع.');
    if (details.length < 10) return bad($('crq-d'), 'اكتب تفاصيل مختصرة (١٠ حروف على الأقل).');
    if (!ok) return bad($('crq-ok'), 'لازم توافق على حفظ بياناتك عند المكتب عشان نقدر نتابع طلبك.');
    if (fs.length > MAX_FILES) return bad(fileEl, 'الحد الأقصى ٥ ملفات.');
    for (var i = 0; i < fs.length; i++) {
      var t = fs[i].type || '';
      if (!/^image\//.test(t) && t !== 'application/pdf') return bad(fileEl, 'الملف «' + fs[i].name + '» مش صورة ولا PDF.');
      if (fs[i].size > MAX_SIZE) return bad(fileEl, 'الملف «' + fs[i].name + '» أكبر من ١٠ ميجابايت.');
    }

    busy = true;
    if (go) { go.disabled = true; go.textContent = 'جاري الإرسال…'; }
    var win = null;
    try { win = window.open('', '_blank'); } catch (e) {}

    var uploaded = [];
    var chain = Promise.resolve();
    fs.forEach(function (file) {
      chain = chain.then(function () { return upload(file).then(function (m) { uploaded.push(m); }); });
    });

    chain.then(function () {
      return fetch(SB.url + '/rest/v1/rpc/submit_consultation', {
        method: 'POST',
        headers: { apikey: SB.key, Authorization: 'Bearer ' + SB.key, 'Content-Type': 'application/json' },
        body: JSON.stringify({
          p_name: name, p_phone: phone, p_location: loc, p_topic: topic, p_details: details,
          p_contact_pref: pref, p_consent: true, p_files: uploaded, p_hp: hp
        })
      }).then(function (r) { return r.json(); });
    }).then(function (res) {
      if (!res || res.ok !== true) throw new Error(res && res.error ? res.error : 'save');
      var url = summary({ name: name, location: loc, topic: topic, pref: pref, details: details, files: uploaded, id: res.id });
      if (win && !win.closed) { win.location.href = url; } else { window.open(url, '_blank', 'noopener'); }
      var link = $('crq-wa'); if (link) link.href = url;
      if (res.storage_full) { var full = $('crq-full'); if (full) full.hidden = false; }
      f.hidden = true;
      if (done) { done.hidden = false; try { done.scrollIntoView({ behavior: 'smooth', block: 'center' }); } catch (e) {} }
      busy = false;
    }).catch(function (err) {
      if (win && !win.closed) { try { win.close(); } catch (e) {} }
      var m = String(err && err.message || err);
      if (m === 'consent') say('لازم توافق على حفظ البيانات.');
      else if (m === 'phone') say('رقم الموبايل مش مقبول. اكتبه بالصيغة 01xxxxxxxxx.');
      else if (/upload/.test(m)) say('الملف مش اترفع. جرّب تاني أو ابعت الطلب من غير مرفقات.');
      else say('حصلت مشكلة واحنا بنحفظ الطلب. جرّب تاني، أو ابعت على واتساب مباشرة.');
      busy = false;
      if (go) { go.disabled = false; go.textContent = 'أرسل الطلب'; }
    });
  });
})();
