/* البحث الداخلي في موقع مِداد — يقرأ فهرس Pagefind المولَّد في /pagefind/ */
(function () {
  var input = document.getElementById('srchInput');
  if (!input) return;
  var form = document.getElementById('srchForm');
  var clearBtn = document.getElementById('srchClear');
  var statusEl = document.getElementById('srchStatus');
  var listEl = document.getElementById('srchResults');
  var emptyEl = document.getElementById('srchEmpty');
  var moreBtn = document.getElementById('srchMore');

  var SHOWN = 8, PAGE_SIZE = 30;
  var pf = null, loading = null, seq = 0, current = [], shown = 0, lastQuery = '', totalResults = 0;

  function kindOf(url) {
    if (/^\/articles\//.test(url)) return 'مقال';
    if (/^\/legal\//.test(url)) return 'مجال عمل';
    if (/^\/library\//.test(url)) return 'المكتبة';
    if (/^\/videos\//.test(url)) return 'فيديو';
    if (/^\/reviews\//.test(url)) return 'رأي';
    if (/^\/book\//.test(url)) return 'حجز';
    return 'صفحة';
  }

  function loadIndex() {
    if (!loading) {
      loading = import('/pagefind/pagefind.js').then(function (mod) {
        pf = mod;
        return pf.options({ excerptLength: 30, pageSize: PAGE_SIZE });
      }).catch(function () { return null; });
    }
    return loading;
  }

  function setStatus(text) { statusEl.textContent = text || ''; }

  /* العدّاد بيوصف اللي على الشاشة فعلًا: الإجمالي، وكام واحد ظاهر منه */
  function refreshStatus() {
    if (!lastQuery) { setStatus(''); return; }
    var label = totalResults === 1 ? 'نتيجة واحدة' : totalResults + ' نتيجة';
    var tail = totalResults > shown ? ' — ظاهر منها ' + shown : '';
    setStatus(label + ' عن «' + lastQuery + '»' + tail);
  }

  function showEmpty(on, query) {
    emptyEl.hidden = !on;
    if (!on) return;
    var msg = emptyEl.querySelector('.srch-empty-msg');
    if (msg) {
      msg.textContent = query
        ? 'مفيش نتيجة لكلمة «' + query + '». جرّب كلمة أعم أو أوسع شوية.'
        : 'اكتب كلمة أو جملة قصيرة، أو ابدأ من الاقتراحات دي.';
    }
    var g = emptyEl.querySelector('.srch-google');
    if (g) {
      g.href = 'https://www.google.com/search?q=' + encodeURIComponent('site:medadlegal.github.io ' + (query || ''));
      g.hidden = !query;
    }
  }

  function render(from) {
    if (from === 0) listEl.innerHTML = '';
    var end = Math.min(shown + SHOWN, current.length);
    for (var i = from; i < end; i++) {
      var d = current[i];
      var li = document.createElement('li');
      var a = document.createElement('a');
      a.className = 'srch-hit';
      a.href = d.url;
      var kind = document.createElement('span');
      kind.className = 'srch-kind';
      kind.textContent = kindOf(d.url);
      var h = document.createElement('h3');
      h.textContent = (d.meta && d.meta.title) || d.url;
      var p = document.createElement('p');
      p.innerHTML = d.excerpt || '';
      var u = document.createElement('span');
      u.className = 'srch-url';
      u.textContent = d.url;
      a.appendChild(kind); a.appendChild(h); a.appendChild(p); a.appendChild(u);
      li.appendChild(a);
      listEl.appendChild(li);
    }
    shown = end;
    moreBtn.hidden = shown >= current.length;
    refreshStatus();
  }

  function run(q) {
    var mySeq = ++seq;
    lastQuery = q;
    if (q.length < 2) {
      current = []; shown = 0; totalResults = 0; listEl.innerHTML = '';
      moreBtn.hidden = true;
      setStatus('');
      showEmpty(true, '');
      return;
    }
    setStatus('بيدوّر…');
    loadIndex().then(function () {
      if (!pf) {
        setStatus('البحث مش متاح دلوقتي. جرّب تحديث الصفحة بعد شوية.');
        showEmpty(true, '');
        return;
      }
      return pf.search(q).then(function (search) {
        if (mySeq !== seq) return;
        var first = search.results.slice(0, PAGE_SIZE);
        return Promise.all(first.map(function (r) { return r.data(); })).then(function (data) {
          if (mySeq !== seq) return;
          current = data.filter(function (d) { return d && d.url; });
          shown = 0;
          listEl.innerHTML = '';
          if (!current.length) {
            setStatus('مفيش نتايج.');
            showEmpty(true, q);
            moreBtn.hidden = true;
            return;
          }
          showEmpty(false, q);
          totalResults = (typeof search.unfilteredResultCount === 'number' && search.unfilteredResultCount > 0)
            ? search.unfilteredResultCount : current.length;
          render(0);
        });
      });
    }).catch(function () {
      if (mySeq !== seq) return;
      setStatus('حصلت مشكلة في البحث. جرّب تاني.');
    });
  }

  var timer = null;
  input.addEventListener('input', function () {
    var q = input.value.trim();
    clearBtn.hidden = !q;
    clearTimeout(timer);
    timer = setTimeout(function () { run(q); }, 160);
  });

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    clearTimeout(timer);
    run(input.value.trim());
  });

  clearBtn.addEventListener('click', function () {
    input.value = '';
    clearBtn.hidden = true;
    input.focus();
    run('');
  });

  moreBtn.addEventListener('click', function () { render(shown); });

  document.querySelectorAll('.srch-chip').forEach(function (chip) {
    chip.addEventListener('click', function () {
      input.value = chip.textContent.trim();
      clearBtn.hidden = false;
      input.focus();
      clearTimeout(timer);
      run(input.value);
    });
  });

  input.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowDown' && listEl.children.length) {
      e.preventDefault();
      listEl.children[0].querySelector('a').focus();
    }
  });
  listEl.addEventListener('keydown', function (e) {
    var hits = Array.prototype.slice.call(listEl.querySelectorAll('.srch-hit'));
    var i = hits.indexOf(document.activeElement);
    if (e.key === 'ArrowDown' && i > -1 && hits[i + 1]) { e.preventDefault(); hits[i + 1].focus(); }
    else if (e.key === 'ArrowUp' && i > -1) { e.preventDefault(); (hits[i - 1] || input).focus(); }
  });

  /* من روابط «ابحث عن كذا» في أي صفحة: /search/?q=... */
  var params = new URLSearchParams(location.search);
  var q0 = (params.get('q') || '').trim();
  if (q0) {
    input.value = q0;
    clearBtn.hidden = false;
    run(q0);
  } else {
    showEmpty(true, '');
    loadIndex();
  }
})();
