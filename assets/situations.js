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
    var ul = el("ul", "sit-docs");
    s.docs.forEach(function (d) { ul.appendChild(el("li", "", d)); });
    root.appendChild(ul);
    root.appendChild(el("p", "sit-note", "أسماء المستندات فقط. لا ترسل أي ورقة أو معلومة سرية قبل الاتفاق على الملف."));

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
