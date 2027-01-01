
(function(){
  'use strict';
  var WA_NUMBER = '201035718878';
  var ENGINE = window.MedadFaraid;
  var NAMES = {
    husband: 'الزوج', wives: 'الزوجة/الزوجات', sons: 'الأبناء', daughters: 'البنات',
    gsons: 'أبناء الابن', gdaughters: 'بنات الابن',
    ggsons: 'أبناء ابن الابن', ggdaughters: 'بنات ابن الابن',
    father: 'الأب', mother: 'الأم', grandfather: 'الجد', grandmothers: 'الجدات',
    fullBrothers: 'الإخوة الأشقاء', fullSisters: 'الأخوات الشقيقات',
    paternalBrothers: 'الإخوة لأب', paternalSisters: 'الأخوات لأب', maternal: 'أولاد الأم',
    aGpaMother: 'أب الأم (جد غير صحيح)', aGmaGreat: 'أم أبي الأم (جدة غير صحيحة)',
    s1m: 'أولاد الإخوة الأشقاء (ذكور)', s1f: 'أولاد الإخوة الأشقاء (إناث)',
    s2m: 'أولاد الإخوة لأب (ذكور)', s2f: 'أولاد الإخوة لأب (إناث)',
    s3m: 'أولاد الإخوة لأم (ذكور)', s3f: 'أولاد الإخوة لأم (إناث)',
    t1m: 'أولاد الأخوات الشقيقات (ذكور)', t1f: 'أولاد الأخوات الشقيقات (إناث)',
    t2m: 'أولاد الأخوات لأب (ذكور)', t2f: 'أولاد الأخوات لأب (إناث)',
    t3m: 'أولاد الأخوات لأم (ذكور)', t3f: 'أولاد الأخوات لأم (إناث)',
    u1m: 'الأعمام', u1f: 'العمات', c1m: 'الأخوال', c1f: 'الخالات',
    dauSons: 'أولاد البنات (ذكور)', dauDaughters: 'أولاد البنات (إناث)',
    dauGSons: 'أولاد بنات الابن (ذكور)', dauGDaughters: 'أولاد بنات الابن (إناث)'
  };
  var SINGULAR = {
    wives: 'الزوجة', sons: 'الابن', daughters: 'البنت',
    gsons: 'ابن الابن', gdaughters: 'بنت الابن',
    ggsons: 'ابن ابن الابن', ggdaughters: 'بنت ابن الابن',
    fullBrothers: 'الأخ الشقيق', fullSisters: 'الأخت الشقيقة',
    paternalBrothers: 'الأخ لأب', paternalSisters: 'الأخت لأب',
    grandmothers: 'الجدة', maternal: 'أحد أولاد الأم', u1m: 'العم', c1m: 'الخال'
  };
  function nameOf(key, count){ return (count === 1 && SINGULAR[key]) ? SINGULAR[key] : (NAMES[key] || key); }
  var RULE_KEYS = ['order','husband','wife','fatherSix','fatherWithDaughter','fatherResidue',
    'motherSix','motherThird','motherUmar','grandmother','daughters','grandDaughters','grandDaughtersSix',
    'hijbGrandDaughter','asabaGrandSons','grandfatherSix','jadWithSiblings','musharrika','wasiyyaWajiba','arham','arhamSecond','arhamThird','arhamFourth','fullSisters','paternalSisters',
    'maternal','asabaSons','asabaBrothers','asabaSistersWithDaughter','uncles','awl','radd','raddSpouse',
    'hijbGrandma','hijbMaternal','hijbFullSister','hijbPaternal'];

  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){
    return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function num(id){ var e = document.getElementById(id); var v = e ? parseInt(e.value, 10) : 0; return isFinite(v) && v > 0 ? v : 0; }
  function chk(id){ var e = document.getElementById(id); return e && e.checked ? 1 : 0; }
  function money(v){ return new Intl.NumberFormat('en-US', {maximumFractionDigits: 2}).format(v) + ' ج.م'; }
  function isMale(){ var e = document.querySelector('input[name="sex"]:checked'); return !e || e.value === 'm'; }

  function wwRows(){ return document.querySelectorAll('#in-ww-rows .in-ww-row'); }
  function addWwRow(){
    var box = document.getElementById('in-ww-rows');
    if (!box) return;
    var row = document.createElement('div');
    row.className = 'in-ww-row';
    row.innerHTML = '<select class="in-ww-type" aria-label="نوع الولد المتوفى"><option value="son">ابن مات</option><option value="daughter">بنت ماتت</option></select>' +
      '<span class="in-ww-lbl">أولاد</span><input type="number" min="0" max="20" class="in-ww-boys" placeholder="0" inputmode="numeric" aria-label="عدد أولاده الذكور">' +
      '<span class="in-ww-lbl">بنات</span><input type="number" min="0" max="20" class="in-ww-girls" placeholder="0" inputmode="numeric" aria-label="عدد أولاده الإناث">' +
      '<label><input type="checkbox" class="in-ww-gave"> أوصى لهم أو أعطاهم بغير عوض</label>' +
      '<button type="button" class="in-ww-del">حذف</button>';
    box.appendChild(row);
    var del = row.querySelector('.in-ww-del');
    del.addEventListener('click', function(){ row.parentNode.removeChild(row); });
  }
  function wwSum(type, field){
    var rows = readWw(), total = 0;
    for (var i = 0; i < rows.length; i++){ if (rows[i].type === type) total += rows[i][field]; }
    return total;
  }
  function readWw(){
    var rows = wwRows(), out = [];
    for (var i = 0; i < rows.length; i++){
      var t = rows[i].querySelector('.in-ww-type').value;
      var b = parseInt(rows[i].querySelector('.in-ww-boys').value, 10);
      var g = parseInt(rows[i].querySelector('.in-ww-girls').value, 10);
      b = isFinite(b) && b > 0 ? b : 0;
      g = isFinite(g) && g > 0 ? g : 0;
      if (!b && !g) continue;
      out.push({ type: t, boys: b, girls: g, gave: rows[i].querySelector('.in-ww-gave').checked ? 1 : 0 });
    }
    return out;
  }

  function collect(){
    var m = isMale();
    return {
      husband: (!m && num('in-spouse') > 0) ? 1 : 0,
      wives: m ? num('in-spouse') : 0,
      sons: num('in-sons'),
      daughters: num('in-daughters'),
      gsons: num('in-gsons') + wwSum('son', 'boys'), gdaughters: num('in-gdaughters') + wwSum('son', 'girls'),
      ggsons: num('in-ggsons'), ggdaughters: num('in-ggdaughters'),
      father: chk('in-father'),
      mother: chk('in-mother'),
      grandfather: chk('in-grandfather'),
      grandmaMother: chk('in-gma-m'),
      grandmaFather: chk('in-gma-f'),
      fullBrothers: num('in-fb'),
      fullSisters: num('in-fs'),
      paternalBrothers: num('in-pb'),
      paternalSisters: num('in-ps'),
      maternal: num('in-mat'),
      estate: num('in-estate'), debts: num('in-debts'), bequest: num('in-bequest'),
      killer: chk('in-killer'), diffReligion: chk('in-religion'), otherRelatives: chk('in-other'),
      pregnant: chk('in-pregnant'), missing: chk('in-missing'),
      missingType: (document.getElementById('in-missing-type') || {}).value || 'son',
      aGpaMother: chk('in-a-gpa-mother'), aGmaGreat: chk('in-a-gma-great'),
      s1m: num('in-s1m'), s1f: num('in-s1f'), s2m: num('in-s2m'), s2f: num('in-s2f'),
      s3m: num('in-s3m'), s3f: num('in-s3f'),
      t1m: num('in-t1m'), t1f: num('in-t1f'), t2m: num('in-t2m'), t2f: num('in-t2f'),
      t3m: num('in-t3m'), t3f: num('in-t3f'),
      u1m: num('in-u1m'), u1f: num('in-u1f'), c1m: num('in-c1m'), c1f: num('in-c1f'),
      u1rel: num('in-u1rel') || 1, c1rel: num('in-c1rel') || 1,
      dauSons: num('in-dau-boys') + wwSum('daughter', 'boys'), dauDaughters: num('in-dau-girls') + wwSum('daughter', 'girls'),
      dauGSons: num('in-daugs-boys'), dauGDaughters: num('in-daugs-girls'),
      ww: readWw()
    };
  }

  function describe(h){
    var p = [];
    if (h.husband) p.push('الزوج');
    if (h.wives) p.push('الزوجات: ' + h.wives);
    if (h.sons) p.push('أبناء: ' + h.sons);
    if (h.daughters) p.push('بنات: ' + h.daughters);
    if (h.father) p.push('الأب');
    if (h.mother) p.push('الأم');
    if (h.grandfather) p.push('الجد');
    if (h.grandmaFather) p.push('الجدة أم الأب');
    if (h.grandmaMother) p.push('الجدة أم الأم');
    if (h.fullBrothers) p.push('إخوة أشقاء: ' + h.fullBrothers);
    if (h.fullSisters) p.push('أخوات شقيقات: ' + h.fullSisters);
    if (h.paternalBrothers) p.push('إخوة لأب: ' + h.paternalBrothers);
    if (h.paternalSisters) p.push('أخوات لأب: ' + h.paternalSisters);
    if (h.maternal) p.push('أولاد أم: ' + h.maternal);
    return p.join('، ');
  }

  function describeFull(h){
    var out = [];
    var male = h.husband ? false : (h.wives ? true : null);
    out.push('المتوفى: ' + (male === true ? 'رجل' : male === false ? 'ست' : 'غير محدد'));
    for (var k in NAMES){
      var n = Number(h[k]) || 0;
      if (n > 0) out.push(nameOf(k, n) + (n > 1 ? ': ' + n : ''));
    }
    if (h.pregnant) out.push('في حمل مستحق للإرث');
    if (h.missing) out.push('في وارث مفقود');
    if (h.otherRelatives) out.push('في وارث تاني مش في القايمة');
    return out.join('، ');
  }

  function moneyLine(h){
    var m = [];
    if (h.estate > 0) m.push('التركة: ' + h.estate + ' ج.م');
    if (h.debts > 0) m.push('الديون: ' + h.debts + ' ج.م');
    if (h.bequest > 0) m.push('الوصية: ' + h.bequest + ' ج.م');
    return m.length ? m.join('، ') + '\n' : '';
  }

  function waLink(msg){
    return 'https://wa.me/' + WA_NUMBER + '?text=' + encodeURIComponent(msg);
  }
  var WA_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12.04 2C6.58 2 2.13 6.45 2.13 11.91c0 1.75.46 3.45 1.32 4.95L2 22l5.25-1.38a9.9 9.9 0 0 0 4.79 1.22h.01c5.46 0 9.91-4.45 9.91-9.91 0-2.65-1.03-5.14-2.9-7.01A9.82 9.82 0 0 0 12.04 2zm0 18.15c-1.48 0-2.93-.4-4.2-1.15l-.3-.18-3.12.82.83-3.04-.2-.31a8.2 8.2 0 0 1-1.26-4.38c0-4.54 3.7-8.24 8.25-8.24 2.2 0 4.27.86 5.82 2.42a8.18 8.18 0 0 1 2.41 5.83c0 4.54-3.7 8.23-8.23 8.23zm4.52-6.16c-.25-.12-1.47-.72-1.69-.81-.23-.08-.39-.12-.56.12-.16.25-.64.81-.79.97-.15.17-.29.19-.54.06-.25-.12-1.05-.39-1.99-1.23-.74-.66-1.23-1.47-1.38-1.72-.14-.25-.01-.38.11-.5.11-.11.25-.29.37-.43.12-.15.16-.25.25-.41.08-.17.04-.31-.02-.43-.06-.12-.56-1.34-.76-1.84-.2-.48-.4-.42-.56-.43h-.47c-.16 0-.43.06-.66.31-.23.25-.86.85-.86 2.07 0 1.22.89 2.4 1.01 2.56.12.17 1.75 2.67 4.23 3.74.59.26 1.05.41 1.41.52.59.19 1.13.16 1.56.1.48-.07 1.47-.6 1.68-1.18.21-.58.21-1.07.14-1.18-.06-.11-.22-.17-.47-.29z"/></svg>';

  function buildRules(){
    var tb = document.querySelector('#in-rules tbody');
    if (!tb || !ENGINE) return;
    var html = '';
    for (var i = 0; i < RULE_KEYS.length; i++){
      var a = ENGINE.ART[RULE_KEYS[i]];
      if (!a) continue;
      var artNums = String(a.a).match(/\d+/g) || [];
      html += '<tr id="art-' + (artNums[0] || '') + '"><td>' + esc(a.a.replace(/^م\s*/, '').replace(/\s*،\s*م\s*/g, '، ')) + '</td><td>' + esc(a.t) + '</td></tr>';
    }
    tb.innerHTML = html;
  }

  function artLabel(a){
    return String(a || '').replace(/م\s+(?=\d)/g, 'المادة ');
  }

  // كل «المادة N» في النتيجة بقت لينك ينزل لنصها في جدول القواعد
  function linkArticles(root){
    if (!root) return;
    var re = /(المادة\s+\d+(?:\s*[،و]\s*\d+)*)/g;
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
    var nodes = [], n;
    while ((n = walker.nextNode())){
      if (n.parentNode && n.parentNode.className === 'artlink') continue;
      re.lastIndex = 0;
      if (re.test(n.nodeValue)) nodes.push(n);
    }
    for (var i = 0; i < nodes.length; i++){
      var node = nodes[i], txt = node.nodeValue, frag = document.createDocumentFragment(), last = 0, m;
      re.lastIndex = 0;
      while ((m = re.exec(txt))){
        if (m.index > last) frag.appendChild(document.createTextNode(txt.slice(last, m.index)));
        var nums = (m[1].match(/\d+/g) || []);
        var a = document.createElement('a');
        a.className = 'artlink';
        a.href = '#art-' + (nums[0] || '');
        a.setAttribute('data-arts', nums.join(','));
        a.setAttribute('aria-label', 'روح لنص ' + m[1] + ' في جدول القواعد القانونية');
        a.textContent = m[1];
        frag.appendChild(a);
        last = m.index + m[1].length;
      }
      if (last < txt.length) frag.appendChild(document.createTextNode(txt.slice(last)));
      if (node.parentNode) node.parentNode.replaceChild(frag, node);
    }
  }

  function findRuleRow(num){
    var row = document.getElementById('art-' + num);
    if (row || !ENGINE) return row;
    var tb = document.querySelector('#in-rules tbody');
    for (var k in ENGINE.ART){
      var art = ENGINE.ART[k];
      if (!art || !art.a) continue;
      var nums = String(art.a).match(/\d+/g) || [];
      if (nums.indexOf(String(num)) === -1) continue;
      row = document.createElement('tr');
      row.id = 'art-' + num;
      row.innerHTML = '<td>' + esc(String(art.a).replace(/^م\s*/, '').replace(/\s*،\s*م\s*/g, '، ')) + '</td><td>' + esc(art.t) + '</td>';
      if (tb) tb.appendChild(row);
      break;
    }
    return row;
  }

  document.addEventListener('click', function(e){
    var a = e.target && e.target.closest ? e.target.closest('a.artlink') : null;
    if (!a) return;
    e.preventDefault();
    var nums = (a.getAttribute('data-arts') || '').split(',');
    var target = null;
    for (var i = 0; i < nums.length && !target; i++) if (nums[i]) target = findRuleRow(nums[i]);
    if (!target) return;
    target.scrollIntoView({ behavior: 'smooth', block: 'center' });
    target.classList.add('is-hl');
    setTimeout(function(){ target.classList.remove('is-hl'); }, 1900);
    if (history.replaceState) history.replaceState(null, '', '#art-' + nums[0]);
  });

  function syncSticky(){
    var sticky = document.getElementById('in-sticky');
    if (!sticky) return;
    var out = document.getElementById('in-out');
    var show = !(out && !out.hidden);
    sticky.hidden = !show;
    document.body.classList.toggle('in-sticky-on', show);
  }

  function resetAll(){
    var form = document.getElementById('in-form');
    if (form) form.reset();
    var picks = document.querySelectorAll('#in-adv-picks input[data-target]');
    for (var i = 0; i < picks.length; i++){
      picks[i].checked = false;
      var t = document.getElementById(picks[i].getAttribute('data-target'));
      if (t) t.hidden = true;
      if (picks[i].parentNode) picks[i].parentNode.classList.remove('is-sel');
    }
    var box = document.getElementById('in-ww-rows');
    if (box) box.innerHTML = '';
    var mt = document.getElementById('in-missing-type'); if (mt) mt.value = 'son';
    var u1 = document.getElementById('in-u1rel'); if (u1) u1.value = '1';
    var c1 = document.getElementById('in-c1rel'); if (c1) c1.value = '1';
    var out = document.getElementById('in-out');
    if (out){ out.innerHTML = ''; out.hidden = true; }
    markOptions();
    syncSticky();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  function render(r, h){
    var total = (r.money && r.money.base) ? r.money.base : 0;
    var out = document.getElementById('in-out');
    var html = '<button type="button" class="in-again" id="in-again">حساب جديد</button><span class="dl-kicker">النتيجة</span>';
    var head = 'السلام عليكم، استخدمت حاسبة الميراث على موقع مِداد.\nالحالة: ' + describeFull(h) + '\n' + moneyLine(h);
    var waMsg;
    var waBig = false;
    var isInputError = (r.title === 'تحقق من البيانات' || r.title === 'مفيش ورثة');

    if (!r.ok){
      var why = (r.title || '') + (r.detail ? ' — ' + r.detail : '');
      var needsOffice = !isInputError;
      html += '<div class="dl-big">' + esc(isInputError ? r.title : 'الحالة دي محتاجة مراجعة المكتب') + '</div>';
      if (isInputError){
        html += '<div class="dl-flag">راجع المدخلات: ' + esc(r.detail || r.title) + '</div>';
      } else {
        html += '<div class="in-alert"><b>الحاسبة ما حسبتش أنصبة للحالة دي.</b> ' +
          esc(why) + ' راجع المدخلات لو فيها خطأ، أو ابعت الحالة للمكتب وهو يراجعها ويحدد الأنصبة.</div>';
      }
      if (r.art) html += '<p class="dl-p"><b>المرجع: ' + esc(artLabel(r.art)) + '</b></p>';
      waMsg = head + 'الحاسبة ما حسبتش أنصبة للحالة دي: ' + (r.title || '') +
        (r.art ? ' (' + artLabel(r.art) + ')' : '') + '\nمحتاج مراجعة المكتب.';
      if (needsOffice) waBig = true;
    } else if (r.suspended) {
      var sTotal = (r.money && r.money.base) ? r.money.base : 0;
      html += '<div class="dl-big">أنصبة موقوفة (مش قسمة نهائية)</div>';
      html += '<p class="dl-status">الحالة فيها ' + (h.pregnant ? 'حمل مستحق للإرث' : 'وارث مفقود') +
        ' · والباقي موقوف ' + esc(ENGINE.label(r.held)) + ' (' + esc(ENGINE.pct(r.held)) + '%)</p>';
      if (r.money){
        html += '<p class="dl-note">التركة ' + money(r.money.estate) +
          (r.money.debts ? ' − ديون ' + money(r.money.debts) : '') +
          ' = ' + money(r.money.base) + '، والموقوف منها ' + money(r.money.heldAmount) + '.</p>';
      }
      var sRows = '', sMsg = [];
      for (var si = 0; si < r.shares.length; si++){
        var ssh = r.shares[si];
        var snm = NAMES[ssh.key] || ssh.key;
        var samt = sTotal ? (ssh.count > 1 ? 'لكل واحد: ' : 'الوارث الواحد: ') + money(sTotal * (ssh.per.n / ssh.per.d)) : '';
        sRows += '<tr><td class="nm">' + esc(snm) + (ssh.count > 1 ? '<span class="sub">لكل واحد من ' + ssh.count + ': ' + esc(ENGINE.label(ssh.per)) + '</span>' : '') + '</td>' +
          '<td class="fr">' + esc(ENGINE.label(ssh.frac)) + '</td>' +
          '<td class="pct">' + esc(ENGINE.pct(ssh.frac)) + '%</td>' +
          (sTotal ? '<td class="amt">' + esc(samt) + '</td>' : '') +
          '<td class="sub"><span class="artref">' + esc(artLabel(ssh.art && ssh.art.a ? ssh.art.a : '')) + '</span></td></tr>';
        sMsg.push(snm + ': ' + ENGINE.label(ssh.frac));
      }
      sRows += '<tr><td class="nm"><b>موقوف ' + (h.pregnant ? 'للحمل' : 'للمفقود') + '</b></td><td class="fr">' + esc(ENGINE.label(r.held)) +
        '</td><td class="pct">' + esc(ENGINE.pct(r.held)) + '%</td>' +
        (sTotal ? '<td class="amt">' + esc(money(sTotal * (r.held.n / r.held.d))) + '</td>' : '') +
        '<td class="sub"><span class="artref">' + esc(h.pregnant ? 'المادة 42، 43' : 'المادة 45') + '</span></td></tr>';
      html += '<div class="in-scroll"><table class="dl-table in-tbl"><thead><tr><th>الوارث</th><th>النصيب الموقوف</th><th>النسبة</th>' +
        (sTotal ? '<th>المبلغ</th>' : '') + '<th>السند</th></tr></thead><tbody>' + sRows + '</tbody></table></div>';
      var scTxt = '';
      for (var sk = 0; sk < r.scenarios.length; sk++){
        var sc = r.scenarios[sk], parts = [];
        for (var sl = 0; sl < sc.res.shares.length; sl++){
          parts.push((NAMES[sc.res.shares[sl].key] || sc.res.shares[sl].key) + ' ' + ENGINE.label(sc.res.shares[sl].frac));
        }
        scTxt += '<li><b>' + esc(sc.label) + ':</b> ' + esc(parts.join('، ')) + '</li>';
      }
      html += '<p class="dl-p"><b>الاحتمالين اللي الحاسبة حسبتهم:</b></p><ul class="in-out-list">' + scTxt + '</ul>';
      html += '<p class="dl-note">القسمة النهائية بتتعمل بعد ولادة الحمل حيًا أو بعد ما تتحقق حياة المفقود أو وفاته، والمكتب هو اللي يعتمدها.</p>';
      if (r.trail && r.trail.length){
        html += '<ul class="dl-trail">';
        for (var tj = 0; tj < r.trail.length; tj++){
          var tt = r.trail[tj];
          html += '<li><span class="k">' + esc(artLabel(tt.art && tt.art.a ? tt.art.a : '')) + '</span><span class="v">' + esc(tt.t || '') + '</span>' +
            (tt.note ? '<span class="k">' + esc(tt.note) + '</span>' : '') + '</li>';
        }
        html += '</ul>';
      }
      waMsg = head + 'أنصبة موقوفة (مش قسمة نهائية) — ' + (h.pregnant ? 'حمل مستحق للإرث' : 'وارث مفقود') + '\n' +
        'الموقوف لكل وارث: ' + sMsg.join(' | ') + '\nالموقوف ' + (h.pregnant ? 'للحمل' : 'للمفقود') + ': ' + ENGINE.label(r.held) +
        '\nمحتاج مراجعة المكتب بعد ما الحالة تتحقق.';
    } else {
      var n = r.shares.length;
      html += '<div class="dl-big">تقدير استرشادي للأنصبة</div>';
      html += '<p class="dl-status">' + n + (n === 1 ? ' نصيب' : ' أنصبة') +
        (r.awl ? ' · وفيها عول (المادة 15)' : '') + '</p>';
      if (r.money){
        html += '<p class="dl-note">التركة ' + money(r.money.estate) +
          (r.money.debts ? ' − ديون ' + money(r.money.debts) : '') +
          (r.money.ww ? ' − وصية واجبة ' + money(r.money.ww) : '') +
          (r.money.allowed ? ' − وصية ' + money(r.money.allowed) : '') +
          ' = ' + money(r.money.base) + ' هي اللي اتقسمت.</p>';
      }
      if (r.ww && r.ww.branches.length){
        var wwT = '<p class="dl-p"><b>الوصية الواجبة (قانون الوصية 71/1946، المادة 76)</b></p><div class="in-scroll"><table class="dl-table in-ww-tbl"><thead><tr><th>الولد المتوفى</th><th>عدد أولاده</th><th>النصيب</th>' +
          (total ? '<th>المبلغ</th><th>المبلغ للفرد</th>' : '') + '</tr></thead><tbody>';
        var wwMsg = [];
        for (var w = 0; w < r.ww.branches.length; w++){
          var br = r.ww.branches[w];
          var bName = (br.type === 'daughter' ? 'أولاد البنت المتوفاة' : 'أولاد الابن المتوفى') + ' ' + (w + 1);
          var kids = [];
          if (br.boys) kids.push(br.boys + ' ولد');
          if (br.girls) kids.push(br.girls + ' بنت');
          var shareTxt = br.boys && br.girls ? 'للذكر مثل حظ الأنثيين' : (br.boys ? 'بالتساوي بينهم' : 'بالتساوي بينهن');
          wwT += '<tr><td class="nm">' + esc(bName) + '<span class="sub">' + esc(shareTxt) + '</span></td>' +
            '<td class="fr">' + esc(kids.join(' و ')) + '</td>' +
            '<td class="pct">' + esc(ENGINE.label(br.frac)) + ' · ' + esc(ENGINE.pct(br.frac)) + '%</td>' +
            (total ? '<td class="amt">' + esc(money(br.amount)) + '</td><td class="amt">' +
              esc(money(br.amount / Math.max(1, (br.boys || 0) + (br.girls || 0)))) + '</td>' : '') + '</tr>';
          wwMsg.push(bName + ': ' + ENGINE.label(br.frac) + (total ? ' (' + money(br.amount) + ')' : ''));
        }
        wwT += '</tbody></table></div>';
        if (r.ww.capped) wwT += '<p class="dl-note">مجموع الوصية الواجبة زاد على ثلث التركة، فوقفت على الثلث واتقسمت بين الفروع بنسبة أنصبتها.</p>';
        wwT += '<p class="dl-note">حساب الوصية الواجبة استرشادي، ويعتمده المكتب بعد مراجعة المستندات.</p>';
        html += wwT;
      }
      var rows = '', msgRows = [];
      for (var i = 0; i < r.shares.length; i++){
        var sh = r.shares[i];
        var nm = nameOf(sh.key, sh.count);
        var fr = ENGINE.label(sh.frac);
        var perTxt = '';
        var amt = '';
        if (sh.count > 1) perTxt = 'لكل واحد من ' + sh.count + ': ' + ENGINE.label(sh.per);
        if (total){
          var perAmt = total * (sh.per.n / sh.per.d);
          amt = (sh.count > 1 ? 'لكل واحد: ' : 'الوارث الواحد: ') + money(perAmt);
        }
        rows += '<tr>' +
          '<td class="nm">' + esc(nm) + (perTxt ? '<span class="sub">' + esc(perTxt) + '</span>' : '') + '</td>' +
          '<td class="fr">' + esc(fr) + '</td>' +
          '<td class="pct">' + esc(ENGINE.pct(sh.frac)) + '%</td>' +
          (total ? '<td class="amt">' + esc(amt) + '</td>' : '') +
          '<td class="sub"><span class="kind">' + esc(sh.kind) + '</span><span class="artref">' +
            esc(artLabel(sh.art && sh.art.a ? sh.art.a : '')) + '</span></td>' +
        '</tr>';
        msgRows.push(nm + ': ' + fr + (sh.count > 1 ? ' (' + sh.count + ' × ' + ENGINE.label(sh.per) + ')' : '') +
          ' — ' + artLabel(sh.art && sh.art.a ? sh.art.a : ''));
      }
      html += '<div class="in-scroll"><table class="dl-table in-tbl"><thead><tr><th>الوارث</th><th>نصيب المجموعة</th><th>النسبة</th>' +
        (total ? '<th>المبلغ لكل وارث</th>' : '') + '<th>السند</th></tr></thead><tbody>' + rows + '</tbody></table></div>';
      if (total){
        html += '<p class="dl-note">المبالغ دي محسوبة على الصافي بعد الديون والوصية اللي كتبتهم انت. الحاسبة مش بتتحقق من صحة الديون ولا من عدالة الوصية، والمكتب هو اللي يراجعهم.</p>';
      }
      if (r.trail && r.trail.length){
        html += '<ul class="dl-trail">';
        for (var j = 0; j < r.trail.length; j++){
          var t = r.trail[j];
          html += '<li><span class="k">' + esc(artLabel(t.art && t.art.a ? t.art.a : '')) + '</span><span class="v">' +
            esc(t.t || (t.art && t.art.t) || '') + '</span>' +
            (t.note ? '<span class="k">' + esc(t.note) + '</span>' : '') + '</li>';
        }
        html += '</ul>';
      }
      if (r.ww && r.ww.branches.length && total){
        var wlines = [];
        for (var w2 = 0; w2 < r.ww.branches.length; w2++){
          wlines.push((r.ww.branches[w2].type === 'daughter' ? 'أولاد البنت المتوفاة' : 'أولاد الابن المتوفى') + ' ' + (w2 + 1) + ': ' + money(r.ww.branches[w2].amount));
        }
        head += 'الوصية الواجبة (م 76): ' + wlines.join(' | ') + '\n';
      }
      waMsg = head + 'الأنصبة اللي طلعت: ' + msgRows.join(' | ') +
        '\nمحتاج تأكيد المكتب على الأنصبة قبل أي قسمة.';
    }

    html += '<a class="dl-wa' + (waBig ? ' is-big' : '') + '" id="in-wa" target="_blank" rel="noopener">' + WA_ICON +
      '<span>' + (waBig ? 'ابعت الحالة للمكتب' : 'ابعت الحالة على واتساب') + '</span></a>';
    html += '<div class="in-wa-box"><p class="dl-p"><b>نص الرسالة اللي هتتبعت — تقدر تقراه وتعدّله قبل أي حاجة:</b></p>' +
      '<textarea class="in-wa-ta" id="in-wa-txt" rows="7" aria-label="نص رسالة الواتساب">' + esc(waMsg) + '</textarea>' +
      '<label class="in-wa-chk"><input type="checkbox" id="in-wa-noamount"> شيل المبالغ من الرسالة</label>' +
      '<p class="dl-note">الزرار بيفتح واتساب بالنص اللي فوق زي ما هو، والمكتب مش هيستلم حاجة غير لما انت نفسك تضغط «إرسال» جوه واتساب. مفيش أي إرسال تلقائي.</p></div>';
    if (r.ok){
      html += '<p class="dl-disc">تقدير استرشادي مبني على البيانات اللي كتبتها. التقسيم النهائي بيعتمد على إعلام الوراثة والمستندات، والمكتب هو اللي يعتمده.</p>';
    }

    out.innerHTML = html;
    linkArticles(out);
    var wa = document.getElementById('in-wa');
    var waTa = document.getElementById('in-wa-txt');
    var waChk = document.getElementById('in-wa-noamount');
    var waBase = waMsg;
    var waNoAmt = waMsg.split('\n').filter(function(line){ return line.indexOf(' ج.م') < 0; }).join('\n');
    function syncWa(){
      var txt = waTa ? waTa.value : waBase;
      if (wa) wa.href = waLink(txt);
    }
    if (waTa && waChk){
      waChk.addEventListener('change', function(){
        waTa.value = waChk.checked ? waNoAmt : waBase;
        syncWa();
      });
      waTa.addEventListener('input', syncWa);
    }
    syncWa();
    out.hidden = false;
    syncSticky();
    out.focus();
  }

  function clearOut(){
    var out = document.getElementById('in-out');
    if (out && !out.hidden){ out.innerHTML = ''; out.hidden = true; }
    syncSticky();
  }

  function calc(ev){
    ev.preventDefault();
    var h = collect();
    var r = ENGINE.solve(h);
    render(r, h);
  }

  function markOptions(){
    var opts = document.querySelectorAll('#in-form .dl-opt');
    for (var i = 0; i < opts.length; i++){
      var inp = opts[i].querySelector('input');
      opts[i].classList.toggle('is-sel', !!(inp && inp.checked));
    }
    var chks = document.querySelectorAll('#in-form .in-chk');
    for (var k = 0; k < chks.length; k++){
      var c = chks[k].querySelector('input');
      chks[k].classList.toggle('is-sel', !!(c && c.checked));
    }
    var spLbl = document.getElementById('in-spouse-lbl');
    var spHint = document.getElementById('in-spouse-hint');
    var spIn = document.getElementById('in-spouse');
    var male = isMale();
    if (spLbl) spLbl.firstChild.nodeValue = male ? 'عدد الزوجات' : 'الزوج';
    if (spHint) spHint.textContent = male
      ? '0 يعني مفيش زوجة. الربع لو مفيش فرع وارث، والثمن لو في.'
      : '0 يعني مفيش زوج. النصف لو مفيش فرع وارث، والربع لو في فرع وارث.';
    if (spIn){
      spIn.max = male ? '4' : '1';
      spIn.min = '0';
      if (!male && Number(spIn.value) > 1) spIn.value = '1';
    }
    var mw = document.getElementById('in-missing-wrap');
    if (mw) mw.hidden = !chk('in-missing');
  }

  document.addEventListener('DOMContentLoaded', function(){
    buildRules();
    markOptions();
    var picks = document.querySelectorAll('#in-adv-picks input[data-target]');
    for (var pi = 0; pi < picks.length; pi++){
      picks[pi].addEventListener('change', function(){
        var t = document.getElementById(this.getAttribute('data-target'));
        if (t){ t.hidden = !this.checked;
          if (this.checked){ var ds = t.querySelectorAll('details'); for (var dk = 0; dk < ds.length; dk++) ds[dk].open = true; } }
        this.parentNode.classList.toggle('is-sel', this.checked);
        clearOut();
      });
    }
    var addBtn = document.getElementById('in-ww-add');
    if (addBtn) addBtn.addEventListener('click', function(){ addWwRow(); clearOut(); });
    var outBox = document.getElementById('in-out');
    if (outBox) outBox.addEventListener('click', function(e){
      var t = e.target;
      while (t && t !== outBox){
        if (t.id === 'in-again'){ resetAll(); return; }
        t = t.parentNode;
      }
    });
    syncSticky();
    var form = document.getElementById('in-form');
    if (!form) return;
    form.addEventListener('submit', calc);
    form.addEventListener('change', function(){ markOptions(); clearOut(); });
    form.addEventListener('input', function(e){
      if (e.target && e.target.type === 'number'){
        var v = parseInt(e.target.value, 10);
        if (isFinite(v) && v < 0) e.target.value = '0';
      }
      clearOut();
    });
  });
})();
