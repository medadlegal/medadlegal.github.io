#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يبني صفحات القوانين الجديدة (العقوبات، إيجار الأماكن) من ملفات JSON.

    python3 library/laws/_build_more.py

بيستخدم نفس هيدر/فوتر/ستايل مكتبة القوانين من _build.py عشان الشكل يفضل واحد.
كل قانون في ملف مستقل: <slug>.json بنفس شكل _data.json.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import _build as B  # noqa: E402  (نفس الستايل والهيدر والفوتر)

E = B.E
ar = B.ar
SITE = B.SITE

LAWS = [
    ("penal", "قانون العقوبات", "الكتاب الأول والثاني والثالث",
     "أحكام عامة، الجرائم المضرة بالمصلحة العامة، والجرائم المضرة بأفراد الناس — بما فيها الضرب والجرح والقتل."),
    ("rent", "قانون إيجار الأماكن", "الباب الأول — إيجار الأماكن",
     "تأجير وبيع الأماكن وتنظيم العلاقة بين المؤجر والمستأجر: الأجرة، الزيادة، الإخلاء، والطعن على قرارات اللجان."),
]


def law_page(slug, d, blurb):
    law = d["law"]
    arts = d["articles"]
    url = SITE + "/library/laws/" + slug + "/"
    title = law["title"] + " — نصوص المواد بمصدرها | مِداد للمحاماة"
    desc = law["instrument"] + ": " + str(len(arts)) + " مادة منقولة من " + law["license"] + \
        "، مع رابط المصدر وتنبيه إن النص محتاج مطابقة على الجريدة الرسمية."
    bc = {"@type": "BreadcrumbList", "@id": url + "#breadcrumb", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "الرئيسية", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": "المكتبة", "item": SITE + "/library/"},
        {"@type": "ListItem", "position": 3, "name": "مكتبة القوانين", "item": SITE + "/library/laws/"},
        {"@type": "ListItem", "position": 4, "name": law["title"], "item": url}]}
    page = {"@type": "CollectionPage", "@id": url + "#webpage", "url": url, "name": law["title"],
            "inLanguage": "ar", "isPartOf": {"@id": SITE + "/#website"}, "description": desc,
            "breadcrumb": {"@id": url + "#breadcrumb"}}
    h = B.head(title, desc, url, [bc, page])

    chips = [
        ("التشريع", law["instrument"]),
        ("نطاق المواد", "من المادة " + ar(law["first"]) + " إلى " + ar(law["last"])),
        ("عدد المواد المنشورة", ar(len(arts))),
        ("المصدر", '<a href="' + E(law["source_url"]) + '" target="_blank" rel="noopener">' + E(law["license"]) + "</a>"),
        ("آخر مراجعة", law["checked"]),
    ]
    chips_html = "".join('<li class="chip"><b>' + E(k) + ":</b> " + v + "</li>" for k, v in chips)

    toc = "".join('<li><a href="#s' + str(s["n"]) + '">' + E(s["title"]) + " (" + ar(len(s["articles"])) + ")</a></li>"
                  for s in d["sections"])

    body = []
    for s in d["sections"]:
        body.append('<section class="sec" id="s' + str(s["n"]) + '"><h2>' + E(s["title"]) + "</h2>")
        for lab in s["articles"]:
            a = arts[lab]
            paras = "".join("<p>" + E(p) + "</p>" for p in a["paras"] if p)
            body.append('<article class="art" id="m' + E(lab.replace(" ", "-")) + '">'
                        '<h3><a href="#m' + E(lab.replace(" ", "-")) + '">المادة ' + E(lab) + "</a></h3>" + paras +
                        '<p class="src">المصدر: <a href="' + E(law["source_url"]) + '" target="_blank" rel="noopener">'
                        + E(law["license"]) + "</a> — راجع النص على الجريدة الرسمية قبل الاعتماد.</p></article>")
        body.append("</section>")

    main = ('<main id="main-content" data-pagefind-body>\n<div class="wrap lw">\n'
            '<nav class="breadcrumb" aria-label="مسار التنقل"><a href="/">الرئيسية</a><span>/</span>'
            '<a href="/library/">المكتبة</a><span>/</span><a href="/library/laws/">مكتبة القوانين</a><span>/</span>'
            '<span>' + E(law["title"]) + "</span></nav>\n"
            '<section class="page-head"><h1>' + E(law["title"]) + "</h1>"
            '<p class="sub">' + E(blurb) + "</p></section>\n"
            '<ul class="chips">' + chips_html + "</ul>\n"
            '<div class="box"><h2>اقرأ ده قبل ما تعتمد على النص</h2>'
            "<p>" + E(law["provenance"]) + "</p>"
            '<ul><li>النص منقول من نسخة منشورة على ويكي مصدر بترخيص ' + E(law["license"]) +
            "، وكل مادة معاها لينك المصدر.</li>"
            "<li>المواد المعدَّلة بعد صدور القانون مش معلَّم عليها كلها هنا — التعديل لازم يتأكد من الجريدة الرسمية.</li>"
            "<li>النص يفهمك القاعدة؛ تطبيقها على واقعة بعينها محتاج مراجعة محامي.</li></ul></div>\n"
            '<div class="box"><h2>المواد في الصفحة</h2><ul class="toc">' + toc + "</ul></div>\n"
            + "".join(body) +
            '\n<div class="cta"><h2>محتاج تربط النص بواقعة عندك؟</h2>'
            "<p>ابعت التفاصيل واحنا نراجعها.</p>"
            '<a class="btn-gold" href="/book/">اطلب استشارة</a>'
            '<a class="btn-ghost" href="/research/">دوّر في مركز البحث</a></div>\n')
    return h + B.CHROME + main + B.TAIL


if __name__ == "__main__":
    for slug, name, chapter, blurb in LAWS:
        p = os.path.join(HERE, slug + ".json")
        d = json.load(open(p, encoding="utf-8"))
        B.write("library/laws/" + slug + "/index.html", law_page(slug, d, blurb))
