#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يبني حاسبتين جديدتين من هيكل صفحة موجودة في الموقع:

  tools/rent-increase/index.html   زيادة الإيجار القديم (ق ١٦٤ لسنة ٢٠٢٥)
  tools/end-of-service/index.html  تعويض الفصل ومكافأة نهاية الخدمة (ق ١٤ لسنة ٢٠٢٥)

الغلاف (هيدر/درج/فوتر/سكربتات) بيتأخد من book/index.html زي ما هو، عشان الصفحات
الجديدة تفضل متسقة مع باقي الموقع من غير ما نكرر الماركب. المحتوى والقواعد
مكتوبين هنا، وكل رقم مستند لنص مادة منشورة في الجريدة الرسمية.

التشغيل: python3 scripts/build_calculators.py
"""
import html
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHELL_FROM = ROOT / "book/index.html"
SITE = "https://medadlegal.github.io"

STYLE = """
<style id="calc-css">
.calc-wrap{max-width:860px}
.calc-hero{padding:34px 0 6px}
.calc-hero h1{font-size:clamp(1.5rem,4.6vw,2.1rem);line-height:1.45;margin:8px 0 10px}
.calc-hero p{color:var(--ink-soft);line-height:1.95;margin:0 0 8px}
.calc-card{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:18px 16px;margin:16px 0}
.calc-grid{display:grid;gap:14px;grid-template-columns:1fr}
@media(min-width:640px){.calc-grid{grid-template-columns:1fr 1fr}}
.calc-field label{display:block;font-weight:700;font-size:.92rem;margin:0 0 6px}
.calc-field input,.calc-field select{width:100%;box-sizing:border-box;background:var(--bg);color:var(--ink);border:1px solid var(--line);border-radius:10px;padding:11px 12px;font:inherit}
.calc-field small{display:block;color:var(--ink-soft);font-size:.78rem;margin-top:5px;line-height:1.7}
.calc-btn{margin-top:16px;display:inline-flex;align-items:center;justify-content:center;gap:8px;background:#B18A55;color:#201C1D;border:0;border-radius:12px;padding:13px 22px;font:inherit;font-weight:800;cursor:pointer;width:100%}
@media(min-width:640px){.calc-btn{width:auto}}
.calc-out{margin-top:16px}
.calc-out[hidden]{display:none}
.calc-row{display:flex;justify-content:space-between;gap:12px;padding:10px 0;border-bottom:1px dashed var(--line);font-size:.98rem}
.calc-row:last-child{border-bottom:0}
.calc-row b{font-size:1.06rem;color:var(--gold-text,#B18A55)}
.calc-note{font-size:.86rem;color:var(--ink-soft);line-height:1.9;margin:12px 0 0}
.calc-warn{background:rgba(177,138,85,.12);border:1px solid rgba(177,138,85,.45);border-radius:12px;padding:12px 14px;font-size:.88rem;line-height:1.9}
.calc-src{font-size:.85rem;color:var(--ink-soft);line-height:2}
.calc-src a{color:var(--gold-text,#B18A55)}
.calc-err{color:#E3A0A0;font-size:.85rem;margin-top:10px}
</style>
"""


def shell(title, desc, path, ld):
    s = SHELL_FROM.read_text(encoding="utf-8")
    i = s.find("<main")
    j = s.find("</main>")
    head, tail = s[:i], s[j:]
    url = SITE + path
    head = re.sub(r"<title>.*?</title>", "<title>%s</title>" % html.escape(title), head, flags=re.S)
    head = re.sub(r'<meta content="[^"]*" name="description"/>',
                  '<meta content="%s" name="description"/>' % html.escape(desc, quote=True), head)
    head = re.sub(r'<link href="[^"]*" rel="canonical"/>', '<link href="%s" rel="canonical"/>' % url, head)
    head = re.sub(r'<meta content="[^"]*" property="og:title"/>',
                  '<meta content="%s" property="og:title"/>' % html.escape(title, quote=True), head)
    head = re.sub(r'<meta content="[^"]*" property="og:description"/>',
                  '<meta content="%s" property="og:description"/>' % html.escape(desc, quote=True), head)
    head = re.sub(r'<meta content="[^"]*" property="og:url"/>', '<meta content="%s" property="og:url"/>' % url, head)
    head = re.sub(r'<meta content="[^"]*" name="twitter:title"/>',
                  '<meta content="%s" name="twitter:title"/>' % html.escape(title, quote=True), head)
    head = re.sub(r'<meta content="[^"]*" name="twitter:description"/>',
                  '<meta content="%s" name="twitter:description"/>' % html.escape(desc, quote=True), head)
    head = re.sub(r'<script type="application/ld\+json">.*?</script>',
                  '<script type="application/ld+json">%s</script>' % ld, head, flags=re.S)
    head = head.replace('<html dir="rtl" lang="ar" class="v2 book" data-typo="legacy">',
                        '<html dir="rtl" lang="ar" class="v2 tool" data-typo="legacy">')
    head = head.replace('<html dir="rtl" lang="ar">', '<html dir="rtl" lang="ar" class="tool">')
    head = head.replace('<link href="/assets/medad-book-pay.css?v=3" rel="stylesheet"/>', "")
    tail = tail.replace('src="../assets/', 'src="/assets/').replace('href="../assets/', 'href="/assets/')
    head = head.replace('src="../assets/', 'src="/assets/').replace('href="../assets/', 'href="/assets/')
    return head + STYLE, tail


def page(title, desc, path, ld, body):
    head, tail = shell(title, desc, path, ld)
    return head + '<main id="main-content" data-pagefind-body>\n' + body + "\n" + tail


RENT_LD = ('{"@context":"https://schema.org","@graph":['
           '{"@type":"WebApplication","name":"حاسبة زيادة الإيجار القديم","url":"%s/tools/rent-increase/",'
           '"applicationCategory":"LegalService","operatingSystem":"Web","inLanguage":"ar",'
           '"description":"حاسبة استرشادية لزيادة الإيجار القديم بعد قانون 164 لسنة 2025، بنصوص المواد 3 و4 و6."},'
           '{"@type":"BreadcrumbList","itemListElement":['
           '{"@type":"ListItem","position":1,"name":"الرئيسية","item":"%s/"},'
           '{"@type":"ListItem","position":2,"name":"الأدوات","item":"%s/tools/"},'
           '{"@type":"ListItem","position":3,"name":"حاسبة زيادة الإيجار القديم","item":"%s/tools/rent-increase/"}]}]}'
           % (SITE, SITE, SITE, SITE))

RENT_BODY = """
<div class="container calc-wrap">
<nav class="bc" aria-label="مسار التنقل" style="padding-top:14px;font-size:.85rem;color:var(--ink-soft)">
  <a href="/">الرئيسية</a><span aria-hidden="true"> / </span><a href="/tools/">الأدوات</a><span aria-hidden="true"> / </span><span aria-current="page">حاسبة زيادة الإيجار القديم</span>
</nav>
<section class="calc-hero">
  <span class="eyebrow">أدوات مِداد</span>
  <h1>حاسبة زيادة الإيجار القديم بعد قانون ١٦٤ لسنة ٢٠٢٥</h1>
  <p>القانون الجديد مش بيسيب الزيادة للاتفاق: بيحدد القيمة الجديدة بمضاعف حسب تصنيف المنطقة، وبعدها زيادة سنوية ثابتة ١٥٪. الحاسبة دي بتطبق المادتين (٤) و(٦) على إيجارك.</p>
  <p class="calc-warn">النتيجة استرشادية. التصنيف (متميزة/متوسطة/اقتصادية) مش تقدير منّا — بيصدر بقرار من المحافظ بعد حصر اللجان (مادة ٣)، والقيمة النهائية بتبقى هي اللي في القرار. المكتب بيراجع الحالة ويأكد الرقم قبل أي إجراء.</p>
</section>

<section class="calc-card">
  <div class="calc-grid">
    <div class="calc-field">
      <label for="ri-old">القيمة الإيجارية الشهرية الحالية (بالجنيه)</label>
      <input id="ri-old" inputmode="decimal" min="0" step="0.01" type="number" placeholder="مثال: 150"/>
      <small>الإيجار القانوني اللي بيدفع فعلاً قبل تطبيق القانون.</small>
    </div>
    <div class="calc-field">
      <label for="ri-zone">تصنيف المنطقة</label>
      <select id="ri-zone">
        <option value="distinguished">متميزة — ٢٠ مثل القيمة، وبحد أدنى ١٠٠٠ جنيه</option>
        <option value="medium" selected>متوسطة — ١٠ أمثال، وبحد أدنى ٤٠٠ جنيه</option>
        <option value="economic">اقتصادية — ١٠ أمثال، وبحد أدنى ٢٥٠ جنيه</option>
      </select>
      <small>التصنيف بيطلع بقرار المحافظ المنشور في الوقائع المصرية.</small>
    </div>
    <div class="calc-field">
      <label for="ri-years">عدد الزيادات السنوية اللي انقضت</label>
      <input id="ri-years" inputmode="numeric" max="30" min="0" step="1" type="number" value="0"/>
      <small>الزيادة ١٥٪ سنويًا على القيمة الجديدة (مادة ٦). لو لسه في أول سنة، خليها صفر.</small>
    </div>
  </div>
  <button class="calc-btn" id="ri-go" type="button">احسب القيمة الجديدة</button>
  <p class="calc-err" hidden id="ri-err">اكتب القيمة الإيجارية الحالية الأول.</p>
  <div class="calc-out" hidden id="ri-out">
    <div class="calc-row"><span>القيمة الجديدة قبل الزيادات (م ٤)</span><b id="ri-base">—</b></div>
    <div class="calc-row"><span>بعد الزيادة السنوية ١٥٪ (م ٦)</span><b id="ri-final">—</b></div>
    <div class="calc-row"><span>الزيادة الشهرية عن الإيجار الحالي</span><b id="ri-diff">—</b></div>
    <div class="calc-row"><span>الزيادة السنوية عن الإيجار الحالي</span><b id="ri-year">—</b></div>
    <p class="calc-note" id="ri-note"></p>
  </div>
</section>

<section class="calc-card">
  <h2 style="font-size:1.05rem;margin:0 0 10px">حاجات لازم تعرفها قبل ما تعتمد الرقم</h2>
  <ul class="calc-src">
    <li>لحد ما لجان الحصر تخلص، المستأجر بيدفع <b>٢٥٠ جنيه شهريًا</b> مؤقتًا، وبعد قرار المحافظ بيسدد الفروق على أقساط شهرية على مدة مساوية للمدة اللي اتحسب عنها الفرق (م ٤).</li>
    <li>القيمة الجديدة بتتحسب من أول قسط شهري بعد ٥ أغسطس ٢٠٢٥، مش بأثر رجعي (م ٤).</li>
    <li>عقود السكني بتنتهي بعد ٧ سنين من العمل بالقانون، وغير السكني لأشخاص طبيعيين بعد ٥ سنين (م ٢).</li>
  </ul>
  <p class="calc-src" style="margin-top:12px">المصادر: قانون ١٦٤ لسنة ٢٠٢٥، الجريدة الرسمية العدد ٣١ مكرر في ٤ أغسطس ٢٠٢٥ — المواد ٢ و٣ و٤ و٦. وشرح مفصّل بالنصوص في <a href="/articles/old-rent-law-164-2025-egypt/">مقال الإيجار القديم بعد قانون ١٦٤</a>.</p>
</section>
</div>
<script>
(function(){
  var OLD=document.getElementById('ri-old'),ZONE=document.getElementById('ri-zone'),YEARS=document.getElementById('ri-years'),
      GO=document.getElementById('ri-go'),OUT=document.getElementById('ri-out'),ERR=document.getElementById('ri-err'),
      BASE=document.getElementById('ri-base'),FINAL=document.getElementById('ri-final'),DIFF=document.getElementById('ri-diff'),
      YEAR=document.getElementById('ri-year'),NOTE=document.getElementById('ri-note');
  var RULES={distinguished:{m:20,min:1000,name:'متميزة'},medium:{m:10,min:400,name:'متوسطة'},economic:{m:10,min:250,name:'اقتصادية'}};
  function fmt(n){return n.toLocaleString('ar-EG',{maximumFractionDigits:0})+' جنيه';}
  function run(){
    var v=parseFloat(OLD.value);
    if(!(v>0)){ERR.hidden=false;OUT.hidden=true;return;}
    ERR.hidden=true;
    var r=RULES[ZONE.value], n=Math.max(0,Math.min(30,parseInt(YEARS.value||'0',10)||0));
    var byMultiple=v*r.m, base=Math.max(byMultiple,r.min), final=base*Math.pow(1.15,n);
    BASE.textContent=fmt(base);
    FINAL.textContent=fmt(final);
    DIFF.textContent=fmt(Math.max(0,final-v));
    YEAR.textContent=fmt(Math.max(0,(final-v)*12));
    var why = byMultiple>=r.min
      ? 'المضاعف ('+r.m+' أمثال × '+fmt(v)+') أكبر من الحد الأدنى، فالقيمة الجديدة اتحسبت بالمضاعف.'
      : 'الحد الأدنى للمناطق '+r.name+' ('+fmt(r.min)+') أكبر من المضاعف، فالقيمة الجديدة اتبنت على الحد الأدنى.';
    NOTE.textContent=why+(n?' واتضافت '+n+' زيادة سنوية ١٥٪.':' ولسه مفيش زيادة سنوية محسوبة.');
    OUT.hidden=false;
  }
  GO.addEventListener('click',run);
  [OLD,YEARS].forEach(function(el){el.addEventListener('keydown',function(e){if(e.key==='Enter')run();});});
  ZONE.addEventListener('change',function(){if(!OUT.hidden)run();});
})();
</script>
"""

LAB_LD = ('{"@context":"https://schema.org","@graph":['
          '{"@type":"WebApplication","name":"حاسبة تعويض الفصل ومكافأة نهاية الخدمة","url":"%s/tools/end-of-service/",'
          '"applicationCategory":"LegalService","operatingSystem":"Web","inLanguage":"ar",'
          '"description":"حاسبة استرشادية لتعويض الفصل التعسفي ومكافأة نهاية الخدمة وبدل مهلة الإخطار في قانون العمل 14 لسنة 2025."},'
          '{"@type":"BreadcrumbList","itemListElement":['
          '{"@type":"ListItem","position":1,"name":"الرئيسية","item":"%s/"},'
          '{"@type":"ListItem","position":2,"name":"الأدوات","item":"%s/tools/"},'
          '{"@type":"ListItem","position":3,"name":"حاسبة تعويض الفصل ومكافأة نهاية الخدمة","item":"%s/tools/end-of-service/"}]}]}'
          % (SITE, SITE, SITE, SITE))

LAB_BODY = """
<div class="container calc-wrap">
<nav class="bc" aria-label="مسار التنقل" style="padding-top:14px;font-size:.85rem;color:var(--ink-soft)">
  <a href="/">الرئيسية</a><span aria-hidden="true"> / </span><a href="/tools/">الأدوات</a><span aria-hidden="true"> / </span><span aria-current="page">حاسبة تعويض الفصل ومكافأة نهاية الخدمة</span>
</nav>
<section class="calc-hero">
  <span class="eyebrow">أدوات مِداد</span>
  <h1>حاسبة تعويض الفصل ومكافأة نهاية الخدمة</h1>
  <p>ثلاثة أرقام مختلفة بيتلخبطوا مع بعض: تعويض الفصل التعسفي (م ١٦٥)، ومكافأة نهاية الخدمة في الاستغناء لأسباب اقتصادية (م ٢٤١)، وبدل مهلة الإخطار (م ١٥٦ و١٦٤). الحاسبة بتطلعهم كلهم من أجرك وسنوات خدمتك.</p>
  <p class="calc-warn">النتيجة استرشادية ومبنية على الحد الأدنى اللي في النص. التعويض الفعلي بيقدره القاضي بحسب الضرر، ومكافأة نهاية الخدمة ليها حالات تانية غير المذكورة هنا. المكتب بيراجع واقعة كل حالة.</p>
</section>

<section class="calc-card">
  <div class="calc-grid">
    <div class="calc-field">
      <label for="es-wage">الأجر الشهري الأخير (بالجنيه)</label>
      <input id="es-wage" inputmode="decimal" min="0" step="0.01" type="number" placeholder="مثال: 6000"/>
      <small>الأجر الشامل اللي بيتحسب على أساسه التعويض.</small>
    </div>
    <div class="calc-field">
      <label for="es-years">سنوات الخدمة</label>
      <input id="es-years" inputmode="numeric" min="0" step="0.5" type="number" placeholder="مثال: 6"/>
      <small>تقدر تكتب كسر سنة (٦٫٥).</small>
    </div>
  </div>
  <button class="calc-btn" id="es-go" type="button">احسب المستحقات</button>
  <p class="calc-err" hidden id="es-err">اكتب الأجر وسنوات الخدمة.</p>
  <div class="calc-out" hidden id="es-out">
    <div class="calc-row"><span>تعويض الفصل التعسفي — الحد الأدنى (م ١٦٥)</span><b id="es-unfair">—</b></div>
    <div class="calc-row"><span>مكافأة نهاية الخدمة — استغناء اقتصادي (م ٢٤١)</span><b id="es-eos">—</b></div>
    <div class="calc-row"><span>بدل مهلة الإخطار — ٣ شهور (م ١٥٦ و١٦٤)</span><b id="es-notice">—</b></div>
    <p class="calc-note" id="es-note"></p>
  </div>
</section>

<section class="calc-card">
  <h2 style="font-size:1.05rem;margin:0 0 10px">النصوص اللي الحاسبة مبنية عليها</h2>
  <ul class="calc-src">
    <li><b>م ١٦٥:</b> «إذا أنهى صاحب العمل العقد غير محدد المدة لسبب غير مشروع، كان للعامل الحق في تعويض عما أصابه من ضرر بسبب هذا الإنهاء بما لا يقل عن أجر شهرين عن كل سنة من سنوات الخدمة».</li>
    <li><b>م ٢٤١:</b> في الاستغناء لأسباب اقتصادية «يستحق العامل مكافأة تعادل أجر شهر عن كل سنة من السنوات الخمس الأولى من سنوات الخدمة وشهر ونصف الشهر عن كل سنة تجاوز ذلك».</li>
    <li><b>م ١٥٦:</b> العقد غير محدد المدة «جاز لأى من طرفيه إنهاؤه بشرط أن يخطر الطرف الآخر كتابة قبل الإنهاء بثلاثة أشهر»، و<b>م ١٦٤</b> بيلزم بدفع ما يعادل الأجر عن المدة الباقية لو الإخطار ماتمش.</li>
  </ul>
  <p class="calc-src" style="margin-top:12px">المصادر: قانون العمل ١٤ لسنة ٢٠٢٥، الجريدة الرسمية العدد ١٨ تابع في ٣ مايو ٢٠٢٥ — المواد ١٥٦ و١٦٤ و١٦٥ و٢٤١. وشرح مفصّل في <a href="/articles/fasl-taasofi/">مقال الفصل التعسفي ومكافأة نهاية الخدمة</a>.</p>
</section>
</div>
<script>
(function(){
  var WAGE=document.getElementById('es-wage'),YEARS=document.getElementById('es-years'),GO=document.getElementById('es-go'),
      OUT=document.getElementById('es-out'),ERR=document.getElementById('es-err'),
      UNFAIR=document.getElementById('es-unfair'),EOS=document.getElementById('es-eos'),NOTICE=document.getElementById('es-notice'),
      NOTE=document.getElementById('es-note');
  function fmt(n){return Math.round(n).toLocaleString('ar-EG')+' جنيه';}
  function run(){
    var w=parseFloat(WAGE.value), y=parseFloat(YEARS.value);
    if(!(w>0)||!(y>=0)||isNaN(y)){ERR.hidden=false;OUT.hidden=true;return;}
    ERR.hidden=true;
    var unfair=2*w*y;
    var first=Math.min(y,5), rest=Math.max(y-5,0);
    var eos=w*first + w*1.5*rest;
    var notice=3*w;
    UNFAIR.textContent=fmt(unfair);
    EOS.textContent=fmt(eos);
    NOTICE.textContent=fmt(notice);
    NOTE.textContent='مكافأة نهاية الخدمة اتحسبت كده: '+fmt(w)+' × '+first.toFixed(1)+' سنة (أول ٥) + '+fmt(w*1.5)+' × '+rest.toFixed(1)+' سنة (ما بعد ٥). '
      +'التعويض ده حد أدنى، والقاضي بيقدر الضرر الفعلي فوقه. ولو الفصل كان بسبب نشاط نقابي، المحكمة بتقضي بإعادة العامل لعمله لو طلب (م ١٥٠).';
    OUT.hidden=false;
  }
  GO.addEventListener('click',run);
  [WAGE,YEARS].forEach(function(el){el.addEventListener('keydown',function(e){if(e.key==='Enter')run();});});
})();
</script>
"""

PAGES = [
    ("tools/rent-increase/index.html",
     "حاسبة زيادة الإيجار القديم بعد قانون ١٦٤ لسنة ٢٠٢٥ | مِداد للمحاماة",
     "احسب القيمة الإيجارية الجديدة للأماكن المؤجرة القديمة بعد قانون ١٦٤ لسنة ٢٠٢٥: المضاعف حسب تصنيف المنطقة، والحد الأدنى، والزيادة السنوية ١٥٪ — بنصوص المواد ٣ و٤ و٦.",
     "/tools/rent-increase/", RENT_LD, RENT_BODY),
    ("tools/end-of-service/index.html",
     "حاسبة تعويض الفصل ومكافأة نهاية الخدمة | مِداد للمحاماة",
     "احسب تعويض الفصل التعسفي ومكافأة نهاية الخدمة وبدل مهلة الإخطار في قانون العمل ١٤ لسنة ٢٠٢٥، بنصوص المواد ١٥٦ و١٦٤ و١٦٥ و٢٤١ — نتيجة استرشادية يراجعها المكتب.",
     "/tools/end-of-service/", LAB_LD, LAB_BODY),
]


def main():
    for rel, title, desc, path, ld, body in PAGES:
        out = ROOT / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        html_text = page(title, desc, path, ld, body)
        old = out.read_text(encoding="utf-8") if out.exists() else ""
        if html_text == old:
            print("=", rel, "مفيش تغيير")
            continue
        out.write_text(html_text, encoding="utf-8")
        print("+", rel, len(html_text), "بايت")
    return 0


if __name__ == "__main__":
    sys.exit(main())
