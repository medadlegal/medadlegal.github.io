#!/usr/bin/env python3
"""طبقة تصميم v2 — بتتطبّق جوه كتابة الصفحات نفسها.

المشكلة اللي الملف ده بيحلها: `sync_pages.py` بيعيد بناء index/founder/book/legal
من محتوى الداشبورد كل ربع ساعة، فأي تعديل HTML مباشر على الصفحات دي بيتمسح.
عشان كده التحويل بقى خطوة جوه الكاتب نفسه (cms_engine.save و build_articles)،
وبكده كل صفحة تتكتب — من الداشبورد أو من السكربت — تخرج بالتصميم الجديد.

التحويل:
- يشيل بلوكات <style> القديمة من الصفحة (الـ CSS بقى في /assets/medad-v2.css)
- يضمن إن كل الستايلشيتات المشتركة متوصّلة
- يوصّل medad-v2.css آخر واحد عشان يكسب
- يحط على <html> كلاس "v2 <نوع الصفحة>" و data-typo="legacy"

الأنواع المدعومة دلوقتي: home / area / article.
أي نوع تاني (founder, book, contact, الأدوات...) بيعدّي زي ما هو لحد ما يبقى
له CSS في medad-v2.css.

الاستخدام اليدوي (اختياري):
  python3 _cms/v2.py --check     # يعرض بس، ما بيكتبش
  python3 _cms/v2.py --all       # يطبّق على الصفحات المدعومة كلها
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LINKS = [
    '<link href="/assets/site-fonts.33b655f5.css" rel="stylesheet">',
    '<link href="/assets/fonts/cairo.css" rel="stylesheet">',
    '<link href="/assets/medad-sticky.css" rel="stylesheet">',
    '<link href="/assets/medad-drawer.css" rel="stylesheet">',
    '<link href="/assets/medad-bar.css" rel="stylesheet">',
    '<link href="/assets/medad-motion.css" rel="stylesheet">',
    '<link href="/assets/medad-v2.css?v=1" rel="stylesheet">',
]

LEGAL_SLUGS = ['criminal', 'family', 'civil', 'corporate', 'realestate', 'labour', 'contracts',
               'arbitration', 'banking', 'business', 'company-formation', 'compensation',
               'administrative', 'cybercrime', 'foreigners', 'inheritance', 'insurance',
               'ip', 'it', 'litigation', 'socialins', 'tax']

# الأنواع اللي الـ CSS بتاعها اتبنى من الأول: بنشيل الستايل الداخلي القديم.
STRIP_KINDS = {'home', 'area', 'article'}

# صفحات بيكتبها السكربت ده ويقدر يطبّق عليها
TARGETS = [('index.html', 'home'), ('_cms/article.html', 'article')] + [
    ('legal/%s/index.html' % s, 'area') for s in LEGAL_SLUGS] + [
    ('founder/index.html', 'founder'),
    ('book/index.html', 'book'),
    ('contact/index.html', 'contact'),
    ('articles/index.html', 'index'),
    ('tools/index.html', 'tools'),
    ('apps/index.html', 'apps'),
    ('videos/index.html', 'videos'),
    ('about/index.html', 'about'),
    ('reviews/index.html', 'reviews'),
    ('library/index.html', 'library'),
    ('search/index.html', 'search'),
]


def kind_for_page(page):
    """نوع التصميم من اسم الصفحة اللي cms_engine بيستخدمه ('home' / 'legal/x')."""
    if page == 'home':
        return 'home'
    if page.startswith('legal/'):
        return 'area'
    return None


def apply_html(html, kind):
    """يرجّع HTML بعد تطبيق طبقة v2. آمن يتنفّذ أكتر من مرة (idempotent)."""
    if not kind or not html:
        return html

    m = re.search(r'<html([^>]*)>', html)
    if not m:
        return html
    attrs = m.group(1)
    old = re.search(r'class="([^"]*)"', attrs)
    old_classes = [c for c in (old.group(1).split() if old else [])
                   if c not in ('v2',) and c != kind]
    attrs = re.sub(r'\sclass="[^"]*"', '', attrs)
    attrs = re.sub(r'\sdata-typo="[^"]*"', '', attrs)
    classes = ' '.join(['v2', kind] + old_classes)
    tag = '<html%s class="%s" data-typo="legacy">' % (attrs, classes)
    html = html[:m.start()] + tag + html[m.end():]

    # الستايل الداخلي القديم بيتشال بس في الأنواع اللي الـ CSS بتاعها اتبنى.
    # الصفحات التانية عندها CSS خاص بكل واحدة، فبنسيبه ونغطّي عليه بالسكين.
    if kind in STRIP_KINDS:
        html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.S)

    head_end = html.find('</head>')
    if head_end < 0:
        return html
    head = html[:head_end]
    add = []
    for link in LINKS:
        key = re.search(r'href="([^"]+)"', link).group(1).split('?')[0]
        if key not in head:
            add.append(link)
    if add:
        html = html[:head_end] + ''.join(add) + html[head_end:]
    return html


def apply_file(path, kind, write=True):
    p = path if os.path.isabs(path) else os.path.join(ROOT, path)
    with open(p, encoding='utf-8') as fh:
        old = fh.read()
    new = apply_html(old, kind)
    changed = new != old
    if changed and write:
        with open(p, 'w', encoding='utf-8') as fh:
            fh.write(new)
    return changed


def main(argv):
    check = '--check' in argv
    report = []
    for path, kind in TARGETS:
        p = os.path.join(ROOT, path)
        if not os.path.exists(p):
            continue
        changed = apply_file(p, kind, write=not check)
        report.append((path, kind, changed))
    print('v2 layer%s' % (' (check only)' if check else ''))
    for path, kind, changed in report:
        print('  %-32s %-8s %s' % (path, kind, 'changed' if changed else 'already v2'))
    print('  %d files, %d changed' % (len(report), sum(1 for _, _, c in report if c)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
