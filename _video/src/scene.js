/* مِداد motion template - scene system
   Data in, frames out.  window.renderFrame(f) paints frame f (0-based) and is
   fully deterministic: no CSS transitions, no Date.now(), no requestAnimationFrame.
   window.__CONTENT is injected by render.mjs before this file runs. */

(function () {
  'use strict';

  const C = window.__CONTENT;
  const FPS = C.meta.fps;
  if (C.layout === 'long') document.body.classList.add('long');
  const SPEC = C.theme !== 'legacy';
  if (SPEC) document.body.classList.add('spec');
  const HOLD_SENTENCE = C.holdSentence === true;
  const W = C.meta.width;
  const H = C.meta.height;
  const s = H / 1920;                 // layout scale: same numbers at any aspect
  document.documentElement.style.setProperty('--s', s.toFixed(6));
  if (W > H) document.body.classList.add('h');
  const px = n => n * s;

  /* ---------- timeline ---------- */
  const beats = [];
  let cursor = 0;
  for (const b of C.beats) {
    beats.push(Object.assign({}, b, { start: cursor, end: cursor + b.duration }));
    cursor += b.duration;
  }
  const END_START = cursor;
  const END_DUR = C.end.duration;
  const TOTAL = cursor + END_DUR;
  const FRAMES = Math.round(TOTAL * FPS);

  /* ---------- helpers ---------- */
  const clamp01 = p => (p < 0 ? 0 : p > 1 ? 1 : p);
  const easeOut = p => 1 - Math.pow(1 - p, 3);
  const AR_DIGITS = '٠١٢٣٤٥٦٧٨٩';
  const toArabic = n => String(n).replace(/[0-9]/g, d => AR_DIGITS[+d]);
  const group = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '\u066C');
  const arabicNumber = n => toArabic(group(Math.round(n)));

  // "text with [[important]] words" -> fragment, emphasis spans in green
  function richText(str) {
    const frag = document.createDocumentFragment();
    const re = /\[\[\[(.+?)\]\]\]|\[\[(.+?)\]\]/g;
    let last = 0, m;
    while ((m = re.exec(str))) {
      if (m.index > last) frag.appendChild(document.createTextNode(str.slice(last, m.index)));
      const span = document.createElement('span');
      span.className = m[1] ? 'hl' : 'em';
      span.textContent = m[1] || m[2];
      frag.appendChild(span);
      last = re.lastIndex;
    }
    if (last < str.length) frag.appendChild(document.createTextNode(str.slice(last)));
    return frag;
  }

  function wordsOf(str) {
    const words = [];
    const re = /\[{2,3}(.+?)\]{2,3}/g;
    let last = 0, m;
    const push = (txt, em) => {
      /* punctuation glued to the previous bracketed phrase stays with it */
      if (!em && words.length && txt && !/^\s/.test(txt)) {
        const m0 = txt.match(/^\S+/);
        words[words.length - 1].t += m0[0];
        txt = txt.slice(m0[0].length);
      }
      for (const w of txt.split(/\s+/)) if (w) words.push({ t: w, em: em });
    };
    while ((m = re.exec(str))) {
      if (m.index > last) push(str.slice(last, m.index), false);
      push(m[1], true);
      last = re.lastIndex;
    }
    if (last < str.length) push(str.slice(last), false);
    return words;
  }


  /* ---------- spec helpers: line-draw icons, tick, colour mix ---------- */
  const SVGNS = 'http://www.w3.org/2000/svg';
  const ICONS = {
    scale: ['M32 8 V54', 'M20 54 H44', 'M10 18 H54', 'M10 18 L2 36 H18 Z', 'M54 18 L46 36 H62 Z'],
    document: ['M16 6 H38 L50 18 V58 H16 Z', 'M38 6 V18 H50', 'M24 30 H42', 'M24 38 H42', 'M24 46 H36'],
    gavel: ['M10 26 L26 10 L36 20 L20 36 Z', 'M30 26 L52 48', 'M40 54 H60', 'M28 40 L16 52'],
    child: ['M32 20 m-9 0 a9 9 0 1 0 18 0 a9 9 0 1 0 -18 0', 'M16 56 V44 Q16 34 32 34 Q48 34 48 44 V56', 'M16 56 H48'],
    pen: ['M12 52 L16 40 L44 12 L52 20 L24 48 Z', 'M38 18 L46 26', 'M12 52 L24 48'],
    lock: ['M14 28 H50 V56 H14 Z', 'M22 28 V20 Q22 8 32 8 Q42 8 42 20 V28', 'M32 38 V47'],
    warn: ['M32 8 L58 54 H6 Z', 'M32 26 V40', 'M32 47 V48'],
    clock: ['M32 32 m-24 0 a24 24 0 1 0 48 0 a24 24 0 1 0 -48 0', 'M32 16 V32 L44 40']
  };
  function makeIcon(name, sizePx, color) {
    const svg = document.createElementNS(SVGNS, 'svg');
    svg.setAttribute('viewBox', '0 0 64 64');
    svg.setAttribute('class', 'lineicon');
    svg.style.width = svg.style.height = px(sizePx) + 'px';
    const paths = [];
    for (const d of (ICONS[name] || ICONS.document)) {
      const pa = document.createElementNS(SVGNS, 'path');
      pa.setAttribute('d', d);
      pa.setAttribute('pathLength', '1');
      pa.setAttribute('fill', 'none');
      pa.setAttribute('stroke', color || 'currentColor');
      pa.setAttribute('stroke-width', '3');
      pa.setAttribute('stroke-linecap', 'round');
      pa.setAttribute('stroke-linejoin', 'round');
      pa.style.strokeDasharray = '1';
      pa.style.strokeDashoffset = '1';
      svg.appendChild(pa);
      paths.push(pa);
    }
    return { svg, paths };
  }
  function drawPaths(paths, p) {      // p 0..1, paths drawn one after another
    const n = paths.length;
    paths.forEach((pa, i) => {
      const q = clamp01(p * n - i);
      pa.style.strokeDashoffset = (1 - easeOut(q)).toFixed(4);
    });
  }
  const SPEC_INK = '#23160F', SPEC_GOLD_TXT = '#7A5C30';
  const hex2rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const mixHex = (a, b, p) => {
    const A = hex2rgb(a), B = hex2rgb(b);
    return 'rgb(' + A.map((v, i) => Math.round(v + (B[i] - v) * p)).join(',') + ')';
  };
  const easeInOut = p => (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2);
  const easeIn = p => p * p * p;

  if (C.background && C.background.rules) document.body.classList.add('rules-on');

  /* ---------- static furniture ---------- */
  const badgeSrc = C.brand.logo;
  document.getElementById('logoBadge').src = badgeSrc;
  document.getElementById('logoWordmark').textContent = (C.brand.wordmark && C.brand.wordmark.ar) || '';

  /* ---------- audience pill ---------- */
  const pillEl = document.getElementById('pill');
  const hooks = beats.filter(b => b.type === 'hook');
  const hasPill = !!(hooks.length && hooks[0].audience);
  if (hasPill) {
    document.getElementById('pillText').textContent = hooks[0].audience;
  }
  const hookStart = hooks.length ? hooks[0].start : null;
  const hookEnd = hooks.length ? hooks[hooks.length - 1].end : null;

  /* ---------- cards ---------- */
  if (beats.some(b => b.card && b.card.chrome)) document.body.classList.add('has-chrome');
  const cardZone = document.getElementById('cardZone');
  const cards = [];
  function buildCard(spec, b) {
    const el = document.createElement('div');
    el.className = 'card' + (spec.tone ? ' ' + spec.tone : '');

    if (spec.chrome) {
      const chrome = document.createElement('div');
      chrome.className = 'chrome';
      const who = document.createElement('div');
      who.className = 'who';
      const name = document.createElement('div');
      name.className = 'name';
      name.textContent = spec.chrome.name || '';
      who.appendChild(name);
      chrome.appendChild(who);
      const url = document.createElement('div');
      url.className = 'url';
      url.textContent = spec.chrome.url || '';
      chrome.appendChild(url);
      const dots = document.createElement('div');
      dots.className = 'dots';
      for (let i = 0; i < 3; i++) dots.appendChild(document.createElement('i'));
      chrome.appendChild(dots);
      el.appendChild(chrome);
    }

    let statNum = null;
    if (spec.stat) {
      const stat = document.createElement('div');
      stat.className = 'stat';
      statNum = document.createElement('div');
      statNum.className = 'stat-num';
      statNum.textContent = arabicNumber(0);
      stat.appendChild(statNum);
      if (spec.stat.suffix) {
        const suf = document.createElement('div');
        suf.className = 'stat-suf';
        suf.textContent = spec.stat.suffix;
        stat.appendChild(suf);
      }
      el.appendChild(stat);
    }

    if (spec.badge) {
      const b = document.createElement('div');
      b.className = 'badge-num';
      b.textContent = spec.badge;
      el.appendChild(b);
    }

    if (spec.title) {
      const t = document.createElement('div');
      t.className = spec.hero ? 'hero' : 'ctitle';
      t.appendChild(richText(spec.title));
      el.appendChild(t);
    }

    if (spec.checks) {
      const box = document.createElement('div');
      box.className = 'checks';
      for (const c of spec.checks) {
        const row = document.createElement('div');
        row.className = 'check';
        const tick = document.createElement('span');
        tick.className = 'tick';
        tick.textContent = '✓';
        const txt = document.createElement('span');
        txt.appendChild(richText(c));
        row.appendChild(tick);
        row.appendChild(txt);
        box.appendChild(row);
      }
      el.appendChild(box);
    }

    if (spec.lines) {
      for (const line of spec.lines) {
        const d = document.createElement('div');
        d.className = 'cline';
        d.appendChild(richText(line));
        el.appendChild(d);
      }
    }

    if (spec.wrong) {
      const m = document.createElement('div');
      m.className = 'mis';
      m.appendChild(document.createTextNode('✗ '));
      m.appendChild(richText(spec.wrong));
      el.appendChild(m);
    }
    if (spec.right) {
      const m = document.createElement('div');
      m.className = 'rit';
      m.appendChild(document.createTextNode('✓ '));
      m.appendChild(richText(spec.right));
      el.appendChild(m);
    }
    if (spec.note) {
      const n = document.createElement('div');
      n.className = 'cnote';
      n.appendChild(richText(spec.note));
      el.appendChild(n);
    }
    if (spec.source) {
      const n = document.createElement('div');
      n.className = 'csrc';
      n.appendChild(richText(spec.source));
      el.appendChild(n);
    }

    if (spec.pill) {
      const p = document.createElement('div');
      p.className = 'pill';
      p.textContent = (spec.pill.check === false ? '' : '✓ ') + (spec.pill.text || '');
      el.appendChild(p);
    }

    if (spec.warn) {
      const w = document.createElement('div');
      w.className = 'warn' + (spec.warnBig ? ' big' : '');
      w.textContent = spec.warn;
      el.appendChild(w);
    }

    let stampEl = null;
    if (spec.stamp) {
      stampEl = document.createElement('div');
      stampEl.className = 'stamp';
      stampEl.textContent = spec.stamp;
      el.appendChild(stampEl);
      el.classList.add('has-stamp');
    }

    /* ---- spec extras: line-draw icon, strike line ---- */
    let iconObj = null, strikeEl = null;
    if (spec.icon) {
      iconObj = makeIcon(spec.icon, spec.iconSize || 110, 'currentColor');
      iconObj.svg.classList.add('cicon');
      el.insertBefore(iconObj.svg, el.firstChild);
    }
    if (spec.strike) {
      strikeEl = document.createElement('div');
      strikeEl.className = 'strike';
      el.appendChild(strikeEl);
    }
    cardZone.appendChild(el);
    const hls = Array.from(el.querySelectorAll('.hl'));
    const rows = Array.from(el.querySelectorAll('.check'));
    const ticks = rows.map(r => {
      const tk = r.querySelector('.tick');
      tk.textContent = '';
      const ic = makeIcon('x', 30, 'currentColor');
      while (ic.svg.firstChild) ic.svg.removeChild(ic.svg.firstChild);
      const pa = document.createElementNS(SVGNS, 'path');
      pa.setAttribute('d', 'M14 34 L27 47 L50 20');
      pa.setAttribute('pathLength', '1'); pa.setAttribute('fill', 'none');
      pa.setAttribute('stroke', 'currentColor'); pa.setAttribute('stroke-width', '7');
      pa.setAttribute('stroke-linecap', 'round'); pa.setAttribute('stroke-linejoin', 'round');
      pa.style.strokeDasharray = '1'; pa.style.strokeDashoffset = '1';
      ic.svg.appendChild(pa);
      tk.appendChild(ic.svg);
      return pa;
    });
    return { beat: b, spec, el, statNum, stampEl, iconObj, strikeEl, hls, rows, ticks };
  }
  for (const b of beats) {
    if (!b.card) continue;
    const front = buildCard(b.card, b);
    cards.push(front);
    if (b.card.flip) {
      const bk = buildCard(b.card.flip.back, b);
      bk.isBack = true;
      bk.front = front;
      front.back = bk;
      cards.push(bk);
    }
    if (b.card.split) {
      front.split = buildSplit(b.card.split, front);
    }
  }
  /* split-screen: two panels, a gold divider that moves */
  function buildSplit(sp, c) {
    const box = document.createElement('div');
    box.className = 'splitbox';
    const mk = (cls, d) => {
      const pn = document.createElement('div');
      pn.className = 'panel ' + cls;
      const lab = document.createElement('div');
      lab.className = 'plabel'; lab.textContent = d.label || '';
      const tx = document.createElement('div');
      tx.className = 'ptext'; tx.appendChild(richText(d.text || ''));
      pn.appendChild(lab); pn.appendChild(tx);
      return pn;
    };
    const a = mk('pa', sp.a), bb = mk('pb', sp.b);
    const div = document.createElement('div');
    div.className = 'divider';
    box.appendChild(a); box.appendChild(bb); box.appendChild(div);
    c.el.appendChild(box);
    c.el.classList.add('has-split');
    return { box, a, b: bb, div };
  }

  /* ---------- lower third sentences ---------- */
  const lower = document.getElementById('lower');
  const sentences = [];
  for (const b of beats) {
    if (!b.sentence) continue;
    const el = document.createElement('div');
    el.className = 'sentence';
    const words = wordsOf(b.sentence);
    const spans = [];
    words.forEach((w, i) => {
      const span = document.createElement('span');
      span.className = 'w' + (w.em ? ' em' : '');
      span.textContent = w.t;
      el.appendChild(span);
      spans.push(span);
      if (i < words.length - 1) el.appendChild(document.createTextNode(' '));
    });
    lower.appendChild(el);
    const wl = words.map(w => w.t.length + 1.5);
    const totW = wl.reduce((a, c) => a + c, 0);
    const speakStart = b.start + (b.speakStart != null ? b.speakStart : 0.2);
    const speakDur = b.voice != null ? b.voice : Math.max(0.6, b.duration - 0.6);
    let acc = 0;
    let wt;
    if (Array.isArray(b.wordTimes) && b.wordTimes.length === words.length) {
      /* توقيت مقاس من الصوت (qa_words/word_times) — ثواني من بداية البيت.
         ضمان تصاعدية صارمة: توقيتين متساويين بيخلّوا كلمتين يولّعوا مع بعض. */
      wt = b.wordTimes.map(t => b.start + Math.max(0, Number(t) || 0));
      for (let i = 1; i < wt.length; i++) {
        if (wt[i] <= wt[i - 1]) wt[i] = wt[i - 1] + 0.02;
      }
    } else {
      wt = wl.map(l => { const x = speakStart + (acc / totW) * speakDur; acc += l; return x; });
    }

    /* ---- مقاطع جمل بدل كلمة كلمة: ٢–٤ مقاطع للبيت، ٦–٨ كلمات للمقطع ---- */
    const CHUNK_MAX = 7;
    const chunks = [];
    let cur = [];
    for (let i = 0; i < words.length; i++) {
      cur.push(i);
      /* قطع عند نهاية العبارة المميزة بس — مش عند أول كلمة فيها، وإلا العبارة تتقسم
         على مقطعين ويطلع كابشن ناقص زي «الفيديو عندك.» (١٢ ديسمبر) */
      const emEnd = words[i].em && !(words[i + 1] && words[i + 1].em);
      const atBreak = /[.،؟!:؛]$/.test(words[i].t) || emEnd;
      /* ممنوع نقطع قبل بداية عبارة مميزة: «… من المستأجر مش» بيخلي «مش» معلّقة (١٢ ديسمبر) */
      const nextStartsEm = words[i + 1] && words[i + 1].em && !words[i].em;
      const insideEm = words[i].em && words[i + 1] && words[i + 1].em;
      if ((cur.length >= CHUNK_MAX && !nextStartsEm && !insideEm) || (atBreak && cur.length >= 3) || i === words.length - 1) {
        chunks.push(cur); cur = [];
      }
    }
    if (cur.length) chunks.push(cur);
    /* مقطع بكلمة واحدة شكله ضعيف على الشاشة — بندمجه في اللي قبله (قرار ١٢ ديسمبر) */
    for (let i = chunks.length - 1; i > 0; i--) {
      if (chunks[i].length < 2) { chunks[i - 1] = chunks[i - 1].concat(chunks[i]); chunks.splice(i, 1); }
    }
    const chunkInfo = chunks.map((idxs, ci) => {
      const start = wt[idxs[0]];
      const nextStart = ci + 1 < chunks.length ? wt[chunks[ci + 1][0]] : speakStart + speakDur;
      const end = Math.max(start + 0.5, nextStart - 0.02);
      const emIdx = idxs.find(i => words[i].em);
      return { idxs, start, end, em: emIdx != null ? emIdx : null };
    });
    sentences.push({ el, spans, words, wt, chunks: chunkInfo, start: b.start, end: b.end, h: 0 });
  }

  /* ---------- end card ---------- */
  const endEl = document.getElementById('endcard');
  const endParts = {};
  {
    const logo = document.createElement('div');
    logo.className = 'brandmark';
    const badge = document.createElement('img');
    badge.className = 'badge';
    badge.src = badgeSrc;
    logo.appendChild(badge);
    if (C.brand.wordmark && C.brand.wordmark.ar) {
      const ar = document.createElement('div');
      ar.className = 'ar';
      ar.textContent = C.brand.wordmark.ar;
      logo.appendChild(ar);
    }
    if (C.brand.wordmark && C.brand.wordmark.en) {
      const en = document.createElement('div');
      en.className = 'en';
      en.textContent = C.brand.wordmark.en;
      logo.appendChild(en);
    }
    endEl.appendChild(logo);
    endParts.logo = logo;

    const tag = document.createElement('div');
    tag.className = 'tagline';
    const tw = (C.end.tagline || '').trim().split(/\s+/);
    tw.forEach((w, i) => {
      if (i === tw.length - 1) {
        const u = document.createElement('span');
        u.className = 'u';
        u.textContent = w;
        tag.appendChild(u);
      } else {
        tag.appendChild(document.createTextNode(w + ' '));
      }
    });
    endEl.appendChild(tag);
    endParts.tag = tag;

    const btn = document.createElement('div');
    btn.className = 'btn';
    const label = document.createElement('span');
    label.textContent = C.end.button || '';
    const arrow = document.createElement('span');
    arrow.className = 'arrow';
    arrow.textContent = '←';
    btn.appendChild(label);
    btn.appendChild(arrow);
    endEl.appendChild(btn);
    endParts.btn = btn;

    const who = document.createElement('div');
    who.className = 'who';
    const name = document.createElement('div');
    name.className = 'name';
    name.textContent = C.end.name || '';
    who.appendChild(name);
    const metaEls = [];
    for (const line of (C.end.lines || [])) {
      const m = document.createElement('div');
      m.className = 'meta';
      const latin = /^[\x20-\x7E]+$/.test(line.trim());
      if (latin) {
        m.setAttribute('dir', 'ltr');
        m.textContent = line;
      } else {
        // keep digit runs (phone numbers) left-to-right inside RTL text
        const frag = document.createDocumentFragment();
        let last = 0;
        const re = /\d[\d\s-]*\d|\d/g;
        let mm;
        while ((mm = re.exec(line))) {
          if (mm.index > last) frag.appendChild(document.createTextNode(line.slice(last, mm.index)));
          const span = document.createElement('span');
          span.className = 'num';
          span.textContent = mm[0];
          frag.appendChild(span);
          last = re.lastIndex;
        }
        if (last < line.length) frag.appendChild(document.createTextNode(line.slice(last)));
        m.appendChild(frag);
      }
      who.appendChild(m);
      metaEls.push(m);
    }
    endEl.appendChild(who);
    endParts.who = who;
    endParts.metas = metaEls;

    if (C.end.disclaimer) {
      const d = document.createElement('div');
      d.className = 'disclaimer';
      d.textContent = C.end.disclaimer;
      endEl.appendChild(d);
      endParts.disc = d;
    }
  }

  /* ---------- background ---------- */
  const glow1 = document.getElementById('glow1');
  const glow2 = document.getElementById('glow2');

  /* ---------- frame renderer ---------- */
  const pillY = 0;
  const topdashEl = document.querySelector('.topdash');

  function renderFrame(f) {
    const t = f / FPS;

    /* background glow: slow drift, frozen while the end card holds */
    const tb = Math.min(t, END_START);
    glow1.style.transform =
      'translate(' + px(Math.sin(tb * 0.34) * 46).toFixed(2) + 'px,' +
      px(Math.cos(tb * 0.27) * 38).toFixed(2) + 'px)';
    glow2.style.transform =
      'translate(' + px(Math.sin(tb * 0.22 + 1.7) * 58).toFixed(2) + 'px,' +
      px(Math.cos(tb * 0.19 + 0.6) * 30).toFixed(2) + 'px)';

    /* moving progress line with a dot at its end */
    if (SPEC) {
      const pr = clamp01(t / TOTAL);
      topdashEl.style.width = (px(30) + pr * (W * 0.5 - px(30))).toFixed(2) + 'px';
    }

    /* audience pill (hook only) */
    if (hasPill && hookStart !== null && t >= hookStart && t < hookEnd) {
      const pin = easeOut(clamp01((t - hookStart - 0.20) / 0.38));
      const pout = 1 - easeOut(clamp01((t - (hookEnd - 0.30)) / 0.30));
      pillEl.style.display = 'flex';
      pillEl.style.opacity = (pin * pout).toFixed(4);
      pillEl.style.transform = 'translate(-50%, ' + px((1 - pin) * 16).toFixed(2) + 'px)';
    } else {
      pillEl.style.display = 'none';
    }

    /* cards: fade + slight scale in, slow zoom while held, fade out */
    for (const c of cards) {
      const b = c.beat;
      const endT = c.spec.keepUntil != null ? beats[c.spec.keepUntil].end : b.end;
      if (t >= b.start && t <= endT) {
        const dur = b.end - b.start;
        const pin = easeOut(clamp01((t - b.start) / 0.45));
        const pout = 1 - easeOut(clamp01((t - (endT - 0.35)) / 0.35));
        const zoom = 1 + (SPEC ? 0.02 : 0.035) * clamp01((t - b.start) / dur);
        const scale = (0.965 + 0.035 * pin) * zoom;
        let op = pin * pout;
        let rot = '';
        const fl = (c.spec.flip || (c.isBack && c.front.spec.flip)) ;
        if (c.back || c.isBack) {
          const fd = (c.isBack ? c.front.spec.flip : c.spec.flip);
          const at = b.start + (fd.at != null ? fd.at : dur * 0.45);
          const q = clamp01((t - at) / 0.5);
          if (!c.isBack) {
            const ang = q < 0.5 ? easeIn(q * 2) * 90 : 90;
            if (q >= 0.5) op = 0;
            rot = ' perspective(' + px(2600).toFixed(0) + 'px) rotateY(' + ang.toFixed(2) + 'deg)';
          } else {
            const ang = q > 0.5 ? -90 + easeOut((q - 0.5) * 2) * 90 : -90;
            if (q <= 0.5) op = 0;
            rot = ' perspective(' + px(2600).toFixed(0) + 'px) rotateY(' + ang.toFixed(2) + 'deg)';
          }
        }
        c.el.style.display = 'block';
        c.el.style.opacity = op.toFixed(4);
        const slideX = c.spec.slide ? (1 - easeOut(clamp01((t - b.start) / 0.5))) * 1400 : 0;
        const offY = c.spec.y || 0;
        const offX = c.spec.x || 0;
        /* دخول الكارت: من تحت + fade، وKen Burns بطيء ١٠٠٪→١٠٤٪ خلال ظهوره */
        const enterP = easeOut(clamp01((t - b.start) / 0.35));
        const enterY = (1 - enterP) * px(46);
        const lifeP = clamp01((t - b.start) / Math.max(0.6, b.end - b.start));
        const kb = 1 + 0.04 * lifeP;
        c.el.style.transform = 'translate(-50%, -50%) translate(' + (px(slideX) + px(offX)).toFixed(2) + 'px,' + (px(offY) + enterY).toFixed(2) + 'px) scale(' + (scale * kb).toFixed(5) + ')' + rot;

        if (c.statNum) {
          const target = c.spec.stat.value;
          const s0 = b.start + 0.35;
          const cd = Math.min(1.6, Math.max(0.6, dur - 0.7));
          const p = clamp01((t - s0) / cd);
          const v = p >= 1 ? target : Math.round(target * easeOut(p));
          c.statNum.textContent = arabicNumber(v);
        }
        const t0 = t - b.start;
        if (c.strikeEl) {
          const p = easeInOut(clamp01((t0 - (c.spec.strikeAt != null ? c.spec.strikeAt : 0.6)) / 0.4));
          c.strikeEl.style.transform = 'scaleX(' + p.toFixed(4) + ')';
          c.strikeEl.style.opacity = p > 0 ? '1' : '0';
        }
        if (c.stampEl) {
          if (SPEC) {
            /* the stamp drops from above, lands with a short shake */
            const st = c.spec.stampAt != null ? c.spec.stampAt : 0.95;
            const fall = clamp01((t0 - st) / 0.18);
            const land = t0 - st - 0.18;
            const shake = land > 0 && land < 0.35 ? Math.sin(land * 60) * (1 - land / 0.35) * 9 : 0;
            const shakeY = land > 0 && land < 0.35 ? Math.cos(land * 52) * (1 - land / 0.35) * 5 : 0;
            c.stampEl.style.opacity = fall > 0 ? '1' : '0';
            c.stampEl.style.transform = 'translate(' + px(shake).toFixed(2) + 'px,' +
              px(-(1 - easeIn(fall)) * 520 + shakeY).toFixed(2) + 'px) rotate(-9deg) scale(' + (1.12 - 0.12 * fall).toFixed(4) + ')';
          } else {
            const p = easeOut(clamp01((t - b.start - 0.75) / 0.20));
            c.stampEl.style.opacity = p.toFixed(4);
            c.stampEl.style.transform = 'rotate(-9deg) scale(' + (1.3 - 0.3 * p).toFixed(4) + ')';
          }
        }
        if (c.iconObj) {
          drawPaths(c.iconObj.paths, clamp01((t0 - (c.spec.iconAt != null ? c.spec.iconAt : 0.25)) / 0.9));
        }
        if (c.hls.length) {
          c.hls.forEach((h, i) => {
            const hs = c.spec.hlTimes && c.spec.hlTimes[i] != null ? c.spec.hlTimes[i] : (c.spec.hlAt != null ? c.spec.hlAt : 0.9) + i * 0.6;
            const p = easeInOut(clamp01((t0 - hs) / 0.7));
            h.style.backgroundSize = (p * 100).toFixed(2) + '% 100%';
          });
        }
        if (c.rows.length) {
          c.rows.forEach((r, i) => {
            const st = (c.spec.rowAt != null ? c.spec.rowAt : 0.3) + i * (c.spec.rowGap != null ? c.spec.rowGap : 0.45);
            const p = easeOut(clamp01((t0 - st) / 0.38));
            r.style.opacity = p.toFixed(4);
            r.style.transform = 'translateX(' + px((1 - p) * -60).toFixed(2) + 'px)';
            c.ticks[i].style.strokeDashoffset = (1 - easeOut(clamp01((t0 - st - 0.25) / 0.35))).toFixed(4);
          });
        }
        if (c.split) {
          const d0 = c.spec.split.at != null ? c.spec.split.at : 1.0;
          const p = easeInOut(clamp01((t0 - d0) / 0.7));
          const d = 1 - 0.5 * p;                 // divider's distance from the right edge
          c.split.b.style.clipPath = 'inset(0 ' + (d * 100).toFixed(3) + '% 0 0)';
          c.split.div.style.right = (d * 100).toFixed(3) + '%';
          c.split.a.style.paddingLeft = ((1 - d) * 100).toFixed(3) + '%';
          c.split.b.style.paddingRight = (d * 100).toFixed(3) + '%';
          c.split.div.style.opacity = p > 0 ? '1' : '0';
        }
      } else {
        c.el.style.display = 'none';
      }
    }

    /* sentences: current one staggered in, previous one fades to grey and lifts */
    let cur = -1;
    for (let i = 0; i < sentences.length; i++) if (t >= sentences[i].start) cur = i;
    /* a sentence belongs to its beat: when that beat ends the lower third clears,
       so cards that carry no sentence of their own do not sit under a stale line.
       content.holdSentence brings back the old keep-it-until-the-next-line behaviour. */
    const clearP = (cur < 0 || HOLD_SENTENCE) ? 0 : clamp01((t - sentences[cur].end) / 0.30);
    const clearMul = 1 - easeOut(clearP);
    if (clearP >= 1) cur = -1;
    for (let i = 0; i < sentences.length; i++) {
      const sn = sentences[i];
      if (t < sn.start) { sn.el.style.display = 'none'; continue; }
      sn.el.style.display = 'block';
      if (i === cur) {
        sn.el.classList.remove('prev');
        const pin = easeOut(clamp01((t - sn.start) / 0.30));
        sn.el.style.opacity = (pin * clearMul).toFixed(4);
        sn.el.style.transform = 'translate(-50%, 0px) scale(1)';
        /* مقطع واحد بس على الشاشة في أي لحظة، بكلمة مفتاحية ذهبية وتكبير خفيف */
        let active = -1;
        if (SPEC && sn.chunks) {
          for (let ci = 0; ci < sn.chunks.length; ci++) {
            if (t >= sn.chunks[ci].start && t < sn.chunks[ci].end) { active = ci; break; }
          }
          const done = active < 0 && sn.chunks.length && t >= sn.chunks[sn.chunks.length - 1].end;
          const show = active >= 0 ? active : (done ? sn.chunks.length - 1 : -1);
          for (let j = 0; j < sn.spans.length; j++) {
            const inChunk = show >= 0 && sn.chunks[show].idxs.indexOf(j) >= 0;
            const sp = sn.spans[j];
            sp.style.display = inChunk ? 'inline-block' : 'none';
            if (!inChunk) continue;
            const c0 = sn.chunks[show];
            const pin = easeOut(clamp01((t - c0.start) / 0.26));
            const isEm = j === c0.em;
            sp.style.opacity = pin.toFixed(4);
            sp.style.transform = 'translateY(' + px((1 - pin) * 24).toFixed(2) + 'px) scale(' +
              (isEm ? (0.96 + 0.04 * pin).toFixed(4) : '1') + ')';
            if (isEm) sp.style.color = mixHex(SPEC_INK, SPEC_GOLD_TXT, clamp01((t - c0.start) / 0.18));
            else sp.style.color = '';
          }
        }
        for (let j = 0; j < sn.spans.length && !SPEC; j++) {
          {
            const p = easeOut(clamp01((t - sn.start - 0.06 - j * 0.045) / 0.30));
            sn.spans[j].style.opacity = p.toFixed(4);
            sn.spans[j].style.transform = 'translateY(' + px((1 - p) * 16).toFixed(2) + 'px)';
          }
        }
      } else if (i === cur - 1 && !SPEC) {
        sn.el.classList.add('prev');
        const p = easeOut(clamp01((t - sentences[cur].start) / 0.45));
        const up = -(sentences[cur].h + px(30));
        sn.el.style.opacity = ((0.55 + 0.35 * p) * clearMul).toFixed(4);
        sn.el.style.transform =
          'translate(-50%, ' + (up * p).toFixed(2) + 'px) scale(' + (1 - 0.06 * p).toFixed(4) + ')';
        for (const sp of sn.spans) { sp.style.opacity = 1; sp.style.transform = 'translateY(0px)'; if (SPEC) sp.style.color = ''; }
      } else {
        sn.el.style.display = 'none';
      }
    }
    /* the lower third clears away as the end card arrives */
    const lowerOut = clamp01((t - END_START) / 0.30);
    lower.style.opacity = (1 - easeOut(lowerOut)).toFixed(4);
    lower.style.display = t >= END_START + 0.30 ? 'none' : 'block';

    /* end card: sequential settle, then completely static */
    if (t >= END_START) {
      const eo = t - END_START;
      endEl.style.display = 'flex';
      const p1 = easeOut(clamp01((eo - 0.10) / 0.50));
      endParts.logo.style.opacity = p1.toFixed(4);
      endParts.logo.style.transform = 'scale(' + (0.94 + 0.06 * p1).toFixed(4) + ')';
      const p2 = easeOut(clamp01((eo - 0.35) / 0.45));
      endParts.tag.style.opacity = p2.toFixed(4);
      endParts.tag.style.transform = 'translateY(' + px((1 - p2) * 18).toFixed(2) + 'px)';
      const p3 = easeOut(clamp01((eo - 0.70) / 0.40));
      endParts.btn.style.opacity = p3.toFixed(4);
      endParts.btn.style.transform =
        'translateY(' + px((1 - p3) * 16).toFixed(2) + 'px) scale(' + (0.97 + 0.03 * p3).toFixed(4) + ')';
      const p4 = easeOut(clamp01((eo - 0.95) / 0.45));
      endParts.who.style.opacity = p4.toFixed(4);
      endParts.who.style.transform = 'translateY(' + px((1 - p4) * 16).toFixed(2) + 'px)';
      if (endParts.disc) {
        const p5 = easeOut(clamp01((eo - 1.15) / 0.45));
        endParts.disc.style.opacity = p5.toFixed(4);
      }
    } else {
      endEl.style.display = 'none';
    }
  }

  /* ---------- boot ---------- */
  async function boot() {
    try {
      await document.fonts.load('700 60px Cairo', 'مِداد نموذج');
      await document.fonts.load('400 60px Cairo', 'مِداد نموذج');
      await document.fonts.load('800 60px Cairo', '١٢٣');
      await document.fonts.load('600 60px PlexAr', 'مِداد');
      await document.fonts.load('600 40px Inter', 'MEDAD');
      await document.fonts.ready;
    } catch (e) { /* keep going; the assert below reports it */ }

    const logo = document.getElementById('logoBadge');
    if (!logo.complete) await new Promise(r => { logo.onload = r; logo.onerror = r; });

    // measure sentence heights at scale 1 for the stacking offset
    for (const sn of sentences) {
      sn.el.style.display = 'block';
      sn.el.style.visibility = 'hidden';
      sn.el.style.opacity = '0';
      sn.h = sn.el.offsetHeight;
      sn.el.style.display = 'none';
      sn.el.style.visibility = 'visible';
    }

    /* ---- captions: 3 lines max, type shrinks instead of growing into the card ---- */
    const capMaxH = Math.round(px(3) * 1.4 * parseFloat(getComputedStyle(sentences[0] ? sentences[0].el : document.body).fontSize || 62) || px(3 * 1.4 * 62));
    for (const sn of sentences) {
      sn.el.style.display = 'block';
      sn.el.style.visibility = 'hidden';
      sn.el.style.opacity = '0';
      const base = parseFloat(getComputedStyle(sn.el).fontSize);
      let f = 1;
      while (sn.el.offsetHeight > capMaxH && f > 0.7) {
        f -= 0.04;
        sn.el.style.fontSize = (base * f).toFixed(2) + 'px';
        sn.h = sn.el.offsetHeight;
      }
      sn.h = sn.el.offsetHeight;
      sn.el.style.display = 'none';
      sn.el.style.visibility = 'visible';
    }

    /* ---- fit: a card never enters the caption zone and never gets cut off ----
       The caption area is reserved (per card: the tallest caption shown while it is up).
       If the card is too tall, its type shrinks step by step until it fits. */
    const zr = cardZone.getBoundingClientRect();    /* حدود الأمان من التصميم نفسه (spec.css): مفيش حاجة مهمة في أعلى ٨٪ ولا أسفل ١٤٪ */    const safeTop = H * (H > W ? 0.08 : 0.05);    const safeBottom = H * (H > W ? 0.86 : 0.90);    const overflows = [];
    const lowerBottom = H - lower.getBoundingClientRect().bottom;   // px from the stage bottom to the caption baseline
    const fitLog = [];
    for (const c of cards) {
      const b = c.beat;
      const endT = c.spec.keepUntil != null ? beats[c.spec.keepUntil].end : b.end;
      let capH = 0;
      for (const sn of sentences) if (sn.start >= b.start - 0.001 && sn.start < endT - 0.001) capH = Math.max(capH, sn.h);
      const maxBottom = H - lowerBottom - capH - px(30);
      const centerY = zr.top + zr.height / 2 + px(c.spec.y || 0);
      const el = c.el;
      el.style.display = 'block'; el.style.opacity = '0'; el.style.transform = 'none';
      const texts = Array.from(el.querySelectorAll('.ctitle,.cline,.check,.csrc,.cnote,.hero,.warn,.ptext'));
      const base = texts.map(n => parseFloat(getComputedStyle(n).fontSize));
      let f = 1;
      const avail = () => 2 * Math.min(centerY - zr.top + px(40), maxBottom - centerY);
      let guard = 0;
      while (el.offsetHeight > avail() && f > 0.62 && guard++ < 30) {
        f -= 0.03;
        texts.forEach((n, i) => { n.style.fontSize = (base[i] * f).toFixed(2) + 'px'; });
      }
      fitLog.push({ beat: beats.indexOf(b), h: Math.round(el.offsetHeight), avail: Math.round(avail()), f: +f.toFixed(2), capH: Math.round(capH) });      /* ---- بوابة البوكس الحقيقي ---- بنقيس الكارت في نفس وضع الرندر (متوسّط على نقطة الارتكاز)، مش في وضعه الساكن، وبنقارنه بحدود الأمان وبأعلى الكابشن. */      const keep = el.style.transform;      el.style.transform = 'translate(-50%, -50%) translate(' + px(c.spec.x || 0) + 'px,' + px(c.spec.y || 0) + 'px)';      const rr = el.getBoundingClientRect();      el.style.transform = keep;      const limitBottom = Math.min(safeBottom, maxBottom);      if (rr.top < safeTop - 1 || rr.bottom > limitBottom + 1) {        overflows.push({ beat: beats.indexOf(b), top: Math.round(rr.top), bottom: Math.round(rr.bottom),                         safeTop: Math.round(safeTop), limitBottom: Math.round(limitBottom), f: +f.toFixed(2),                         chars: (texts.map(n => n.textContent).join(' ') || '').length });      }
      el.style.display = 'none'; el.style.opacity = '';
    }
    window.__fit = fitLog;

    /* ---- layout boxes: بوكسات النص الحقيقية من الرندر نفسه ----
       البوابة بتقارنها: كارت فوق، ترجمة تحت، مسافة أمان بينهم، وكل حاجة جوه المنطقة الآمنة. */
    const stageEl = document.getElementById('stage');
    const sr = stageEl.getBoundingClientRect();
    const boxOf = (el) => {
      const r = el.getBoundingClientRect();
      return {top: Math.round(r.top - sr.top), bottom: Math.round(r.bottom - sr.top),
              left: Math.round(r.left - sr.left), right: Math.round(r.right - sr.left)};
    };
    const layout = [];
    for (const c of cards) {
      const b = c.beat;
      const endT = c.spec.keepUntil != null ? beats[c.spec.keepUntil].end : b.end;
      c.el.style.display = 'block'; c.el.style.opacity = '0'; c.el.style.transform = 'none';
      const cardBox = boxOf(c.el);
      const caps = [];
      for (const sn of sentences) {
        if (sn.start >= b.start - 0.001 && sn.start < endT - 0.001) {
          sn.el.style.display = 'block'; sn.el.style.visibility = 'visible'; sn.el.style.opacity = '1';
          caps.push(boxOf(sn.el));
          sn.el.style.display = 'none';
        }
      }
      c.el.style.display = 'none'; c.el.style.opacity = '';
      layout.push({beat: beats.indexOf(b), card: cardBox, captions: caps});
    }
    window.__layout = layout;

    window.__info = {
      fontReady: document.fonts.check('700 60px Cairo'),
      plexReady: document.fonts.check('600 60px PlexAr'),
      interReady: document.fonts.check('600 40px Inter'),
      frames: FRAMES,
      fps: FPS,
      total: TOTAL,
      width: W,
      height: H,
      sentences: sentences.map(sn => sn.h),
      layout: window.__layout,
      fit: window.__fit,      overflow: overflows,
      logoLoaded: logo.naturalWidth > 0,
      logoNatural: logo.naturalWidth + 'x' + logo.naturalHeight
    };
    renderFrame(0);
    window.__renderFrame = renderFrame;
    window.__ready = true;
  }

  window.renderFrame = renderFrame;
  boot();
})();
