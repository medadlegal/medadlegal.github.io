#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يبني صفحات «مكتبة القوانين» من _data.json.

    python3 library/laws/_build.py

بيقرا نص المواد من _data.json (اللي اتعمل من النص الرسمي واتطابق عليه)،
وبيستخدم هيدر/فوتر الموقع نفسه من library/index.html عشان الشكل يفضل واحد.
"""
import json, os, re, html

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
D = json.load(open(os.path.join(HERE, '_data.json'), encoding='utf-8'))
SRC = open(os.path.join(ROOT, 'library', 'index.html'), encoding='utf-8').read()
CHROME = SRC[SRC.index('<body>'):SRC.index('<main')]
TAIL = SRC[SRC.index('<footer'):]

CHROME = CHROME.replace(
    '<a class="dr-link" href="/library/"',
    '<a class="dr-link dr-sub" href="/library/laws/">مكتبة القوانين</a>\n  '
    '<a class="dr-link" href="/library/"')
TAIL = TAIL.replace('../assets/medad-cms.js', '/assets/medad-cms.js')
TAIL = TAIL.replace('<a href="/library/">المكتبة</a>',
                    '<a href="/library/">المكتبة</a><a href="/library/laws/">القوانين</a>')

E = html.escape
AR = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')
def ar(n): return str(n).translate(AR)

ETA = 'https://eta.gov.eg/sites/default/files/2024-10/law-17-1999.pdf'
L156 = 'https://www.manshurat.org/node/11799'
L158 = 'https://www.manshurat.org/node/28168'
RELS = 'https://www.manshurat.org/node/27015/relations'
MKSE = 'https://mksegypt.org/ar/laws/24120'
SITE = 'https://medadlegal.github.io'

CSS = """<style>
.lw h1{font-size:clamp(1.6rem,4vw,2.15rem);line-height:1.4;margin:0 0 10px}
.lw .sub{color:var(--ink-soft);margin:0 0 16px;font-size:1.02rem}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 20px;padding:0;list-style:none}
.chip{font-size:.8rem;border:1px solid var(--line);background:var(--surface);border-radius:999px;padding:5px 12px;color:var(--ink-soft)}
.chip b{color:var(--heading);font-weight:600}
.nums{display:grid;grid-template-columns:repeat(auto-fit,minmax(148px,1fr));gap:10px;margin:0 0 24px}
.numc{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:13px 14px}
.numc b{display:block;color:var(--gold-text);font-size:1.12rem;line-height:1.5}
.numc span{font-size:.84rem;color:var(--ink-soft);line-height:1.7}
.numc span a{color:var(--gold-text);text-decoration:underline;text-underline-offset:3px}
.box{background:var(--surface);border:1px solid var(--line);border-inline-start:3px solid var(--gold);border-radius:14px;padding:15px 18px;margin:0 0 24px}
.box h2{font-size:1rem;margin:0 0 8px;color:var(--gold-text)}
.box p,.box li{font-size:.94rem;color:var(--ink-soft);line-height:1.9}
.box ul{margin:0;padding-inline-start:20px}
.box a{color:var(--gold-text)}
.toc{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:2px}
.toc a{display:block;font-size:.9rem;color:var(--ink);padding:6px 0;text-decoration:none}
.toc a:hover{color:var(--gold-text);text-decoration:underline}
.sec{margin:36px 0 0}
.sec>h2{font-size:1.12rem;margin:0 0 14px;padding-bottom:8px;border-bottom:1px solid var(--line);color:var(--heading)}
.art{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:15px 18px;margin:0 0 10px;scroll-margin-top:90px}
.art h3{margin:0 0 8px;font-size:.98rem;color:var(--gold-text);display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.art h3 a{color:inherit;text-decoration:none}
.art h3 a:hover{text-decoration:underline}
.art p{margin:0 0 7px;font-size:.99rem;line-height:1.95;color:var(--ink)}
.art p:last-of-type{margin-bottom:0}
.art .src{margin:9px 0 0;font-size:.75rem;color:var(--ink-soft);border-top:1px dashed var(--line);padding-top:7px;line-height:1.8}
.art .src a{color:var(--gold-text)}
.badge{font-size:.7rem;background:rgba(177,138,85,.16);border:1px solid var(--gold);color:var(--gold-text);border-radius:999px;padding:2px 9px;font-weight:500}
details.faq{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:12px 16px;margin:0 0 9px}
details.faq summary{cursor:pointer;font-weight:600;font-size:.98rem;color:var(--heading);list-style:none;display:flex;justify-content:space-between;gap:12px;align-items:flex-start}
details.faq summary::-webkit-details-marker{display:none}
details.faq summary::after{content:"+";color:var(--gold);font-weight:700;flex:none}
details.faq[open] summary::after{content:"−"}
details.faq p{margin:9px 0 0;color:var(--ink-soft);font-size:.94rem;line-height:1.9}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(235px,1fr));gap:12px;margin:0 0 24px}
@media(min-width:760px){.cards{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media print{details.faq>p{display:block!important}details.faq summary::after{content:""}}
.card{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:16px 18px;display:block;color:inherit;text-decoration:none}
a.card:hover{border-color:var(--gold);text-decoration:none}
.card h3{margin:0 0 6px;font-size:1.02rem;color:var(--heading)}
.card p{margin:0;font-size:.88rem;color:var(--ink-soft);line-height:1.85}
.card .soon{display:inline-block;margin-top:8px;font-size:.72rem;color:var(--gold-text);border:1px solid var(--line);border-radius:999px;padding:2px 9px}
.cta{background:var(--surface);border:1px solid var(--gold);border-radius:16px;padding:18px;margin:26px 0 10px;text-align:center}
.cta h2{font-size:1.05rem;margin:0 0 6px;color:var(--heading)}
.cta p{margin:0 0 12px;color:var(--ink-soft);font-size:.92rem}
.btn-gold{display:inline-block;background:var(--gold);color:#321923;font-weight:600;border-radius:999px;padding:10px 22px;text-decoration:none}
.btn-ghost{display:inline-block;border:1px solid var(--line);color:var(--ink);border-radius:999px;padding:9px 20px;text-decoration:none;margin-inline-start:8px}
</style>"""

def head(title, desc, url, extra_ld):
    ld = [{"@type": "Organization", "@id": SITE + "/#organization", "name": "مِداد للمحاماة"},
          {"@type": "WebSite", "@id": SITE + "/#website", "name": "مِداد للمحاماة", "url": SITE + "/"}]
    ld += extra_ld
    graph = {"@context": "https://schema.org", "@graph": ld}
    return (
        '<!DOCTYPE html>\n<html lang="ar" dir="rtl"><head><script>try{var t=localStorage.getItem("medad-theme");'
        'document.documentElement.setAttribute("data-theme",t==="light"?"light":"dark");}catch(e){'
        'document.documentElement.setAttribute("data-theme","dark");}</script><meta charset="UTF-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">\n'
        '<title>' + E(title) + '</title><meta name="description" content="' + E(desc) + '">\n'
        '<meta name="robots" content="index,follow"><meta name="theme-color" content="#321923">\n'
        '<link rel="canonical" href="' + url + '">\n'
        '<meta property="og:type" content="website"><meta property="og:title" content="' + E(title) + '">'
        '<meta property="og:description" content="' + E(desc) + '"><meta property="og:url" content="' + url + '">'
        '<meta property="og:site_name" content="مِداد للمحاماة"><meta property="og:locale" content="ar_EG">'
        '<meta property="og:image" content="' + SITE + '/og-image.jpg"><meta property="og:image:width" content="1200">'
        '<meta property="og:image:height" content="675"><meta name="twitter:card" content="summary_large_image">'
        '<meta name="twitter:title" content="' + E(title) + '"><meta name="twitter:description" content="' + E(desc) + '">'
        '<meta name="twitter:image" content="' + SITE + '/og-image.jpg">\n'
        '<link rel="preload" as="font" type="font/woff2" href="/assets/fonts/cairo-arabic.woff2" crossorigin>'
        '<link rel="stylesheet" href="/assets/site-fonts.33b655f5.css"><link rel="stylesheet" href="/assets/fonts/cairo.css">'
        '<link rel="stylesheet" href="/assets/medad-profile.css"><script src="/assets/medad-profile.js" defer></script>\n'
        '<link rel="stylesheet" href="/assets/medad-drawer.css?v=6"><link rel="stylesheet" href="/assets/medad-bar.css?v=15">\n'
        '<script type="application/ld+json">' + json.dumps(graph, ensure_ascii=False, separators=(',', ':')) + '</script>\n'
        '<link rel="icon" href="/assets/medad-mark.svg" type="image/svg+xml">' + CSS + '</head>\n')


AR2 = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')

def fixrefs(text, link=True):
    """أرقام المواد في نص الصفحة (مش نص القانون): أرقام لاتينية + لينك للمادة."""
    def repl(m):
        n = m.group(1).translate(AR2)
        sub = (m.group(2) or '').translate(AR2)
        if not link:
            return 'المادة ' + n + sub
        return '<a href="#m' + n + '">المادة ' + n + '</a>' + sub
    text = re.sub(r'المادة\s*([٠-٩]+)((?:/[٠-٩]+)*)', repl, text)
    def repl2(m):
        return '(' + ('<a href="#m' + m.group(1).translate(AR2) + '">' + m.group(1).translate(AR2) + '</a>' if link else m.group(1).translate(AR2)) + ')'
    text = re.sub(r'\(م\.\s*([٠-٩]+)\)', repl2, text)
    return text

LAW = D['law']
ARTS = D['articles']

def art_block(n):
    a = ARTS[str(n)]
    badge = (' <span class="badge">' + E(a['amend']) + '</span>') if a['amend'] else ''
    src = ('المصدر: <a href="' + ETA + '" target="_blank" rel="noopener">النص الرسمي للقانون</a> — '
           'الجريدة الرسمية، العدد ١٩ مكرر، ١٧ مايو ١٩٩٩')
    if a['amend']:
        src += ' · التعديل: <a href="' + L156 + '" target="_blank" rel="noopener">قانون ١٥٦ لسنة ٢٠٠٤، ج.ر ٢٨ مكرر (أ)، ١٤ يوليو ٢٠٠٤</a>'
    ps = '\n'.join('<p data-cms="laws.cheque.m' + str(n) + '.p' + str(i + 1) + '">' + E(p) + '</p>'
                  for i, p in enumerate(a['paras']))
    return ('<article class="art" id="m' + str(n) + '">\n<h3><a href="#m' + str(n) + '">المادة ' + ar(n) + '</a>' + badge + '</h3>\n' + ps +
            '\n<p class="src">' + src + '</p>\n</article>\n')

FAQ = [
 ("إيه البيانات اللي لازم تكون في الشيك؟",
  "المادة ٤٧٣ بتشترط ستة بيانات: كلمة «شيك» مكتوبة في متن الصك وباللغة اللي اتكتب بيها، وأمر غير معلق على شرط بوفاء مبلغ معين من النقود مكتوب بالحروف والأرقام، واسم البنك المسحوب عليه، ومكان الوفاء، وتاريخ ومكان إصدار الشيك، واسم وتوقيع اللي أصدره."),
 ("ولو الشيك ناقص بيان من البيانات دي؟",
  "المادة ٤٧٤ بتقول الصك الناقص بيان مش شيك، إلا في حالتين: لو ناقص مكان الوفاء يُعتبر مستحق الوفاء في المكان اللي فيه المركز الرئيسي للبنك المسحوب عليه، ولو ناقص مكان الإصدار يُعتبر إنه صدر في موطن الساحب."),
 ("لو المبلغ مكتوب بالحروف والأرقام وهم مختلفين؟",
  "المادة ٤٧٦: العبرة عند الاختلاف تكون بالمبلغ المكتوب بالحروف."),
 ("إمتى أقدّم الشيك للبنك؟ وإيه ميعاد تقديمه؟",
  "المادة ٥٠٤: الشيك المسحوب في مصر والمستحق الوفاء فيها يتقدم للوفاء خلال ستة أشهر، والشيك المسحوب في بلد تاني والمستحق الوفاء في مصر خلال ثمانية أشهر. الميعاد بيبدأ من التاريخ المبين في الشيك، وتقديم الشيك لإحدى غرف المقاصة المعترف بها قانونًا بيعتبر في حكم تقديمه للوفاء."),
 ("الشيك بيتقادم إمتى؟",
  "المادة ٥٣١: دعاوى رجوع حامل الشيك على الساحب والمظهرين وغيرهم من الملتزمين بتتقادم بمضي سنة من تاريخ تقديمه للوفاء أو من تاريخ انقضاء ميعاد تقديمه، ودعوى الحامل على المسحوب عليه بمضي ثلاث سنوات، ودعاوى رجوع الملتزمين بعضهم على بعض بمضي سنة."),
 ("إيه عقوبة إصدار شيك بدون رصيد؟",
  "المادة ٥٣٤: يعاقب بالحبس وبغرامة لا تجاوز خمسين ألف جنيه أو بإحدى هاتين العقوبتين كل من ارتكب عمدًا أحد الأفعال المذكورة فيها. ولو عاد الجاني لارتكاب إحدى الجرائم دي خلال خمس سنوات من تاريخ الحكم عليه نهائيًا، تكون العقوبة الحبس والغرامة اللي لا تجاوز مائة ألف جنيه."),
 ("لو الساحب استرد الرصيد أو تصرف فيه بعد ما كتب الشيك؟",
  "ده فعل معاقب عليه في المادة ٥٣٤/١/ب: استرداد كل الرصيد أو بعضه أو التصرف فيه بعد إصدار الشيك بحيث يصبح الباقي لا يفي بقيمة الشيك."),
 ("ينفع أصالح الساحب بعد ما البلاغ اتقدم؟",
  "المادة ٥٣٤/٤ بتجيز للمجني عليه أو وكيله الخاص إنه يطلب من النيابة العامة أو المحكمة، وفي أي حالة كانت عليها الدعوى، إثبات صلحه مع المتهم. الصلح بينقضي الدعوى الجنائية ولو كانت مرفوعة بالادعاء المباشر، والنيابة تأمر بوقف تنفيذ العقوبة لو حصل الصلح أثناء تنفيذها ولو بعد ما الحكم بقى باتًا."),
 ("اللي بيظهّر الشيك لغيره وهو عارف إنه بدون رصيد؟",
  "المادة ٥٣٤/٢: يعاقب بالعقوبة ذاتها كل من ظهّر لغيره شيكًا تظهيرًا ناقلًا للملكية، أو سلّمه شيكًا مستحق الدفع لحامله، مع علمه بأنه ليس له مقابل وفاء يفي بكامل قيمته أو أنه غير قابل للصرف."),
 ("موظف البنك لو قال معلومة غلط عن الرصيد أو رفض الصرف من غير سبب؟",
  "المادة ٥٣٣ بتعاقب الموظف بغرامة لا تقل عن ثلاثة آلاف جنيه ولا تجاوز عشرة آلاف جنيه في حالات منها: التصريح على خلاف الحقيقة بعدم وجود مقابل وفاء، والرفض بسوء نية لوفاء شيك له مقابل وفاء كامل أو جزئي ولم يُقدَّم بشأنه اعتراض صحيح، وتسليم عميل دفتر شيكات من غير البيانات المطلوبة. والبنك مسؤول بالتضامن مع موظفيه عن العقوبات المالية."),
 ("إيه اللي بيحصل بعد الحكم بالإدانة؟",
  "المادة ٥٣٧: المحكمة يجوز لها أن تأمر بنشر الحكم على نفقة المحكوم عليه في مجلة الأحكام اللي يصدرها الاتحاد العام للغرف التجارية المصرية، وفي حالة العود يجوز لها أن تأمر بسحب دفتر الشيكات منه ومنع إعطائه دفاتر جديدة لمدة تعينها، والنيابة العامة بتبلغ الأمر للبنوك."),
]

FAQ_REFS = [473, 474, 476, 504, 531, 534, 534, 534, 534, 533, 537]

def faq_html():
    out = []
    for i, ((q, a), ref) in enumerate(zip(FAQ, FAQ_REFS), 1):
        src = '<a href="#m' + str(ref) + '">المادة ' + str(ref) + '</a>'
        out.append('<details class="faq"><summary data-cms="laws.cheque.faq' + str(i) + '.q">' + E(q) + '</summary>'
                   '<p data-cms="laws.cheque.faq' + str(i) + '.a">'
                   + fixrefs(E(a), link=False) + '</p><p class="fsrc">مصدر الإجابة: '
                   + src + '</p></details>')
    return '\n'.join(out)

def faq_ld():
    return {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q,
         "acceptedAnswer": {"@type": "Answer", "text": re.sub(r'([٠-٩]+)', lambda m: m.group(1).translate(AR2), a)}} for q, a in FAQ]}

def law_page():
    url = SITE + '/library/laws/cheque/'
    title = 'قانون الشيك — نص المواد ٤٧٢ إلى ٥٣٩ من قانون التجارة | مِداد'
    desc = ('نصوص مواد الشيك في قانون التجارة المصري رقم ١٧ لسنة ١٩٩٩ (المواد ٤٧٢–٥٣٩): '
            'بيانات الشيك، ميعاد التقديم، التقادم، وعقوبة الشيك بدون رصيد، مع مصدر كل مادة وأسئلة شائعة.')
    bc = {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "الرئيسية", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": "المكتبة", "item": SITE + "/library/"},
        {"@type": "ListItem", "position": 3, "name": "مكتبة القوانين", "item": SITE + "/library/laws/"},
        {"@type": "ListItem", "position": 4, "name": "قانون الشيك", "item": url}]}
    page = {"@type": "WebPage", "@id": url + '#webpage', "url": url,
            "name": "قانون الشيك — نصوص المواد", "inLanguage": "ar",
            "isPartOf": {"@id": SITE + "/#website"}, "description": desc,
            "breadcrumb": {"@id": url + '#breadcrumb'}}
    bc["@id"] = url + '#breadcrumb'
    legs = {"@type": "Legislation", "@id": url + '#law',
            "name": "قانون التجارة — الفصل الثالث: الشيك",
            "legislationIdentifier": "قانون التجارة رقم ١٧ لسنة ١٩٩٩",
            "legislationDate": "1999-05-17", "legislationJurisdiction": "EG",
            "inLanguage": "ar", "url": url}
    h = head(title, desc, url, [bc, page, legs, faq_ld()])

    toc = '\n'.join('<li><a href="#sec' + str(s['n']) + '">' + ar(s['n']) + ' — ' + E(s['title']) +
                    ' <span style="color:var(--ink-soft);font-size:.8rem">(المواد ' +
                    ar(s['articles'][0]) + '–' + ar(s['articles'][-1]) + ')</span></a></li>'
                    for s in D['sections'])
    body = []
    for s in D['sections']:
        body.append('<section class="sec" id="sec' + str(s['n']) + '"><h2>' + ar(s['n']) + ' — ' +
                    E(s['title']) + '</h2>\n' + ''.join(art_block(n) for n in s['articles']) + '</section>\n')

    main = ('<main id="main-content" data-pagefind-body>\n<div class="wrap lw">\n'
        '<nav class="breadcrumb" aria-label="مسار التنقل"><a href="/">الرئيسية</a><span>/</span>'
        '<a href="/library/">المكتبة</a><span>/</span><a href="/library/laws/">مكتبة القوانين</a>'
        '<span>/</span><span>قانون الشيك</span></nav>\n'
        '<section class="page-head"><h1 data-cms="laws.cheque.title">قانون الشيك</h1>'
        '<p class="sub" data-cms="laws.cheque.sub">نصوص المواد ٤٧٢–٥٣٩ من قانون التجارة المصري، بنصها ومصدرها، مع بيان التعديلات.</p></section>\n'
        '<ul class="chips"><li class="chip">القانون: <b>التجارة رقم ١٧ لسنة ١٩٩٩</b></li>'
        '<li class="chip">الفصل: <b>الثالث — الشيك</b></li>'
        '<li class="chip">المواد: <b>٤٧٢–٥٣٩</b></li>'
        '<li class="chip">آخر مطابقة: <b>' + LAW['checked'] + '</b></li></ul>\n'
        '<div class="nums">'
        '<div class="numc"><b>٦ أشهر</b><span>الشيك المسحوب في مصر — البند ١ من <a href="#m504">المادة 504</a></span></div>'
        '<div class="numc"><b>٨ أشهر</b><span>شيك مسحوب خارج مصر — البند ٢ من <a href="#m504">المادة 504</a></span></div>'
        '<div class="numc"><b>سنة</b><span>تقادم رجوع الحامل على الساحب — البند ١ من <a href="#m531">المادة 531</a></span></div>'
        '<div class="numc"><b>50 ألف</b><span>أقصى غرامة في <a href="#m534">المادة 534</a></span></div></div>\n'
        '<div class="box"><h2>قبل ما تقرا المواد</h2><p>ده الفصل الخاص بالشيك من قانون التجارة. '
        'الشيك اللي بيتحرر في مصر لازم يكون على نموذج البنك المسحوب عليه (<a href="#m475">المادة 475</a>)، والبيانات الأساسية في <a href="#m473">المادة 473</a>. '
        'لو الشيك ارتد لعدم كفاية الرصيد، فالمهم ليك: <a href="#m504">المادة 504</a> (الميعاد) و'
        '<a href="#m531">المادة 531</a> (التقادم) و<a href="#m534">المادة 534</a> (العقوبة والصلح). '
        'وفي مقالات مِداد: <a href="/articles/bounced-cheque-egypt/">الشيك المرتد في مصر</a>.</p></div>\n'
        '<div class="box"><h2>فهرس المواد</h2><ul class="toc">' + toc + '</ul></div>\n'
        '<div class="box" id="notice"><h2>تنبيه قبل النص</h2>'
        '<p>من هنا لتحت: <b>نص القانون</b>، منقول من الجريدة الرسمية ومطابق عليها. '
        'الشرح والتلخيص في الصفحة دي — صندوق «قبل ما تقرا المواد» والأسئلة الشائعة — كلام مِداد، مش جزء من النص.</p>'
        '<p>الأحكام الخاصة بالشيك معمول بها من <b>١ أكتوبر ٢٠٠٥</b> (المادة الثالثة من مواد الإصدار، '
        'بعد تعديلها بالقانون ١٥٨ لسنة ٢٠٠٣)، والشيكات اللي تاريخها ثابت قبل ١ أكتوبر ٢٠٠٦ بتطبق عليها الأحكام القديمة.</p></div>\n'
        + ''.join(body) +
        '<section class="sec" id="faq"><h2 data-cms="laws.cheque.faq_title">أسئلة شائعة عن قانون الشيك</h2>\n' + faq_html() + '</section>\n'
        '<div class="box" id="amend"><h2>التعديلات على الفصل</h2><ul>'
        '<li>قانون رقم ١٥٨ لسنة ٢٠٠٣ (ج.ر العدد ٢٧، ٣ يوليو ٢٠٠٣) — عدّل المادة الأولى والثالثة من مواد الإصدار، يعني تاريخ العمل بأحكام الشيك (بقى ١ أكتوبر ٢٠٠٥ بدل ٢٠٠٣)، ومش مواد الفصل نفسه؛ عشان كده مفيش مادة في الفصل متعلّمة بيه.</li>'
        '<li>قانون رقم ١٥٦ لسنة ٢٠٠٤ (ج.ر العدد ٢٨ مكرر (أ)، ١٤ يوليو ٢٠٠٤) — استبدل ميعاد تقديم الشيك '
        '(<a href="#m504">المادة 504</a>) ومدة التقادم (<a href="#m531">المادة 531</a>)، وأضاف بندًا لـ'
        '<a href="#m482">المادة 482</a> واستبدل الفقرة ٢ من <a href="#m503">المادة 503</a> والبند ١ من '
        '<a href="#m537">المادة 537</a>.</li>'
        '<li>التعديلان فوق منشوران على منصة «منشورات قانونية»: '
        '<a href="' + RELS + '" target="_blank" rel="noopener">صفحة التعديلات المرتبطة بقانون التجارة ١٧ لسنة ١٩٩٩</a>.</li>'
        '<li>النص المنشور في الصفحة دي هو النص بعد التعديلين دول. ولو صدر تعديل بعدهم على الفصل، بيتضاف هنا بتاريخه ورقم عدده.</li>'
        '</ul></div>\n'
        '<div class="box" id="sources"><h2>المصادر ومنهج النقل</h2><ul>'
        '<li>النص الرسمي: <a href="' + ETA + '" target="_blank" rel="noopener">قانون التجارة رقم ١٧ لسنة ١٩٩٩ — نسخة منشورة على موقع مصلحة الضرائب المصرية</a> '
        '(الجريدة الرسمية، العدد ١٩ مكرر، ١٧ مايو ١٩٩٩).</li>'
        '<li>نصوص التعديل: <a href="' + L156 + '" target="_blank" rel="noopener">قانون ١٥٦ لسنة ٢٠٠٤</a> و'
        '<a href="' + L158 + '" target="_blank" rel="noopener">قانون ١٥٨ لسنة ٢٠٠٣</a> (صور الجريدة الرسمية).</li>'
        '<li>مطابقة النسخ: <a href="' + MKSE + '" target="_blank" rel="noopener">أرشيف «الذاكرة» القانونية</a>.</li>'
        '<li>كل مادة في الصفحة دي مكتوب تحتها مصدرها. المواد المعدَّلة معلَّم عليها، والنص المنشور هو النص المعدَّل.</li>'
        '</ul><p style="margin:8px 0 0">النصوص منقولة من النسخ المنشورة أعلاه ومطابقة عليها، ومش بديل عن مراجعة الجريدة الرسمية '
        'أو استشارة قانونية لحالة بعينها.</p></div>\n'
        '<div class="cards">'
        '<a class="card" href="/articles/bounced-cheque-egypt/"><h3>الشيك المرتد في مصر</h3>'
        '<p>الميعاد والعقوبة وخطوات استرداد الحق.</p></a>'
        '<a class="card" href="/articles/trust-receipt-egypt/"><h3>إيصال الأمانة</h3>'
        '<p>الفرق بينه وبين الشيك ومسؤوليته الجنائية.</p></a>'
        '<a class="card" href="/articles/blank-signature-egypt/"><h3>التوقيع على ورقة فاضية</h3>'
        '<p>خطر الورقة البيضاء والتوقيع من غير بيانات.</p></a></div>\n'
        '<div class="cta"><h2>عندك شيك ارتد أو ميعاد قرب؟</h2>'
        '<p>مِداد للمحاماة — استشارة في الشيكات والتحصيل.</p>'
        '<a class="btn-gold" href="/book/">اطلب استشارة</a>'
        '<a class="btn-ghost" href="/tools/deadlines/">احسب آخر ميعاد</a></div>\n'
        '<script>window.addEventListener("beforeprint",function(){document.querySelectorAll("details").forEach(function(d){d.open=true})});</script>\n')
    return h + CHROME + main + TAIL

IDX_FAQ = [
 ("هل نصوص القوانين في المكتبة رسمية؟",
  "النصوص بتتنقل من نسخ منشورة رسميًا (الجريدة الرسمية أو نسخة رسمية منشورة على موقع حكومي)، وكل مادة مكتوب تحتها مصدرها، وتاريخ آخر مطابقة في أعلى الصفحة. الصفحة مش بديل عن نص الجريدة الرسمية."),
 ("ليه بتكتبوا المواد مادة مادة بمصدرها؟",
  "عشان تقدر تتأكد بنفسك من أي نص قبل ما تبني عليه قرار، وتشوف هل المادة اتعدلت ولا لأ. المواد المعدَّلة معلَّم عليها وبنكتب قانون التعديل ورقم العدد في الجريدة الرسمية."),
 ("إمتى تنزل قوانين تانية؟",
  "بنشتغل قانون واحد في المرة: الشيك نزل الأول، وبعده الإيجار القديم والجديد، وقانون العمل، وقانون الأسرة. الصفحة بتتحدث لما كل قانون يخلص مراجعته."),
]

def idx_page():
    url = SITE + '/library/laws/'
    title = 'مكتبة القوانين — نصوص قانونية بمصادرها | مِداد للمحاماة'
    desc = ('مكتبة القوانين في مِداد: نصوص القوانين المصرية المهمة مادة مادة، بمصدر كل مادة وبيان تعديلاتها، '
            'وأسئلة شائعة لكل قانون. أول قانون: الشيك في قانون التجارة رقم ١٧ لسنة ١٩٩٩.')
    bc = {"@type": "BreadcrumbList", "@id": url + '#breadcrumb', "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "الرئيسية", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": "المكتبة", "item": SITE + "/library/"},
        {"@type": "ListItem", "position": 3, "name": "مكتبة القوانين", "item": url}]}
    page = {"@type": "CollectionPage", "@id": url + '#webpage', "url": url,
            "name": "مكتبة القوانين", "inLanguage": "ar",
            "isPartOf": {"@id": SITE + "/#website"}, "description": desc,
            "breadcrumb": {"@id": url + '#breadcrumb'}}
    faq = {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
        for q, a in IDX_FAQ]}
    h = head(title, desc, url, [bc, page, faq])
    faqs = '\n'.join('<details class="faq"><summary>' + E(q) + '</summary><p>' + E(a) + '</p></details>'
                     for q, a in IDX_FAQ)
    main = ('<main id="main-content" data-pagefind-body>\n<div class="wrap lw">\n'
        '<nav class="breadcrumb" aria-label="مسار التنقل"><a href="/">الرئيسية</a><span>/</span>'
        '<a href="/library/">المكتبة</a><span>/</span><span>مكتبة القوانين</span></nav>\n'
        '<section class="page-head"><h1>مكتبة القوانين</h1>'
        '<p class="sub">نصوص القوانين المصرية اللي بتتكرر في أسئلة الناس، مادة مادة، بمصدرها وبيان تعديلاتها.</p></section>\n'
        '<div class="cards">'
        '<a class="card" href="/library/laws/cheque/"><h3>قانون الشيك</h3>'
        '<p>المواد ٤٧٢–٥٣٩ من قانون التجارة رقم ١٧ لسنة ١٩٩٩: بيانات الشيك، ميعاد التقديم، التقادم، '
        'وعقوبة الشيك بدون رصيد.</p></a>'
        '<div class="card"><h3>الإيجار القديم والجديد</h3>'
        '<p>أحكام العلاقة الإيجارية والقوانين المعدِّلة لها.</p><span class="soon">قيد الإعداد</span></div>'
        '<div class="card"><h3>قانون العمل</h3>'
        '<p>قانون العمل رقم ١٤ لسنة ٢٠٢٥ وما قبله من قواعد نافذة.</p><span class="soon">قيد الإعداد</span></div>'
        '<div class="card"><h3>قانون الأسرة</h3>'
        '<p>أحكام الأحوال الشخصية: النفقة، الحضانة، الطلاق والخلع.</p><span class="soon">قيد الإعداد</span></div>'
        '</div>\n'
        '<div class="box"><h2>إزاي بنكتب النص هنا</h2><ul>'
        '<li>النص بيتنقل من نسخة رسمية منشورة، ومفيش نص من الذاكرة.</li>'
        '<li>كل مادة مكتوب تحتها مصدرها، والمواد المعدَّلة معلَّم عليها بقانون التعديل ورقم عدد الجريدة الرسمية.</li>'
        '<li>لو مش لاقيين نص موثوق لمادة، مش بنكتبها.</li>'
        '<li>كل قانون بيتعرض على مراجعة قانونية قبل ما ينشر.</li></ul></div>\n'
        '<div class="box"><h2>إمتى تستخدم النص وإمتى تسأل محامي</h2><p>النص هنا يفهمك القاعدة والمواعيد والعقوبات. '
        'لكن تطبيقها على واقعة بعينها بيعتمد على الشيك نفسه والمستندات والمواعيد، وده اللي محتاج مراجعة محامي.</p></div>\n'
        '<section class="sec"><h2>أسئلة شائعة</h2>\n' + faqs + '</section>\n'
        '<div class="cta"><h2>محتاج تفهم موقفك في واقعة معينة؟</h2>'
        '<p>ابعت تفاصيل حالتك واحنا نراجعها.</p>'
        '<a class="btn-gold" href="/book/">اطلب استشارة</a>'
        '<a class="btn-ghost" href="/articles/">المقالات</a></div>\n')
    return h + CHROME + main + TAIL

def write(path, txt):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, 'w', encoding='utf-8').write(txt)
    print('wrote', path, len(txt), 'bytes')

if __name__ == '__main__':
    write('library/laws/index.html', idx_page())
    write('library/laws/cheque/index.html', law_page())
