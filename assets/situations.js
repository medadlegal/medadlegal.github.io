/* مِداد — «اعرف موقفك»
   الزائر يختار موقفه، يجيب ٣-٤ أسئلة، ويطلع بمقال يشرح حالته + الأداة المناسبة + المستندات.
   مفيش أي حكم قانوني على حالته: النتيجة بتوجّه للمقال والأداة بس.
   كل الحالات والأسئلة في /assets/situations.json — إضافة حالة سابعة مش محتاجة كود. */
(function () {
  "use strict";
  var root = document.getElementById("sitApp");
  if (!root) { return; }

  var state = { data: null, situation: null, answers: {}, step: 0 };

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) { e.className = cls; }
    if (text) { e.textContent = text; }
    return e;
  }

  function clear() { while (root.firstChild) { root.removeChild(root.firstChild); } }

  function renderIntro() {
    clear();
    var intro = el("p", "sit-intro", state.data.intro);
    root.appendChild(intro);

    var list = el("div", "sit-pick");
    state.data.situations.forEach(function (s) {
      var b = el("button", "sit-card");
      b.type = "button";
      b.appendChild(el("span", "sit-card-label", s.label));
      b.appendChild(el("span", "sit-card-go", "←"));
      b.addEventListener("click", function () {
        state.situation = s; state.answers = {}; state.step = 0;
        renderQuestion();
        root.scrollIntoView({ block: "start", behavior: "smooth" });
      });
      list.appendChild(b);
    });
    root.appendChild(list);
  }

  function renderQuestion() {
    clear();
    var s = state.situation;
    var q = s.questions[state.step];

    var bar = el("div", "sit-progress");
    bar.appendChild(el("span", "sit-step", "سؤال " + (state.step + 1) + " من " + s.questions.length));
    var back = el("button", "sit-back", "رجوع");
    back.type = "button";
    back.addEventListener("click", function () {
      if (state.step === 0) { renderIntro(); } else { state.step -= 1; renderQuestion(); }
    });
    bar.appendChild(back);
    root.appendChild(bar);

    root.appendChild(el("h2", "sit-q", q.text));

    var opts = el("div", "sit-opts");
    q.options.forEach(function (o) {
      var b = el("button", "sit-opt", o.label);
      b.type = "button";
      b.addEventListener("click", function () {
        state.answers[q.id] = o.value;
        if (state.step + 1 < s.questions.length) {
          state.step += 1; renderQuestion();
        } else {
          renderResult();
        }
      });
      opts.appendChild(b);
    });
    root.appendChild(opts);
  }

  function renderResult() {
    clear();
    var s = state.situation;

    root.appendChild(el("h2", "sit-q", "ما يخص موقفك"));
    root.appendChild(el("p", "sit-lead", "هذه صفحات تشرح حالتك بالتفصيل. اقرأها أولًا، ثم احجز إذا كنت تحتاج رأيًا في أوراقك."));

    var arts = el("div", "sit-arts");
    s.articles.forEach(function (a) {
      var link = el("a", "sit-art");
      link.href = a.href;
      link.appendChild(el("span", "sit-art-t", a.title));
      link.appendChild(el("span", "sit-art-go", "اقرأ ←"));
      arts.appendChild(link);
    });
    root.appendChild(arts);

    if (s.tool) {
      var tool = el("a", "sit-tool");
      tool.href = s.tool.href;
      tool.appendChild(el("span", "", s.tool.title));
      tool.appendChild(el("span", "sit-art-go", "افتح الأداة ←"));
      root.appendChild(tool);
    }

    root.appendChild(el("h3", "sit-h3", "المستندات التي تحتاجها"));
    var ul = el("ul", "sit-docs sit-check");
    var boxes = [];
    s.docs.forEach(function (d, i) {
      var li = el("li", "");
      var cb = document.createElement("input");
      cb.type = "checkbox"; cb.checked = true; cb.id = "sitdoc-" + i;
      var lab = el("label", "", d);
      lab.setAttribute("for", "sitdoc-" + i);
      li.appendChild(cb); li.appendChild(lab); ul.appendChild(li);
      boxes.push({ box: cb, name: d });
    });
    root.appendChild(ul);

    var wa = el("a", "btn btn-o sit-wa", "أرسل القائمة على واتساب");
    wa.target = "_blank";
    wa.rel = "noopener";
    function waHref() {
      var chosen = boxes.filter(function (b) { return b.box.checked; }).map(function (b) { return b.name; });
      var lines = ["موقفي: " + s.label, "", "المستندات التي أحتاجها:"];
      if (chosen.length) { chosen.forEach(function (d) { lines.push("- " + d); }); }
      else { lines.push("(لم أحدد مستندات بعد)"); }
      lines.push("", "من صفحة «اعرف موقفك» — مِداد للمحاماة");
      return "https://wa.me/201035718878?text=" + encodeURIComponent(lines.join("\n"));
    }
    wa.href = waHref();
    boxes.forEach(function (b) { b.box.addEventListener("change", function () { wa.href = waHref(); }); });
    root.appendChild(wa);

    root.appendChild(el("p", "sit-note", "أسماء المستندات فقط. لا ترسل أي ورقة أو معلومة سرية قبل الاتفاق على الملف."));

    if (s.forms && s.forms.length) {
      root.appendChild(el("h3", "sit-h3", "نماذج جاهزة للطباعة"));
      var fw = el("div", "sit-arts");
      s.forms.forEach(function (f) {
        var link = el("a", "sit-art");
        link.href = f.href;
        link.appendChild(el("span", "sit-art-t", f.title));
        link.appendChild(el("span", "sit-art-go", "اطبع ←"));
        fw.appendChild(link);
      });
      root.appendChild(fw);
      root.appendChild(el("p", "sit-note", "نموذج للاسترشاد. راجعه مع محامٍ قبل الاستخدام، والنموذج لا يغني عن استشارة."));
    }

    var cta = el("div", "sit-cta");
    var book = el("a", "btn btn-g", "احجز استشارة");
    book.href = "/book/";
    cta.appendChild(book);
    var again = el("button", "btn btn-o", "موقف آخر");
    again.type = "button";
    again.addEventListener("click", renderIntro);
    cta.appendChild(again);
    root.appendChild(cta);

    root.appendChild(el("p", "sit-disclaimer", state.data.disclaimer));
  }

  fetch("/assets/situations.json", { credentials: "same-origin" })
    .then(function (r) { return r.json(); })
    .then(function (d) { state.data = d; renderIntro(); })
    .catch(function () {
      clear();
      root.appendChild(el("p", "sit-note", "تعذّر تحميل الحالات. حدّث الصفحة."));
    });
})();
