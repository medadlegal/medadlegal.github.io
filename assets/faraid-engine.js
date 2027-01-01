
/* ============================================================
   حاسبة الميراث — مِداد للمحاماة (medadlegal.github.io)
   حقوق النشر © 2026 مِداد للمحاماة — محمود هشام محمود أبو الفضل.
   كل الحقوق محفوظة. الكود ده مكتوب لصفحات مِداد ومش مبني على كود
   أي مكتبة تانية، ولا يجوز نسخه أو إعادة توزيعه بدون إذن كتابي.
   المرجع: قانون المواريث المصري 77 لسنة 1943، وقانون الوصية 71 لسنة 1946 (م 76).
   ============================================================ */
(function (root) {
  'use strict';

  // ---------- كسور دقيقة ----------
  function gcd(a, b) { a = Math.abs(a); b = Math.abs(b); while (b) { var t = a % b; a = b; b = t; } return a || 1; }
  function F(n, d) { d = d === undefined ? 1 : d; if (d < 0) { n = -n; d = -d; } var g = gcd(n, d); return { n: n / g, d: d / g }; }
  function add(a, b) { return F(a.n * b.d + b.n * a.d, a.d * b.d); }
  function sub(a, b) { return F(a.n * b.d - b.n * a.d, a.d * b.d); }
  function mul(a, b) { return F(a.n * b.n, a.d * b.d); }
  function div(a, b) { return F(a.n * b.d, a.d * b.n); }
  function cmp(a, b) { var x = a.n * b.d, y = b.n * a.d; return x < y ? -1 : x > y ? 1 : 0; }
  function ZERO() { return F(0, 1); }
  function isZero(a) { return a.n === 0; }
  function pct(a) { return Math.round((a.n / a.d) * 10000) / 100; }
  function label(f) { return f.d === 1 ? String(f.n) : f.n + '/' + f.d; }

  // ---------- الحالات ----------
  var ART = {
    order: { a: 'م 4', t: 'يؤدى من التركة بالترتيب: تجهيز الميت، ثم ديونه، ثم ما أوصى به في الحد الذي تنفذ فيه الوصية، ويوزع الباقي على الورثة.' },
    husband: { a: 'م 11', t: 'للزوج النصف عند عدم الولد وولد الابن وإن نزل، والربع مع الولد أو ولد الابن وإن نزل.' },
    wife: { a: 'م 11', t: 'للزوجة أو الزوجات الربع عند عدم الولد وولد الابن وإن نزل، والثمن مع الولد أو ولد الابن وإن نزل.' },
    fatherSix: { a: 'م 9', t: 'للأب فرض السدس إذا وجد للميت ولد أو ولد ابن وإن نزل.' },
    fatherResidue: { a: 'م 17', t: 'الأب من العصبة بالنفس، وجهة الأبوة بعد البنوة، فيأخذ الباقي بعد أصحاب الفروض.' },
    fatherWithDaughter: { a: 'م 21', t: 'إذا اجتمع الأب أو الجد مع البنت أو بنت الابن وإن نزل استحق السدس فرضًا والباقي بطريق التعصيب.' },
    motherSix: { a: 'م 14', t: 'للأم فرض السدس مع الولد أو ولد الابن وإن نزل أو مع اثنين أو أكثر من الإخوة والأخوات.' },
    motherThird: { a: 'م 14', t: 'للأم الثلث في غير هذه الأحوال.' },
    motherUmar: { a: 'م 14', t: 'إذا اجتمعت الأم مع أحد الزوجين والأب فقط كان لها ثلث ما بقي بعد فرض الزوج.' },
    grandmother: { a: 'م 14', t: 'للجدة أو الجدات السدس، ويقسم بينهن على السواء لا فرق بين ذات قرابة وذات قرابتين.' },
    daughters: { a: 'م 12', t: 'للواحدة من البنات فرض النصف، وللاثنتين فأكثر الثلثان.' },
    daughtersWithSons: { a: 'م 19', t: 'البنات مع الأبناء عصبة بالغير، ويكون الإرث بينهم للذكر مثل حظ الأنثيين.' },
    fullSisters: { a: 'م 13', t: 'للواحدة من الأخوات الشقيقات فرض النصف، وللاثنتين فأكثر الثلثان.' },
    paternalSisters: { a: 'م 13', t: 'وللأخوات لأب الفرض المتقدم ذكره عند عدم وجود أخت شقيقة، ولهن واحدة أو أكثر السدس مع الأخت الشقيقة.' },
    maternal: { a: 'م 10', t: 'لأولاد الأم فرض السدس للواحد، والثلث للاثنين فأكثر، ذكورهم وإناثهم في القسمة سواء.' },
    asabaSons: { a: 'م 16، م 19', t: 'ما بقي بعد الفروض للعصبة من النسب، والبنون والبنات عصبة بالغير للذكر مثل حظ الأنثيين.' },
    asabaBrothers: { a: 'م 16، م 19', t: 'الإخوة الأشقاء أو لأب عصبة بالنفس، ومعهم أخواتهم عصبة بالغير للذكر مثل حظ الأنثيين.' },
    asabaSistersWithDaughter: { a: 'م 20', t: 'الأخوات لأبوين أو لأب مع البنات عصبة مع الغير، ولهن الباقي من التركة بعد الفروض.' },
    awl: { a: 'م 15', t: 'إذا زادت أنصباء أصحاب الفروض على التركة قسمت بينهم بنسبة أنصبائهم في الإرث.' },
    radd: { a: 'م 30', t: 'إذا لم تستغرق الفروض التركة ولم توجد عصبة من النسب رد الباقي على غير الزوجين من أصحاب الفروض بنسبة فروضهم.' },
    raddSpouse: { a: 'م 30', t: 'ويرد باقي التركة إلى أحد الزوجين إذا لم يوجد عصبة من النسب أو أحد أصحاب الفروض النسبية أو أحد ذوي الأرحام.' },
    hijbFullSister: { a: 'م 28', t: 'يحجب الأخت لأبوين كل من الابن وابن الابن وإن نزل والأب.' },
    hijbPaternal: { a: 'م 29', t: 'يحجب الأخت لأب كل من الأب والابن وابن الابن وإن نزل، كما يحجبها الأخ لأبوين والأخت لأبوين إذا كانت عصبة مع غيرها، والأختان لأبوين إذا لم يوجد أخ لأب.' },
    hijbMaternal: { a: 'م 26', t: 'يحجب أولاد الأم كل من الأب والجد الصحيح وإن علا وولد الابن وإن نزل.' },
    grandDaughters: { a: 'م 12', t: 'لبنات الابن الفرض المتقدم ذكره (النصف للواحدة والثلثان للاثنتين فأكثر) عند عدم وجود بنت أو بنت ابن أعلى منهن درجة.' },
    grandDaughtersSix: { a: 'م 12', t: 'ولبنات الابن واحدة أو أكثر السدس مع البنت أو بنت الابن الأعلى درجة.' },
    hijbGrandDaughter: { a: 'م 27', t: 'يحجب كل من الابن وابن الابن وإن نزل بنت الابن التي تكون أنزل منه درجة، ويحجبها أيضًا بنتان أو بنتا ابن أعلى منهما درجة ما لم يكن معها من يعصبها طبقًا للمادة 19.' },
    asabaGrandSons: { a: 'م 19', t: 'بنات الابن وإن نزل مع أبناء الابن وإن نزل عصبة بالغير، ويكون الإرث بينهم للذكر مثل حظ الأنثيين.' },
    pregnant: { a: 'م 42، 43', t: 'إذا كان في حمل مستحق للإرث يوقف للحمل أوفر النصيبين على تقدير أنه ذكر أو أنثى، ولا تتم القسمة النهائية إلا بعد ولادته حيًا في المدة القانونية.' },
    missing: { a: 'م 45', t: 'الوارث المفقود يوقف نصيبه حتى تتحقق حياته أو وفاته، فتعطى الأنصبة على التقدير الأقل لكل وارث ويوقف الباقي لحين التحقق.' },
    religion: { a: 'م 6', t: 'لا توريث مع اختلاف الدين بين الميت والوارث. والقانون 77 لسنة 1943 هو اللي بيحكم التركة لكل المصريين، فمفيش قسمة مختلفة لغير المسلمين، والفرق بس في اختلاف الدين بين الوارث والميت.' },
    arhamSecond: { a: 'م 33، 38', t: 'الصنف الثاني من ذوي الأرحام، وهم الجد غير الصحيح والجدة غير الصحيحة وإن علا، أولاهم بالميراث أقربهم إلى الميت درجة، فإن استووا في الدرجة قدم من كان يدلي بصاحب فرض، وإن اتحدوا في حيز القرابة اشتركوا، وإن اختلفوا في الحيز فالثلثان لقرابة الأب والثلث لقرابة الأم، وفيهم للذكر مثل حظ الأنثيين.' },
    arhamThird: { a: 'م 34، 38', t: 'الصنف الثالث من ذوي الأرحام، وهم أولاد الإخوة والأخوات وبناتهم وإن نزلوا، أولاهم أقربهم درجة، فإن استووا وكان فيهم ولد عاصب فهو أولى من ولد ذي الرحم، وإلا قدم أقواهم قرابة للميت: فمن كان أصله لأبوين فهو أولى ممن كان أصله لأب، ومن كان أصله لأب فهو أولى ممن كان أصله لأم، فإن اتحدوا في الدرجة وقوة القرابة اشتركوا في الإرث، وفيهم للذكر مثل حظ الأنثيين.' },
    uncles: { a: 'م 17، 18', t: 'للعصبة بالنفس جهات أربع مقدم بعضها على بعض: البنوة، ثم الأبوة، ثم الإخوة، ثم العمومة، وتشمل أعمام الميت وأعمام أبيه وأعمام جده الصحيح وإن علا وأبناء من ذكروا. وإذا اتحدت العصبة في الجهة كان المستحق للإرث أقربهم درجة إلى الميت، فإذا اتحدوا في الجهة والدرجة كان التقديم بالقوة، فإذا اتحدوا في الجهة والدرجة والقوة كان الإرث بينهم على السواء.' },
    arhamFourth: { a: 'م 35، 38', t: 'الطائفة الأولى من الصنف الرابع، وهم أعمام الميت وعماته وأخواله وخالاته، إذا انفرد فريق الأب أو فريق الأم قدم أقواهم قرابة، وعند اجتماع الفريقين يكون الثلثان لقرابة الأب والثلث لقرابة الأم، ويقسم نصيب كل فريق على النحو المتقدم، وفيهم للذكر مثل حظ الأنثيين.' },
    arham: { a: 'م 31، 32، 38', t: 'إذا لم يوجد أحد من العصبة بالنسب ولا أحد من ذوي الفروض النسبية كانت التركة أو الباقي منها لذوي الأرحام، وأولاهم الصنف الأول: أولاد البنات وإن نزلوا وأولاد بنات الابن وإن نزل، والأقرب درجة أولى فيهم، وفيهم للذكر مثل حظ الأنثيين.' },
    wasiyyaWajiba: { a: 'قانون الوصية 71/1946، م 76', t: 'إذا لم يوصِ الميت لفرع ولده الذي مات في حياته أو مات معه ولو حكمًا وجبت لفرعه وصية بقدر ما كان يستحقه هذا الولد ميراثًا في تركته في حدود الثلث، بشرط أن يكون الفرع غير وارث وألا يكون الميت قد أعطاه بغير عوض قدر ما يجب له. وتكون الوصية لأهل الطبقة الأولى من أولاد البنات ولأولاد الأبناء وإن نزلوا، ويحجب كل أصل فرعه دون فرع غيره، ويقسم نصيب كل أصل على فرعه قسمة الميراث.' },
    musharrika: { a: 'م 10', t: 'لأولاد الأم السدس للواحد والثلث للاثنين فأكثر، ذكورهم وإناثهم سواء. وإذا استغرقت الفروض التركة شارك أولاد الأم الأخ الشقيق أو الإخوة الأشقاء بالانفراد أو مع أخت شقيقة أو أكثر، ويقسم الثلث بينهم جميعًا بالتساوي.' },
    jadWithSiblings: { a: 'م 22', t: 'إذا اجتمع الجد مع الإخوة والأخوات لأبوين أو لأب قاسمهم كأخ إن كانوا ذكورًا أو ذكورًا وإناثًا أو إناثًا عصبن مع الفرع الوارث، وإلا أخذ الباقي بعد أصحاب الفروض بطريق التعصيب. وإذا كانت المقاسمة أو التعصيب تحرمه أو تنقصه عن السدس اعتبر صاحب فرض بالسدس. ولا يعتبر في المقاسمة من كان محجوبًا من الإخوة أو الأخوات لأب.' },
    grandfatherSix: { a: 'م 9', t: 'الجد الصحيح الذي لا يدخل في نسبته إلى الميت أنثى له فرض السدس إذا وجد للميت ولد أو ولد ابن وإن نزل.' },
    bequest: { a: 'قانون الوصية', t: 'الوصية تنفذ في حدود ثلث التركة بعد الديون، وما زاد على الثلث موقوف على إجازة الورثة.' },
    hijbGrandma: { a: 'م 25', t: 'تحجب الأم الجدة الصحيحة مطلقًا، ويحجب الأب الجدة لأب.' }
  };

  function empty() {
    return { husband: 0, wives: 0, sons: 0, daughters: 0, father: 0, mother: 0,
      grandfather: 0, grandmaMother: 0, grandmaFather: 0,
      fullBrothers: 0, fullSisters: 0, paternalBrothers: 0, paternalSisters: 0, maternal: 0,
      gsons: 0, gdaughters: 0, ggsons: 0, ggdaughters: 0,
      dBSons: 0, dBDaughters: 0, sSons: 0, sDaughters: 0,
      bSons: 0, bDaughters: 0, unclesP: 0, auntsP: 0, unclesM: 0, auntsM: 0,
      preSonSons: 0, preSonDaughters: 0, preDauSons: 0, preDauDaughters: 0,
      dauSons: 0, dauDaughters: 0, dauGSons: 0, dauGDaughters: 0,
      aGpaMother: 0, aGmaGreat: 0,
      s1m: 0, s1f: 0, s2m: 0, s2f: 0, s3m: 0, s3f: 0,
      t1m: 0, t1f: 0, t2m: 0, t2f: 0, t3m: 0, t3f: 0,
      u1m: 0, u1f: 0, c1m: 0, c1f: 0, u1rel: 1, c1rel: 1,
      estate: 0, debts: 0, bequest: 0,
      killer: 0, diffReligion: 0, pregnant: 0, missing: 0, otherRelatives: 0, missingType: 'son' };
  }

  function solve(input) {
    var h = empty(), k;
    for (k in h) { if (input && input[k] !== undefined && input[k] !== null) h[k] = Number(input[k]) || 0; }
    var trail = [], shares = [], flags = [];

    // ---------- تحقق الإدخال ----------
    if (h.husband > 1 || h.wives > 4) return fail('تحقق من البيانات', 'عدد الزوجات لا يزيد على أربع، والزوج واحد.', '');
    if (h.husband && h.wives) return fail('تحقق من البيانات', 'الميت إما رجل له زوجة أو نساء، أو امرأة لها زوج. اختر واحدًا فقط.', 'م 11');
    var counts = ['sons', 'daughters', 'fullBrothers', 'fullSisters', 'paternalBrothers', 'paternalSisters', 'maternal', 'grandmaMother', 'grandmaFather', 'father', 'mother', 'grandfather',
      'gsons', 'gdaughters', 'ggsons', 'ggdaughters', 'dBSons', 'dBDaughters', 'sSons', 'sDaughters', 'bSons', 'bDaughters',
      'unclesP', 'auntsP', 'unclesM', 'auntsM', 'preSonSons', 'preSonDaughters', 'preDauSons', 'preDauDaughters', 'dauSons', 'dauDaughters', 'dauGSons', 'dauGDaughters',
      'aGpaMother', 'aGmaGreat', 's1m', 's1f', 's2m', 's2f', 's3m', 's3f',
      't1m', 't1f', 't2m', 't2f', 't3m', 't3f', 'u1m', 'u1f', 'c1m', 'c1f', 'u1rel', 'c1rel'];
    for (var i = 0; i < counts.length; i++) { if (h[counts[i]] < 0 || Math.floor(h[counts[i]]) !== h[counts[i]]) return fail('تحقق من البيانات', 'الأعداد لازم تكون صحيحة وغير سالبة.', ''); }
    var anyone = false;
    for (k in h) {
      if (k === 'missingType' || k === 'u1rel' || k === 'c1rel') continue;
      if (h[k] > 0) { anyone = true; break; }
    }
    if (!anyone) return fail('مفيش ورثة', 'محتاج تحدد وارث واحد على الأقل.', '');

    // ---------- موانع الإرث (م 5 و6) ----------
    if (h.killer || h.diffReligion) {
      return fail('فيه مانع من موانع الإرث',
        'الموانع بتشيل الوارث من القسمة كلها: القتل العمد للمورث (م 5)، واختلاف الدين (م 6: «لا توارث بين مسلم وغير مسلم»). الحاسبة مش بتعرف مين الوارث الممنوع، فشيله من العدادات وارجع احسب، أو ابعتها للمكتب. ولو الميت والورثة كلهم على نفس الدين — مسلمين أو غير مسلمين — القواعد زي ما هي، لأن القانون 77 لسنة 1943 بيحكم التركة لكل المصريين.',
        'م 5 و6');
    }
    // ---------- الحمل والمفقود: أنصبة موقوفة (م 42، 43، 45) ----------
    if (h.pregnant || h.missing) {
      var scen = [], kk;
      var unbornKey = '';
      if (h.pregnant) {
        var hm = {}, hf = {};
        for (kk in h) { hm[kk] = h[kk]; hf[kk] = h[kk]; }
        hm.pregnant = 0; hf.pregnant = 0; hm.missing = 0; hf.missing = 0; hm.otherRelatives = 0; hf.otherRelatives = 0;
        hm.sons = h.sons + 1;
        hf.daughters = h.daughters + 1;
        scen.push({ label: 'لو الحمل ولد', res: solve(hm) });
        scen.push({ label: 'لو الحمل بنت', res: solve(hf) });
      } else {
        var missMap = { son: 'sons', daughter: 'daughters', fullBrother: 'fullBrothers', fullSister: 'fullSisters',
          paternalBrother: 'paternalBrothers', paternalSister: 'paternalSisters', maternal: 'maternal' };
        var missKey = missMap[h.missingType] || 'sons';
        var ha = {}, hb = {};
        for (kk in h) { ha[kk] = h[kk]; hb[kk] = h[kk]; }
        ha.missing = 0; hb.missing = 0; ha.pregnant = 0; hb.pregnant = 0; ha.otherRelatives = 0; hb.otherRelatives = 0;
        ha[missKey] = (ha[missKey] || 0) + 1;
        scen.push({ label: 'لو المفقود حي', res: solve(ha) });
        scen.push({ label: 'لو المفقود ميت', res: solve(hb) });
      }
      for (var si2 = 0; si2 < scen.length; si2++) {
        if (!scen[si2].res.ok) {
          return fail('مش قادر أحسب نتيجة موثوقة',
            'الأنصبة الموقوفة بتحتاج حساب الحالة في احتمالين، واحتمال «' + scen[si2].label + '» مش مكتمل: ' + scen[si2].res.title + '. الحالة دي محتاجة مراجعة المكتب.',
            scen[si2].res.art || '');
        }
      }
      // نجمع مفاتيح الورثة الحاليين، ونقارن نصيب الفرد في كل احتمال
      var keys = [], seen = {};
      for (var s4 = 0; s4 < scen.length; s4++) {
        for (var s5 = 0; s5 < scen[s4].res.shares.length; s5++) {
          var k5 = scen[s4].res.shares[s5].key;
          if (!seen[k5]) { seen[k5] = 1; keys.push(k5); }
        }
      }
      var minShares = [], sumMin = ZERO();
      for (var k6 = 0; k6 < keys.length; k6++) {
        var key = keys[k6];
        var perMin = null, cnt = 0, artK = null, whyK = '', kindK = '';
        for (var s6 = 0; s6 < scen.length; s6++) {
          var found = null;
          for (var s7 = 0; s7 < scen[s6].res.shares.length; s7++) {
            if (scen[s6].res.shares[s7].key === key) { found = scen[s6].res.shares[s7]; break; }
          }
          var perHere = found ? found.per : ZERO();
          if (perMin === null || cmp(perHere, perMin) < 0) {
            perMin = perHere;
            if (found) { artK = found.art; whyK = found.why; kindK = found.kind; }
          }
          // عدد الورثة الحاليين (من غير الحمل/المفقود) هو الأقل بين الاحتمالين
          var cntHere = found ? found.count : 0;
          if (s6 === 0 || cntHere < cnt) cnt = cntHere;
        }
        if (cnt <= 0 || cmp(perMin, ZERO()) <= 0) continue;
        minShares.push({ key: key, per: perMin, count: cnt, frac: mul(perMin, F(cnt)), art: artK, why: whyK, kind: kindK });
        sumMin = add(sumMin, mul(perMin, F(cnt)));
      }
      var held = sub(F(1, 1), sumMin);
      var susTrail = [];
      susTrail.push({ art: h.pregnant ? ART.pregnant.a : ART.missing.a, t: h.pregnant ? ART.pregnant.t : ART.missing.t,
        note: 'الأنصبة اللي تحت هي الأقل بين الاحتمالين لكل وارث، والباقي ' + label(held) + ' موقوف ' + (h.pregnant ? 'للحمل' : 'للمفقود') + ' لحد ما الحالة تتحقق. القسمة دي مش نهائية.' });
      var susMoney = null;
      if (h.estate > 0) {
        var netE = Math.max(0, h.estate - h.debts);
        susMoney = { estate: h.estate, debts: h.debts, base: Math.round(netE * 100) / 100,
                     heldAmount: Math.round(netE * (held.n / held.d) * 100) / 100 };
      }
      return { ok: true, suspended: true, shares: minShares, held: held, scenarios: scen,
               trail: susTrail, awl: false, total: F(1, 1), label: label, pct: pct, heirs: h, money: susMoney, ww: null };
    }

    // ---------- موانع الإرث (م 5 و6) ----------
    if (h.killer || h.diffReligion) {
      return fail('فيه مانع من موانع الإرث',
        'الموانع بتشيل الوارث من القسمة كلها: القتل العمد للمورث (م 5)، واختلاف الدين (م 6: «لا توارث بين مسلم وغير مسلم»). الحاسبة مش بتعرف مين الوارث الممنوع، فشيله من العدادات وارجع احسب، أو ابعتها للمكتب. ولو الميت والورثة كلهم على نفس الدين — مسلمين أو غير مسلمين — القواعد زي ما هي، لأن القانون 77 لسنة 1943 بيحكم التركة لكل المصريين.',
        'م 5 و6');
    }
    // ---------- الحمل والمفقود: أنصبة موقوفة (م 42، 43، 45) ----------
    if (h.pregnant || h.missing) {
      var scen = [], kk;
      if (h.pregnant) {
        var hm = {}, hf = {};
        for (kk in h) { hm[kk] = h[kk]; hf[kk] = h[kk]; }
        hm.pregnant = 0; hf.pregnant = 0; hm.missing = 0; hf.missing = 0; hm.otherRelatives = 0; hf.otherRelatives = 0;
        hm.sons = h.sons + 1;
        hf.daughters = h.daughters + 1;
        scen.push({ label: 'لو الحمل ولد', res: solve(hm) });
        scen.push({ label: 'لو الحمل بنت', res: solve(hf) });
      } else {
        var missMap = { son: 'sons', daughter: 'daughters', fullBrother: 'fullBrothers', fullSister: 'fullSisters',
          paternalBrother: 'paternalBrothers', paternalSister: 'paternalSisters', maternal: 'maternal' };
        var missKey = missMap[h.missingType] || 'sons';
        var ha = {}, hb = {};
        for (kk in h) { ha[kk] = h[kk]; hb[kk] = h[kk]; }
        ha.missing = 0; hb.missing = 0; ha.pregnant = 0; hb.pregnant = 0; ha.otherRelatives = 0; hb.otherRelatives = 0;
        ha[missKey] = (ha[missKey] || 0) + 1;
        scen.push({ label: 'لو المفقود حي', res: solve(ha) });
        scen.push({ label: 'لو المفقود ميت', res: solve(hb) });
      }
      for (var si2 = 0; si2 < scen.length; si2++) {
        if (!scen[si2].res.ok) {
          return fail('مش قادر أحسب نتيجة موثوقة',
            'الأنصبة الموقوفة بتحتاج حساب الحالة في احتمالين، واحتمال «' + scen[si2].label + '» مش مكتمل: ' + scen[si2].res.title + '. الحالة دي محتاجة مراجعة المكتب.',
            scen[si2].res.art || '');
        }
      }
      var minMap = {}, si3, sj;
      for (si3 = 0; si3 < scen.length; si3++) {
        for (sj = 0; sj < scen[si3].res.shares.length; sj++) {
          var shs = scen[si3].res.shares[sj];
          var cur = minMap[shs.key];
          if (!cur || cmp(shs.frac, cur.frac) < 0) {
            minMap[shs.key] = { key: shs.key, frac: shs.frac, count: shs.count, art: shs.art, why: shs.why, kind: shs.kind };
          }
        }
      }
      var minShares = [], sumMin = ZERO();
      for (var mk in minMap) {
        minMap[mk].per = div(minMap[mk].frac, F(minMap[mk].count || 1));
        minShares.push(minMap[mk]);
        sumMin = add(sumMin, minMap[mk].frac);
      }
      var held = sub(F(1, 1), sumMin);
      var susTrail = [];
      susTrail.push({ art: h.pregnant ? ART.pregnant.a : ART.missing.a, t: h.pregnant ? ART.pregnant.t : ART.missing.t,
        note: 'الأنصبة اللي تحت محسوبة على الأقل بين الاحتمالين، والباقي ' + label(held) + ' موقوف ' + (h.pregnant ? 'للحمل' : 'للمفقود') + ' لحد ما الحالة تتحقق. القسمة دي مش نهائية.' });
      var susMoney = null;
      if (h.estate > 0) {
        var netE = Math.max(0, h.estate - h.debts);
        susMoney = { estate: h.estate, debts: h.debts, base: Math.round(netE * 100) / 100,
                     heldAmount: Math.round(netE * (held.n / held.d) * 100) / 100 };
      }
      return { ok: true, suspended: true, shares: minShares, held: held, scenarios: scen,
               trail: susTrail, awl: false, total: F(1, 1), label: label, pct: pct, heirs: h, money: susMoney, ww: null };
    }
    if (h.otherRelatives) {
      return fail('في وارث تاني مش في القايمة',
        'القسمة بتتغير لو في وارث مش موجود في خانات الحاسبة، زي أبناء الإخوة أو الأعمام أو أولادهم. الحالة دي محتاجة مراجعة بشرية عشان تتحدد درجته وتعصيبه.',
        'م 17');
    }

    // ---------- الوصية الواجبة (قانون الوصية 71 لسنة 1946، م 76) ----------
    var wwIn = [], wi;
    if (input && input.ww && input.ww.length) {
      for (wi = 0; wi < input.ww.length; wi++) {
        var rowIn = input.ww[wi] || {};
        var wBoys = Number(rowIn.boys) || 0, wGirls = Number(rowIn.girls) || 0;
        if (wBoys + wGirls <= 0) continue;
        if (wBoys < 0 || wGirls < 0 || Math.floor(wBoys) !== wBoys || Math.floor(wGirls) !== wGirls) return fail('تحقق من البيانات', 'أعداد أولاد الولد المتوفى لازم تكون صحيحة وغير سالبة.', '');
        wwIn.push({ type: rowIn.type === 'daughter' ? 'daughter' : 'son', boys: wBoys, girls: wGirls, gave: rowIn.gave ? 1 : 0 });
      }
    }
    var ww = null;
    if (wwIn.length) {
      var deadSons = 0, deadDaus = 0;
      for (wi = 0; wi < wwIn.length; wi++) { if (wwIn[wi].type === 'daughter') deadDaus++; else deadSons++; }
      var h2 = {}, k2;
      for (k2 in h) h2[k2] = h[k2];
      h2.sons = h.sons + deadSons;
      h2.daughters = h.daughters + deadDaus;
      h2.estate = 0; h2.debts = 0; h2.bequest = 0;
      h2.killer = 0; h2.diffReligion = 0; h2.pregnant = 0; h2.missing = 0; h2.otherRelatives = 0;
      var hypo = solve(h2);
      if (!hypo.ok) return fail('مش قادر أحسب نتيجة موثوقة', 'الوصية الواجبة بتتحسب على نصيب الولد لو كان حيًا، والحساب ده مش مكتمل في الحالة دي. المكتب يحسبها على الورق.', ART.wasiyyaWajiba.a);
      var perSon = ZERO(), perDau = ZERO(), hi;
      for (hi = 0; hi < hypo.shares.length; hi++) {
        if (hypo.shares[hi].key === 'sons') perSon = hypo.shares[hi].per;
        if (hypo.shares[hi].key === 'daughters') perDau = hypo.shares[hi].per;
      }
      var wwBranches = [], wwSum = ZERO(), wwNotes = [];
      for (wi = 0; wi < wwIn.length; wi++) {
        var br = wwIn[wi], num = wi + 1;
        if (br.gave) { wwNotes.push('فرع الولد المتوفى ' + num + ': الميت كان أوصى له أو أعطاه بغير عوض، فمافيش وصية واجبة له (م 76).'); continue; }
        if (br.type === 'son' && h.sons === 0) { wwNotes.push('فرع الابن المتوفى ' + num + ': أولاده وارثون فعلًا لأن مفيش ابن حي، وشرط الوصية الواجبة إن الفرع يكون غير وارث (م 76).'); continue; }
        var noNasab = (h.father + h.mother + h.grandfather + h.grandmaMother + h.grandmaFather +
          h.sons + h.daughters + h.fullBrothers + h.fullSisters + h.paternalBrothers + h.paternalSisters + h.maternal) === 0;
        if (br.type === 'daughter' && noNasab && (h.gsons + h.gdaughters + h.ggsons + h.ggdaughters) === 0) {
          wwNotes.push('فرع البنت المتوفاة ' + num + ': أولادها وارثون بالرحم لأن مفيش وارث من أصحاب الفروض النسبية ولا من العصبة، فمافيش وصية واجبة لهم (م 31، م 76).');
          continue;
        }
        var per = br.type === 'daughter' ? perDau : perSon;
        if (cmp(per, ZERO()) <= 0) { wwNotes.push('فرع الولد المتوفى ' + num + ': نصيبه لو كان حيًا صفر، فمافيش وصية واجبة له.'); continue; }
        wwBranches.push({ type: br.type, boys: br.boys, girls: br.girls, frac: per, amount: 0 });
        wwSum = add(wwSum, per);
      }
      if (wwBranches.length) {
        var wwThird = F(1, 3), wwCapped = false;
        if (cmp(wwSum, wwThird) > 0) {
          wwCapped = true;
          for (wi = 0; wi < wwBranches.length; wi++) wwBranches[wi].frac = mul(wwBranches[wi].frac, div(wwThird, wwSum));
          wwSum = wwThird;
        }
        ww = { branches: wwBranches, frac: wwSum, capped: wwCapped, notes: wwNotes, amount: 0 };
        trail.push({ art: ART.wasiyyaWajiba.a, t: ART.wasiyyaWajiba.t,
          note: 'الوصية الواجبة لفرع ' + wwBranches.length + ' من الأولاد المتوفين، بقدر نصيب كل واحد منهم لو كان حيًا، ' +
            (wwCapped ? 'ووقفت على ثلث التركة لأن مجموعها زاد عليه.' : 'وهي في حدود ثلث التركة.') });
      } else {
        ww = { branches: [], frac: ZERO(), capped: false, notes: wwNotes, amount: 0 };
      }
      for (wi = 0; wi < wwNotes.length; wi++) trail.push({ art: ART.wasiyyaWajiba.a, t: ART.wasiyyaWajiba.t, note: wwNotes[wi] });
    }

    // ---------- المال: التركة والديون والوصية ----------
    var money = null;
    if (h.estate > 0) {
      var netEstate = h.estate - h.debts;
      if (netEstate < 0) netEstate = 0;
      var thirdAmt = netEstate / 3;
      var wwAmt = 0;
      if (ww && ww.branches.length) {
        wwAmt = netEstate * (ww.frac.n / ww.frac.d);
        if (wwAmt > thirdAmt + 0.005) wwAmt = thirdAmt;
        ww.amount = Math.round(wwAmt * 100) / 100;
        for (var bi = 0; bi < ww.branches.length; bi++) {
          var bfr = ww.branches[bi].frac, sfr = ww.frac;
          var share = wwAmt * ((bfr.n / bfr.d) / (sfr.n / sfr.d));
          ww.branches[bi].amount = Math.round(share * 100) / 100;
        }
      }
      var beq = h.bequest > 0 ? h.bequest : 0;
      var room = thirdAmt - wwAmt;
      if (room < 0) room = 0;
      var allowed = Math.min(beq, room);
      var capped = beq > room + 0.005;
      money = { estate: h.estate, debts: h.debts, ww: Math.round(wwAmt * 100) / 100,
                bequest: beq, allowed: Math.round(allowed * 100) / 100, capped: capped,
                third: Math.round(thirdAmt * 100) / 100,
                base: Math.round((netEstate - wwAmt - allowed) * 100) / 100 };
      if (wwAmt > 0) {
        var merged = false;
        for (var ti = 0; ti < trail.length; ti++) {
          if (trail[ti].art === ART.wasiyyaWajiba.a && trail[ti].note.indexOf('الوصية الواجبة لفرع') === 0) {
            trail[ti].note += ' والمبلغ المحسوب ' + Math.round(wwAmt) + ' ج.م اتخصم من التركة قبل الوصايا الاختيارية وقبل القسمة.';
            merged = true; break;
          }
        }
        if (!merged) {
          trail.push({ art: ART.wasiyyaWajiba.a, t: ART.wasiyyaWajiba.t,
            note: 'الوصية الواجبة ' + Math.round(wwAmt) + ' ج.م اتخصمت من التركة قبل الوصايا الاختيارية وقبل القسمة.' });
        }
      }
      if (capped) {
        trail.push({ art: ART.bequest.a, t: ART.bequest.t,
          note: 'الوصية المكتوبة ' + Math.round(beq) + ' والمسموح بها بعد الوصية الواجبة ' + Math.round(room) + '، فحسبت على المسموح والباقي موقوف على إجازة الورثة.' });
      } else if (beq > 0) {
        trail.push({ art: ART.bequest.a, t: ART.bequest.t,
          note: 'الوصية ' + Math.round(beq) + ' جوه حدود الثلث، فاتخصمت من التركة قبل القسمة.' });
      }
    } else if (ww && ww.branches.length) {
      // مفيش تركة: نضيف الملاحظة على نفس المادة بدل ما نكرر نصها في الـtrail
      var wwNoteNoMoney = 'الوصية الواجبة محتاجة قيمة التركة عشان تتحسب بالمبلغ، اكتب قيمة التركة لو عايز المبلغ.';
      var wwSameArt = null;
      for (var wt = 0; wt < trail.length; wt++) {
        if (trail[wt].art === ART.wasiyyaWajiba.a) { wwSameArt = trail[wt]; break; }
      }
      if (wwSameArt) { wwSameArt.note = (wwSameArt.note ? wwSameArt.note + ' ' : '') + wwNoteNoMoney; }
      else { trail.push({ art: ART.wasiyyaWajiba.a, t: ART.wasiyyaWajiba.t, note: wwNoteNoMoney }); }
    }

    var gpa = (h.grandfather && !h.father) ? 1 : 0;   // الجد الصحيح محجوب بالأب
    var sibTotal = h.fullBrothers + h.fullSisters + h.paternalBrothers + h.paternalSisters + h.maternal;

    // ---------- الفرع الوارث: الأولاد ثم أولاد الابن (الأقرب درجة يحجب الأبعد) ----------
    var hasChildren = (h.sons + h.daughters) > 0;
    var g1 = h.gsons + h.gdaughters;
    var gsons = 0, gdaughters = 0;
    if (h.sons > 0) { gsons = 0; gdaughters = 0; }               // الأبناء يحجبون أولاد الابن
    else if (g1 > 0) { gsons = h.gsons; gdaughters = h.gdaughters; }
    else { gsons = h.ggsons; gdaughters = h.ggdaughters; }        // أولاد ابن الابن ينزلون منزلتهم
    var hasGrand = (gsons + gdaughters) > 0;
    var hasMaleDesc = (h.sons > 0) || (gsons > 0);                 // ابن أو ابن ابن
    var hasDesc = hasChildren || hasGrand;
    // الفرع الوارث الأنثوي: بنت صلب أو بنت ابن وارثة — م 20 (العصبة مع الغير)
    var femaleDesc = (h.daughters > 0) || (gdaughters > 0);

    // ---------- من هو محجوب ----------
    var ex = {
      fullSisters: (hasMaleDesc || h.father > 0),
      paternalSisters: (hasMaleDesc || h.father > 0),
      maternal: (hasDesc || h.father > 0 || h.grandfather > 0),
      grandmaMother: (h.mother > 0),
      grandmaFather: (h.mother > 0 || h.father > 0)
    };
    var fullEligible = !ex.fullSisters;
    var paternalEligible = !ex.paternalSisters;
    // م 29: الأخ لأبوين أو الأخت لأبوين إذا كانت عصبة مع غيرها يحجب الأخت لأب، وكذلك الأختان لأبوين إذا لم يوجد أخ لأب
    if (paternalEligible && fullEligible) {
      if (h.fullBrothers > 0) paternalEligible = false;
      else if (h.fullSisters > 0 && femaleDesc) paternalEligible = false;
      else if (h.fullSisters >= 2 && h.paternalBrothers === 0) paternalEligible = false;
    }
    var maternalEligible = !ex.maternal;
    var sibLive = (fullEligible ? h.fullBrothers + h.fullSisters : 0) + (paternalEligible ? h.paternalBrothers + h.paternalSisters : 0);
    var sibEligible = (fullEligible ? h.fullBrothers + h.fullSisters : 0) + (paternalEligible ? h.paternalBrothers + h.paternalSisters : 0) + (maternalEligible ? h.maternal : 0);

    // ---------- م 22: الجد مع الإخوة أو الأخوات — الحالة ترجع للمكتب ----------
    if (gpa && sibLive > 0) {
      return fail('الجد مع الإخوة أو الأخوات',
        'المقاسمة أو الباقي بعد الفروض فيها تفاصيل بتختلف من حالة لحالة، والحاسبة مش بتفتي فيها. ابعتها للمكتب يحسبها على الورق.',
        'م 22');
    }

    // ---------- الفروض ----------
    var S = ZERO();
    function merge(key, frac, count, art, why, kind) {
      for (var j = 0; j < shares.length; j++) {
        if (shares[j].key === key) {
          shares[j].frac = add(shares[j].frac, frac);
          shares[j].per = div(shares[j].frac, F(count));
          shares[j].why = shares[j].why + ' + ' + why;
          shares[j].kind = (shares[j].kind === kind) ? kind : 'فرض + تعصيب';
          shares[j].art = art;
          S = add(S, frac);
          return;
        }
      }
      give(key, frac, count, art, why, kind);
    }

    function give(key, frac, count, art, why, kind) {
      if (isZero(frac) || count === 0) return;
      shares.push({ key: key, frac: frac, count: count, per: div(frac, F(count)), art: art, why: why, kind: kind || 'فرض' });
      S = add(S, frac);
    }

    if (h.husband) give('husband', hasDesc ? F(1, 4) : F(1, 2), 1, ART.husband, hasDesc ? 'الربع لوجود الفرع الوارث' : 'النصف لعدم الفرع الوارث');
    if (h.wives) give('wives', hasDesc ? F(1, 8) : F(1, 4), h.wives, ART.wife, hasDesc ? 'الثمن لوجود الفرع الوارث' : 'الربع لعدم الفرع الوارث');

    // الأب
    if (h.father) {
      if (h.sons > 0) give('father', F(1, 6), 1, ART.fatherSix, 'السدس فرضًا لوجود الابن');
      else if (gsons > 0) give('father', F(1, 6), 1, ART.fatherSix, 'السدس فرضًا لوجود ابن الابن');
      else if (h.daughters > 0 || gdaughters > 0) give('father', F(1, 6), 1, ART.fatherWithDaughter, 'السدس فرضًا، والباقي تعصيبًا بعد فرض البنت أو بنت الابن');
      // غير ذلك: يأخذ الباقي تعصيبًا في خطوة العصبة
    }

    // الجد الصحيح (م 9 و21)
    if (gpa && hasDesc && !sibLive) give('grandfather', F(1, 6), 1, ART.grandfatherSix, 'السدس فرضًا لوجود الفرع الوارث');

    // الأم
    if (h.mother) {
      var spouseShare = h.husband ? (hasDesc ? F(1, 4) : F(1, 2)) : (h.wives ? (hasDesc ? F(1, 8) : F(1, 4)) : ZERO());
      // م 14: الإخوة المحجوبون (كالمحجوبين بالأب) يُحسبون في حجب الأم من الثلث إلى السدس
      var umarCase = !hasDesc && h.father > 0 && sibTotal < 2 && !isZero(spouseShare);
      if (umarCase) give('mother', div(sub(F(1, 1), spouseShare), F(3, 1)), 1, ART.motherUmar, 'ثلث الباقي بعد فرض الزوج (العمرية)');
      else if (hasDesc || sibTotal >= 2) give('mother', F(1, 6), 1, ART.motherSix, hasDesc ? 'السدس لوجود الفرع الوارث' : 'السدس لوجود اثنين أو أكثر من الإخوة، ولو كانوا محجوبين');
      else give('mother', F(1, 3), 1, ART.motherThird, 'الثلث لعدم الفرع الوارث وعدم تعدد الإخوة');
    }

    // الجدات
    var gmas = (ex.grandmaMother ? 0 : h.grandmaMother) + (ex.grandmaFather ? 0 : h.grandmaFather);
    if (gmas > 0) give('grandmothers', F(1, 6), gmas, ART.grandmother, 'السدس للجدة أو الجدات');

    // البنات
    if (h.daughters > 0 && h.sons === 0) give('daughters', h.daughters === 1 ? F(1, 2) : F(2, 3), h.daughters, ART.daughters, h.daughters === 1 ? 'النصف للبنت الواحدة' : 'الثلثان للبنتين فأكثر');

    // بنات الابن (م 12/ب وم 27): فرضًا، أو عصبة بالغير مع ابن الابن (م 19)
    if (hasGrand && gsons === 0 && gdaughters > 0) {
      if (h.daughters === 0) {
        give('gdaughters', gdaughters === 1 ? F(1, 2) : F(2, 3), gdaughters, ART.grandDaughters,
          gdaughters === 1 ? 'النصف لبنت الابن الواحدة' : 'الثلثان لبنتين من أولاد الابن فأكثر');
      } else if (h.daughters === 1) {
        give('gdaughters', F(1, 6), gdaughters, ART.grandDaughtersSix, 'السدس لبنت الابن (أو بنات الابن) تكملة للثلثين مع البنت');
      }
      // مع بنتين فأكثر: بنات الابن محجوبات (م 27) إلا لو معهن ابن ابن يعصبهن
    }

    // الأخوات الشقيقات (فرضًا فقط لو مفيش أخ شقيق ومفيش فرع وارث أنثوي؛ ومع البنت أو بنت الابن عصبة مع الغير — م 20)
    if (fullEligible && h.fullBrothers === 0 && !femaleDesc && h.fullSisters > 0) {
      give('fullSisters', h.fullSisters === 1 ? F(1, 2) : F(2, 3), h.fullSisters, ART.fullSisters, h.fullSisters === 1 ? 'النصف للأخت الشقيقة الواحدة' : 'الثلثان للأختين الشقيقتين فأكثر');
    }
    // الأخوات لأب فرضًا
    if (paternalEligible && h.paternalBrothers === 0 && !femaleDesc && h.paternalSisters > 0) {
      var fullSisterCount = (fullEligible && h.fullBrothers === 0) ? h.fullSisters : 0;
      if (fullSisterCount === 0) give('paternalSisters', h.paternalSisters === 1 ? F(1, 2) : F(2, 3), h.paternalSisters, ART.paternalSisters, h.paternalSisters === 1 ? 'النصف للأخت لأب الواحدة' : 'الثلثان للأختين لأب فأكثر');
      else if (fullSisterCount === 1) give('paternalSisters', F(1, 6), h.paternalSisters, ART.paternalSisters, 'السدس للأخت لأب مع الأخت الشقيقة');
    }

    // أولاد الأم
    if (maternalEligible && h.maternal > 0) give('maternal', h.maternal === 1 ? F(1, 6) : F(1, 3), h.maternal, ART.maternal, h.maternal === 1 ? 'السدس للواحد' : 'الثلث للاثنين فأكثر بالتساوي');

    // ---------- المشتركة (م 10) ----------
    if (!gpa && !hasDesc && !h.father && maternalEligible && h.maternal >= 2 && fullEligible &&
        h.fullBrothers > 0 && cmp(S, F(1, 1)) >= 0) {
      var people = h.maternal + h.fullBrothers + h.fullSisters;
      var each = div(F(1, 3), F(people));
      for (var mi = 0; mi < shares.length; mi++) {
        if (shares[mi].key === 'maternal') {
          shares[mi].frac = mul(each, F(h.maternal));
          shares[mi].per = each;
          shares[mi].why = 'الثلث يقسم بالتساوي بين أولاد الأم والأشقاء (المشتركة)';
          shares[mi].art = ART.musharrika;
        }
      }
      if (h.fullBrothers) give('fullBrothers', mul(each, F(h.fullBrothers)), h.fullBrothers, ART.musharrika, 'مشاركة في ثلث أولاد الأم بالتساوي (المشتركة)', 'تعصيب');
      if (h.fullSisters) give('fullSisters', mul(each, F(h.fullSisters)), h.fullSisters, ART.musharrika, 'مشاركة في ثلث أولاد الأم بالتساوي (المشتركة)', 'تعصيب');
      S = ZERO();
      for (var si = 0; si < shares.length; si++) S = add(S, shares[si].frac);
      trail.push({ art: 'م 10', t: ART.musharrika.t, note: 'الفروض استغرقت التركة، فالأشقاء شاركوا أولاد الأم في الثلث بالتساوي.' });
    }

    // ---------- العصبة: الباقي ----------
    var residue = sub(F(1, 1), S);
    if (cmp(residue, ZERO()) < 0) residue = ZERO();

    // ---------- م 10: المشتركة — الحالة ترجع للمكتب ----------
    if (maternalEligible && h.maternal >= 2 && fullEligible && h.fullBrothers > 0 && cmp(residue, ZERO()) <= 0) {
      return fail('المشتركة',
        'الفروض استغرقت التركة، وفيها خلاف في مشاركة الإخوة الأشقاء لأولاد الأم في ثلثهم. ابعتها للمكتب يحسبها على الورق.',
        'م 10');
    }

    // ---------- م 22: الجد مع الإخوة والأخوات ----------
    if (gpa && sibLive > 0 && h.sons === 0 && gsons === 0) {
      var bF = fullEligible ? h.fullBrothers : 0, sF = fullEligible ? h.fullSisters : 0;
      var bP = paternalEligible ? h.paternalBrothers : 0, sP = paternalEligible ? h.paternalSisters : 0;
      var bros = bF + bP, siss = sF + sP;
      var muq = (bros > 0) || (bros === 0 && siss > 0 && femaleDesc);
      var gHave = ZERO();
      for (var gi = 0; gi < shares.length; gi++) { if (shares[gi].key === 'grandfather') gHave = shares[gi].frac; }
      var gShare;
      if (muq) {
        var parts = 2 * (bros + 1) + siss;
        gShare = mul(residue, F(2, parts));
        if (cmp(gShare, F(1, 6)) < 0) gShare = F(1, 6);
        if (cmp(gShare, residue) > 0) gShare = residue;
      } else {
        gShare = residue;
        if (cmp(gShare, F(1, 6)) < 0) gShare = F(1, 6);
      }
      var gAdd = sub(gShare, gHave);
      if (cmp(gAdd, ZERO()) > 0) {
        merge('grandfather', gAdd, 1, ART.jadWithSiblings,
          muq ? 'المقاسمة مع الإخوة والأخوات كأخ (م 22)' : 'الباقي بعد الفروض، وله السدس على الأقل (م 22)', 'تعصيب');
      }
      var rest2 = sub(residue, gAdd);
      if (cmp(rest2, ZERO()) > 0) {
        var tot2 = 2 * bros + siss;
        if (bros > 0) {
          if (bF) give('fullBrothers', mul(rest2, F(2 * bF, tot2)), bF, ART.asabaBrothers, 'الباقي تعصيبًا مع الجد', 'تعصيب');
          if (bP) give('paternalBrothers', mul(rest2, F(2 * bP, tot2)), bP, ART.asabaBrothers, 'الباقي تعصيبًا مع الجد', 'تعصيب');
          if (siss) give('fullSisters', mul(rest2, F(sF, tot2)), sF || 1, ART.asabaBrothers, 'الباقي تعصيبًا مع الإخوة والجد', 'تعصيب');
        } else {
          give('fullSisters', mul(rest2, F(sF, tot2)), sF || 1, ART.asabaSistersWithDaughter, 'الباقي عصبة مع الغير مع الفرع الوارث، ومقاسمة مع الجد', 'تعصيب');
        }
      }
      residue = ZERO();
    }

    if (cmp(residue, ZERO()) > 0) {
      if (h.sons > 0) {
        var males = h.sons, females = h.daughters, parts = males * 2 + females;
        if (males + females > 0) {
          shares.push({ key: 'sons', frac: mul(residue, F(males * 2, parts)), count: males, per: males ? mul(residue, F(2, parts)) : null, art: ART.asabaSons, why: 'الباقي تعصيبًا، للابن مثل حظ الأنثيين', kind: 'تعصيب' });
          if (females) shares.push({ key: 'daughters', frac: mul(residue, F(females, parts)), count: females, per: mul(residue, F(1, parts)), art: ART.asabaSons, why: 'الباقي تعصيبًا مع الإخوة، للذكر مثل حظ الأنثيين', kind: 'تعصيب' });
          S = add(S, residue); residue = ZERO();
        }
      } else if (gsons > 0) {
        var gm = gsons, gf = gdaughters, gp = gm * 2 + gf;
        shares.push({ key: 'gsons', frac: mul(residue, F(gm * 2, gp)), count: gm, per: mul(residue, F(2, gp)), art: ART.asabaGrandSons, why: 'الباقي تعصيبًا لأولاد الابن، للذكر مثل حظ الأنثيين', kind: 'تعصيب' });
        if (gf) shares.push({ key: 'gdaughters', frac: mul(residue, F(gf, gp)), count: gf, per: mul(residue, F(1, gp)), art: ART.asabaGrandSons, why: 'الباقي تعصيبًا مع ابن الابن، للذكر مثل حظ الأنثيين', kind: 'تعصيب' });
        S = add(S, residue); residue = ZERO();
      } else if (gpa) {
        merge('grandfather', residue, 1, hasDesc ? ART.fatherWithDaughter : ART.fatherResidue, 'الباقي تعصيبًا', 'تعصيب');
        S = add(S, residue); residue = ZERO();
      } else if (h.father) {
        merge('father', residue, 1, h.daughters > 0 ? ART.fatherWithDaughter : ART.fatherResidue, 'الباقي تعصيبًا', 'تعصيب');
        S = add(S, residue); residue = ZERO();
            } else if (fullEligible && h.fullBrothers > 0) {
        var fm = h.fullBrothers, ff = h.fullSisters, fp = fm * 2 + ff;
        shares.push({ key: 'fullBrothers', frac: mul(residue, F(fm * 2, fp)), count: fm, per: mul(residue, F(2, fp)), art: ART.asabaBrothers, why: 'الباقي تعصيبًا، للذكر مثل حظ الأنثيين', kind: 'تعصيب' });
        if (ff) shares.push({ key: 'fullSisters', frac: mul(residue, F(ff, fp)), count: ff, per: mul(residue, F(1, fp)), art: ART.asabaBrothers, why: 'الباقي تعصيبًا مع الأخ الشقيق', kind: 'تعصيب' });
        S = add(S, residue); residue = ZERO();
      } else if (fullEligible && h.fullSisters > 0 && femaleDesc) {
        merge('fullSisters', residue, h.fullSisters, ART.asabaSistersWithDaughter, 'الباقي عصبة مع الغير مع البنت', 'تعصيب');
        S = add(S, residue); residue = ZERO();
      } else if (paternalEligible && h.paternalBrothers > 0) {
        var pm = h.paternalBrothers, pf = h.paternalSisters, pp = pm * 2 + pf;
        shares.push({ key: 'paternalBrothers', frac: mul(residue, F(pm * 2, pp)), count: pm, per: mul(residue, F(2, pp)), art: ART.asabaBrothers, why: 'الباقي تعصيبًا، للذكر مثل حظ الأنثيين', kind: 'تعصيب' });
        if (pf) shares.push({ key: 'paternalSisters', frac: mul(residue, F(pf, pp)), count: pf, per: mul(residue, F(1, pp)), art: ART.asabaBrothers, why: 'الباقي تعصيبًا مع الأخ لأب', kind: 'تعصيب' });
        S = add(S, residue); residue = ZERO();
      } else if (paternalEligible && h.paternalSisters > 0 && femaleDesc) {
        merge('paternalSisters', residue, h.paternalSisters, ART.asabaSistersWithDaughter, 'الباقي عصبة مع الغير مع البنت', 'تعصيب');
        S = add(S, residue); residue = ZERO();
      } else if (h.u1m > 0 && (h.u1rel === 1 || h.u1rel === 2)) {
        // م 17/4 و18: العمومة جهة رابعة من العصبة بالنفس — الباقي للأعمام
        merge('u1m', residue, h.u1m, ART.uncles, 'الباقي تعصيبًا للأعمام (عصبة بالنفس)', 'تعصيب');
        S = add(S, residue); residue = ZERO();
      }
    }

    // ---------- ذوو الأرحام: الصنف الأول (م 31، 32، 38) ----------
    var arhamNear = h.dauSons + h.dauDaughters, arhamFar = h.dauGSons + h.dauGDaughters;
    var arhamAny2 = h.aGpaMother + h.aGmaGreat;
    var arhamAny3 = h.s1m + h.s1f + h.s2m + h.s2f + h.s3m + h.s3f + h.t1m + h.t1f + h.t2m + h.t2f + h.t3m + h.t3f;
    var arhamAny4 = h.u1m + h.u1f + h.c1m + h.c1f;
    if (arhamNear + arhamFar > 0) {
      var nasabHeirs = h.father + h.mother + h.grandfather + h.grandmaMother + h.grandmaFather +
        h.sons + h.daughters + gsons + gdaughters +
        h.fullBrothers + h.fullSisters + h.paternalBrothers + h.paternalSisters + h.maternal;
      if (nasabHeirs > 0) {
        trail.push({ art: ART.arham.a, t: ART.arham.t,
          note: 'أولاد البنات اللي اتكتبوا مش بياخدوا حاجة لأن في وارث من أصحاب الفروض أو العصبة، وذوو الأرحام بياخدوا بس لما مفيش وارث منهم (م 31).' });
      } else {
        var arhamMales = arhamNear > 0 ? h.dauSons : h.dauGSons;
        var arhamFemales = arhamNear > 0 ? h.dauDaughters : h.dauGDaughters;
        var arhamParts = arhamMales * 2 + arhamFemales;
        var arhamRem = sub(F(1, 1), S);
        if (arhamParts > 0 && cmp(arhamRem, ZERO()) > 0) {
          var mKey = arhamNear > 0 ? 'dauSons' : 'dauGSons';
          var fKey = arhamNear > 0 ? 'dauDaughters' : 'dauGDaughters';
          if (arhamMales) give(mKey, mul(arhamRem, F(arhamMales * 2, arhamParts)), arhamMales, ART.arham, 'الباقي لذوي الأرحام للذكر مثل حظ الأنثيين', 'ذوو الأرحام');
          if (arhamFemales) give(fKey, mul(arhamRem, F(arhamFemales, arhamParts)), arhamFemales, ART.arham, 'الباقي لذوي الأرحام للذكر مثل حظ الأنثيين', 'ذوو الأرحام');
          S = add(S, arhamRem);
          trail.push({ art: ART.arham.a, t: ART.arham.t,
            note: 'مفيش وارث من أصحاب الفروض ولا من العصبة، فالباقي ' + label(arhamRem) + ' لأولاد البنات (الصنف الأول من ذوي الأرحام)' + (arhamNear > 0 ? '' : ' من نسل بنات الابن') + '، للأقرب درجة، وفيهم للذكر مثل حظ الأنثيين.' });
        }
      }
    }

    // ---------- ذوو الأرحام: الصنف الثاني والثالث والرابع (م 33، 34، 35) ----------
    function arhamNasabHeirs() {
      return h.father + h.mother + h.grandfather + h.grandmaMother + h.grandmaFather +
        h.sons + h.daughters + gsons + gdaughters +
        h.fullBrothers + h.fullSisters + h.paternalBrothers + h.paternalSisters + h.maternal;
    }
    function arhamGive(rem, members, artRef, note) {
      var tw = 0, gi;
      for (gi = 0; gi < members.length; gi++) tw += members[gi].count * members[gi].w;
      if (tw <= 0) return false;
      for (gi = 0; gi < members.length; gi++) {
        var fr = mul(rem, F(members[gi].count * members[gi].w, tw));
        shares.push({ key: members[gi].key, frac: fr, count: members[gi].count,
          per: div(fr, F(members[gi].count)), art: artRef, why: members[gi].why, kind: 'ذوو الأرحام' });
      }
      S = add(S, rem);
      trail.push({ art: artRef.a, t: artRef.t, note: note });
      return true;
    }
    if (arhamNear + arhamFar === 0 && (arhamAny2 + arhamAny3 + arhamAny4) > 0) {
      if (arhamNasabHeirs() > 0) {
        trail.push({ art: ART.arhamSecond.a, t: ART.arhamSecond.t,
          note: 'ذوو الأرحام اللي اتكتبوا مش بياخدوا حاجة لأن في وارث من أصحاب الفروض أو العصبة (م 31).' });
      } else {
        var remA = sub(F(1, 1), S);
        if (cmp(remA, ZERO()) > 0) {
          if (arhamAny2 > 0) {
            // الصنف الثاني: الأقرب درجة يقدم (أب الأم قبل أم أبي الأم)
            if (h.aGpaMother) {
              arhamGive(remA, [{ key: 'aGpaMother', count: 1, w: 1, why: 'الصنف الثاني من ذوي الأرحام — الجد غير الصحيح، وهو الأقرب درجة' }], ART.arhamSecond,
                'مفيش وارث من أصحاب الفروض ولا من العصبة، فالباقي لأب الأم (الجد غير الصحيح) لأنه الأقرب درجة في الصنف الثاني من ذوي الأرحام.');
            } else {
              arhamGive(remA, [{ key: 'aGmaGreat', count: 1, w: 1, why: 'الصنف الثاني من ذوي الأرحام — الجدة غير الصحيحة' }], ART.arhamSecond,
                'مفيش وارث من أصحاب الفروض ولا من العصبة، فالباقي للجدة غير الصحيحة في الصنف الثاني من ذوي الأرحام.');
            }
          } else if (arhamAny3 > 0) {
            // الصنف الثالث: ولد العاصب يقدم، ثم الأقوى قرابة، ثم اشتراك
            var g3 = [
              { key: 's1m', count: h.s1m, w: 2, asaba: 1, rel: 1, why: 'ابن أخ شقيق — ولد عاصب' },
              { key: 's1f', count: h.s1f, w: 1, asaba: 1, rel: 1, why: 'بنت أخ شقيق — ولد عاصب' },
              { key: 's2m', count: h.s2m, w: 2, asaba: 1, rel: 2, why: 'ابن أخ لأب — ولد عاصب' },
              { key: 's2f', count: h.s2f, w: 1, asaba: 1, rel: 2, why: 'بنت أخ لأب — ولد عاصب' },
              { key: 't1m', count: h.t1m, w: 2, asaba: 0, rel: 1, why: 'ابن أخت شقيقة' },
              { key: 't1f', count: h.t1f, w: 1, asaba: 0, rel: 1, why: 'بنت أخت شقيقة' },
              { key: 't2m', count: h.t2m, w: 2, asaba: 0, rel: 2, why: 'ابن أخت لأب' },
              { key: 't2f', count: h.t2f, w: 1, asaba: 0, rel: 2, why: 'بنت أخت لأب' },
              { key: 's3m', count: h.s3m, w: 2, asaba: 0, rel: 3, why: 'ابن أخ لأم' },
              { key: 's3f', count: h.s3f, w: 1, asaba: 0, rel: 3, why: 'بنت أخ لأم' },
              { key: 't3m', count: h.t3m, w: 2, asaba: 0, rel: 3, why: 'ابن أخت لأم' },
              { key: 't3f', count: h.t3f, w: 1, asaba: 0, rel: 3, why: 'بنت أخت لأم' }
            ];
            var pick = [], bi;
            var hasAsaba = false;
            for (bi = 0; bi < g3.length; bi++) if (g3[bi].count > 0 && g3[bi].asaba) hasAsaba = true;
            var bestRel = 9;
            for (bi = 0; bi < g3.length; bi++) {
              if (g3[bi].count <= 0) continue;
              if (hasAsaba && !g3[bi].asaba) continue;
              if (g3[bi].rel < bestRel) bestRel = g3[bi].rel;
            }
            for (bi = 0; bi < g3.length; bi++) {
              if (g3[bi].count <= 0) continue;
              if (hasAsaba && !g3[bi].asaba) continue;
              if (g3[bi].rel !== bestRel) continue;
              pick.push(g3[bi]);
            }
            arhamGive(remA, pick, ART.arhamThird,
              'مفيش وارث من أصحاب الفروض ولا من العصبة، فالباقي لأقرب ذوي الأرحام في الصنف الثالث' +
              (hasAsaba ? '، وولد العاصب مقدم على ولد ذي الرحم' : '') +
              (bestRel === 1 ? '، والأشقاء أصلًا مقدمون على غيرهم' : bestRel === 2 ? '، وأصلهم لأب مقدم على أصلهم لأم' : '') +
              '، وفيهم للذكر مثل حظ الأنثيين.');
          } else if (arhamAny4 > 0) {
            // الصنف الرابع — الطائفة الأولى: الثلثان لفريق الأب والثلث لفريق الأم عند الاجتماع
            var teamF = [{ key: 'u1m', count: h.u1m, w: 2, rel: h.u1rel, why: 'عم — فريق الأب' },
                         { key: 'u1f', count: h.u1f, w: 1, rel: h.u1rel, why: 'عمة — فريق الأب' }];
            var teamM = [{ key: 'c1m', count: h.c1m, w: 2, rel: h.c1rel, why: 'خال — فريق الأم' },
                         { key: 'c1f', count: h.c1f, w: 1, rel: h.c1rel, why: 'خالة — فريق الأم' }];
            function strongest(team) {
              var bestR = 9, out = [], ti;
              for (ti = 0; ti < team.length; ti++) if (team[ti].count > 0 && team[ti].rel < bestR) bestR = team[ti].rel;
              for (ti = 0; ti < team.length; ti++) if (team[ti].count > 0 && team[ti].rel === bestR) out.push(team[ti]);
              return out;
            }
            var fPick = strongest(teamF), mPick = strongest(teamM);
            var fAny = h.u1m + h.u1f > 0, mAny = h.c1m + h.c1f > 0;
            if (fAny && mAny) {
              arhamGive(mul(remA, F(2, 3)), fPick, ART.arhamFourth,
                'مفيش وارث من أصحاب الفروض ولا من العصبة، فاتقسم الباقي في الطائفة الأولى من الصنف الرابع: الثلثان لقرابة الأب والثلث لقرابة الأم، وداخل كل فريق الأقوى قرابة يقدم.');
              arhamGive(mul(remA, F(1, 3)), mPick, ART.arhamFourth,
                'الثلث لقرابة الأم في الطائفة الأولى من الصنف الرابع، وفيه للذكر مثل حظ الأنثيين.');
            } else if (fAny) {
              arhamGive(remA, fPick, ART.arhamFourth,
                'مفيش وارث من أصحاب الفروض ولا من العصبة، فالباقي لقرابة الأب في الطائفة الأولى من الصنف الرابع، والأقوى قرابة يقدم.');
            } else {
              arhamGive(remA, mPick, ART.arhamFourth,
                'مفيش وارث من أصحاب الفروض ولا من العصبة، فالباقي لقرابة الأم في الطائفة الأولى من الصنف الرابع، والأقوى قرابة يقدم.');
            }
          }
        }
      }
    }

    // ---------- العول ----------
    var awl = false, total = F(0, 1);
    for (i = 0; i < shares.length; i++) total = add(total, shares[i].frac);
    if (cmp(total, F(1, 1)) > 0) {
      awl = true;
      for (i = 0; i < shares.length; i++) {
        shares[i].frac = div(shares[i].frac, total);
        shares[i].per = div(shares[i].frac, F(shares[i].count));
      }
      trail.push({ art: ART.awl.a, t: ART.awl.t, note: 'مجموع الفروض قبل العول ' + label(total) + '، فقسمت الأنصبة بنسبة كل نصيب (عول).' });
      total = F(1, 1);
    } else if (cmp(total, F(1, 1)) < 0) {
      // ---------- الرد ----------
      var rest = sub(F(1, 1), total), nonSpouse = [];
      for (i = 0; i < shares.length; i++) { if (shares[i].key !== 'husband' && shares[i].key !== 'wives') nonSpouse.push(shares[i]); }
      var sumNon = F(0, 1);
      for (i = 0; i < nonSpouse.length; i++) sumNon = add(sumNon, nonSpouse[i].frac);
      if (cmp(sumNon, ZERO()) > 0) {
        for (i = 0; i < shares.length; i++) {
          if (shares[i].key === 'husband' || shares[i].key === 'wives') continue;
          var extra = mul(rest, div(shares[i].frac, sumNon));
          shares[i].frac = add(shares[i].frac, extra);
          shares[i].per = div(shares[i].frac, F(shares[i].count));
          shares[i].kind = shares[i].kind + ' + رد';
        }
        trail.push({ art: ART.radd.a, t: ART.radd.t, note: 'الباقي بعد الفروض ' + label(rest) + '، ورد على غير الزوجين بنسبة فروضهم.' });
      } else {
        for (i = 0; i < shares.length; i++) {
          if (shares[i].key === 'husband' || shares[i].key === 'wives') {
            shares[i].frac = add(shares[i].frac, rest);
            shares[i].per = shares[i].frac;
            shares[i].kind = shares[i].kind + ' + رد';
          }
        }
        trail.push({ art: ART.raddSpouse.a, t: ART.raddSpouse.t, note: 'مفيش عصبة ولا صاحب فرض نسبي، فالباقي ' + label(rest) + ' يرد إلى الزوج/الزوجة.' });
      }
      total = F(1, 1);
    }

    // ---------- التحقق النهائي ----------
    var check = F(0, 1);
    for (i = 0; i < shares.length; i++) check = add(check, shares[i].frac);
    if (cmp(check, F(1, 1)) !== 0) {
      return fail('مش قادر أحسب نتيجة موثوقة', 'مجموع الأنصبة طلع ' + label(check) + ' مش 1، وده معناه إن الحالة فيها تفصيلة مش مغطاة في النسخة دي. المكتب يحسبها على الورق.', '');
    }
    return { ok: true, shares: shares, trail: trail, awl: awl, total: total, label: label, pct: pct, heirs: h, money: money, ww: ww };
  }

  function fail(title, detail, art) { return { ok: false, title: title, detail: detail, art: art }; }

  root.MedadFaraid = { solve: solve, F: F, label: label, pct: pct, ART: ART };
})(typeof window !== 'undefined' ? window : globalThis);

