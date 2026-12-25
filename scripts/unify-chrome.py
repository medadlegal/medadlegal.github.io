# -*- coding: utf-8 -*-
"""One header and one footer for the whole site.

Every page carries its own copy of the header and the footer markup (the site is
static, there is no template step at request time), and those copies drifted into
23 header variants and 26 footer variants. This script holds the single canonical
header and footer and rewrites those two blocks in every page from them, so the
markup lives in one place again. Run it after any menu change:

    python3 scripts/unify-chrome.py           # write
    python3 scripts/unify-chrome.py --check   # report only

It does three things per page:
  1. replaces the site header block with CANONICAL_HEADER (aria-current on the
     link for the page's own section),
  2. replaces the site footer block with CANONICAL_FOOTER,
  3. makes sure the two stylesheets that style them (medad-core.css,
     medad-header.css) are linked.
Pages that are not site pages (verification files, redirects, build fixtures,
the dashboard, the apps shell) are skipped.
"""
import io, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

NAV = [
    ("/", "الرئيسية"),
    ("/legal/", "مجالات العمل"),
    ("/tools/", "الأدوات"),
    ("/situations/", "اعرف موقفك"),
    ("/apps/", "التطبيقات"),
    ("/articles/", "المقالات"),
    ("/videos/", "الفيديوهات"),
    ("/about/", "عن مِداد"),
    ("/founder/", "المؤسس"),
    ("/contact/", "تواصل"),
]

FOOT = [
    ("/sitemap/", "خريطة الموقع"),
    ("/", "الرئيسية"),
    ("/search/", "بحث"),
    ("/legal/", "مجالات العمل"),
    ("/tools/", "الأدوات"),
    ("/situations/", "اعرف موقفك"),
    ("/articles/", "المقالات"),
    ("/videos/", "الفيديوهات"),
    ("/members/", "الأعضاء"),
    ("/about/", "عن مِداد"),
    ("/founder/", "المؤسس"),
    ("/reviews/", "آراء العملاء"),
    ("/book/", "حجز استشارة"),
    ("/contact/", "تواصل"),
]

SEALS = ('<img class="brand-seal seal-gold" src="/assets/seal-44.png" '
         'srcset="/assets/seal-44.png 1x, /assets/seal-88.png 2x, /assets/seal-132.png 3x" '
         'sizes="(max-width:520px) 36px, 44px" alt="" width="44" height="44" aria-hidden="true" decoding="async">'
         '<img class="brand-seal seal-ink" src="/assets/seal-ink-44.png" '
         'srcset="/assets/seal-ink-44.png 1x, /assets/seal-ink-88.png 2x, /assets/seal-ink-132.png 3x" '
         'sizes="(max-width:520px) 36px, 44px" alt="" width="44" height="44" aria-hidden="true" decoding="async">')

WA = ('<a href="https://wa.me/201035718878" rel="noopener" target="_blank" style="display:inline-flex;align-items:center">'
      '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="currentColor" '
      'style="vertical-align:-2px;margin-inline-end:5px;flex:none"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5.1-1.3A10 10 0 1 0 12 2zm5.3 14.2c-.2.6-1.2 1.2-1.7 1.3-.4.1-1 .2-3.3-.7-2.8-1.1-4.6-4-4.8-4.2-.1-.2-1.1-1.5-1.1-2.9 0-1.4.7-2.1 1-2.4.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.4l.9 2.1c.1.2.1.4 0 .6l-.4.6c-.1.2-.3.3-.4.5-.2.2-.3.4-.1.6.2.3.8 1.3 1.8 2.2 1.2 1.1 2.3 1.4 2.6 1.6.3.1.5.1.7-.1l.9-1.1c.2-.3.4-.2.7-.1l2 .9c.3.2.5.2.6.4 0 .2 0 .8-.2 1.4z"></path></svg>واتساب</a>')

YT = ('<a href="https://www.youtube.com/@medadlegal" rel="noopener" target="_blank" style="display:inline-flex;align-items:center">'
      '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="currentColor" '
      'style="vertical-align:-2px;margin-inline-end:5px;flex:none"><path d="M23 12s0-3.8-.5-5.6c-.3-1-1.1-1.8-2.1-2C18.7 3.9 12 3.9 12 3.9s-6.7 0-8.4.5c-1 .3-1.8 1-2.1 2C1 8.2 1 12 1 12s0 3.8.5 5.6c.3 1 1.1 1.8 2.1 2 1.7.5 8.4.5 8.4.5s6.7 0 8.4-.5c1-.3 1.8-1 2.1-2 .5-1.7.5-5.6.5-5.6zM9.8 15.6V8.4l6.1 3.6-6.1 3.6z"></path></svg>يوتيوب</a>')

TEL = ('<div class="foot-wa">للاستشارات القانونية: <a aria-label="للاتصال على 01035718878" class="foot-tel-ic" '
       'href="tel:+201035718878" id="footWaNum" title="اتصال على 01035718878"><svg aria-hidden="true" viewBox="0 0 24 24">'
       '<path d="M6.6 10.8c1.2 2.3 3.1 4.2 5.4 5.4l1.8-1.8c.3-.3.7-.4 1-.2 1.1.4 2.2.6 3.4.6.6 0 1 .4 1 1V19c0 .6-.4 1-1 1C10.6 20 4 13.4 4 5c0-.6.4-1 1-1h3.2c.6 0 1 .4 1 1 0 1.2.2 2.3.6 3.4.1.4 0 .8-.3 1l-1.9 1.4z">'
       '</path></svg><span>للاتصال</span></a></div>')


def header_html(section):
    links = "".join(
        '<a href="%s"%s>%s</a>' % (href, ' aria-current="page"' if href == section else "", label)
        for href, label in NAV)
    theme = ('<button aria-label="تبديل الوضع الليلي والصباحي" aria-pressed="false" class="icon-btn" onclick="toggleTheme()">'
             '<svg aria-hidden="true" class="lu lu-theme-moon"><use href="/assets/lucide-sprite.svg#moon"></use></svg>'
             '<svg aria-hidden="true" class="lu lu-theme-sun"><use href="/assets/lucide-sprite.svg#sun"></use></svg>'
             '<span class="only-drawer">الوضع الليلي / النهاري</span></button>')
    return ('<header><div class="container nav"><a aria-label="محمود هشام | مِداد للمحاماة" class="brand" href="/">'
            + SEALS +
            '<span class="brand-txt"><span class="brand-lat">Mahmoud Hesham | Medad</span></span></a>'
            '<nav class="nav-links" id="navLinks">' + links + theme + '</nav></div></header>')


def footer_html():
    links = "".join('<a href="%s">%s</a>' % (h, l) for h, l in FOOT)
    links += WA + YT
    links += '<a href="/legal-notice/">إشعار قانوني</a><a href="/privacy.html">سياسة الخصوصية</a>'
    return ('<footer><div class="container"><div class="foot">'
            '<div><a class="brand" href="/">' +
            SEALS.replace('class="brand-seal seal-gold"', 'class="lk seal-gold"').replace('class="brand-seal seal-ink"', 'class="lk seal-ink"') +
            '<span class="sr-only" data-i18n="brand">محمود هشام — مِداد للمحاماة</span></a>'
            '<small data-i18n="footTag">مِداد للمحاماة</small></div>'
            '<div class="foot-links" id="footLinks">' + links + '</div>' + TEL +
            '<div class="credit" data-i18n="credit">محمود هشام محمود أبو الفضل — مِداد للمحاماة © 2026. جميع الحقوق محفوظة.</div>'
            '</div></div><div class="container"><div class="trust-note">المحتوى مبني على القانون المصري · '
            'الرد على الاستفسارات خلال يوم عمل واحد · المسؤول عن المحتوى: محمود هشام.</div></div></footer>')


def section_of(path):
    p = "/" + path.replace(os.sep, "/")
    for href, _ in NAV:
        if href != "/" and p.startswith(href):
            return href
    return "/"


def pick_blocks(html):
    """Return (header_span, footer_span) spans of the site chrome, or (None, None)."""
    hs = None
    for m in re.finditer(r'<header\b.*?</header>', html, re.S):
        blk = m.group(0)
        if (('class="brand"' in blk and ('navLinks' in blk or 'nav-links' in blk or 'class="nav"' in blk))
                or 'mh-header' in blk or 'mh-bar' in blk):
            hs = m.span(); break
    fs = None
    for m in re.finditer(r'<footer\b.*?</footer>', html, re.S):
        blk = m.group(0)
        if ('foot-links' in blk or 'class="foot"' in blk or 'site-foot' in blk or 'foot-grid' in blk
                or 'class="ft"' in blk):
            if fs is None or len(blk) > (fs[1] - fs[0]):
                fs = m.span()
    return hs, fs


SKIP_DIRS = ('design/', 'admin/', 'apps/', '_auto/', '_cms/', '_video/', 'node_modules/')


def pages():
    out = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel = os.path.relpath(dirpath, ROOT).replace(os.sep, "/")
        if rel.startswith(SKIP_DIRS) or rel in ('apps', 'admin') or '/.' in rel:
            continue
        for fn in filenames:
            if not fn.endswith('.html'):
                continue
            relf = (rel + '/' + fn) if rel != '.' else fn
            if relf in ('app.html', 'mahmoud-hesham.html') or relf.startswith('google'):
                continue
            out.append(relf)
    return sorted(out)


def ensure_css(html):
    add = []
    if 'medad-core.css' not in html:
        add.append('<link rel="stylesheet" href="/assets/medad-core.css?v=1">')
    if 'medad-header.css' not in html:
        add.append('<link rel="stylesheet" href="/assets/medad-header.css?v=15">')
    if add and '</head>' in html:
        html = html.replace('</head>', "".join(add) + '</head>', 1)
    return html


def main():
    check = '--check' in sys.argv
    hdr, ftr = header_html('/'), footer_html()
    changed = skipped = same = 0
    for rel in pages():
        path = os.path.join(ROOT, rel)
        html = io.open(path, encoding='utf-8').read()
        hs, fs = pick_blocks(html)
        if not hs and not fs:
            skipped += 1
            print('skip (no chrome)', rel)
            continue
        if hs:
            html = html[:hs[0]] + header_html(section_of(rel)) + html[hs[1]:]
        else:
            html = re.sub(r'(<body[^>]*>)', r'\1' + header_html(section_of(rel)).replace('\\', '\\\\'), html, count=1)
        hs2, fs2 = pick_blocks(html)
        if fs2:
            new = html[:fs2[0]] + ftr + html[fs2[1]:]
        else:
            new = html.replace('</body>', ftr + '</body>', 1)
        new = ensure_css(new)
        if new == html:
            same += 1
            continue
        changed += 1
        if not check:
            io.open(path, 'w', encoding='utf-8').write(new)
        print(('would change ' if check else 'changed ') + rel)
    print('pages changed: %d, already canonical: %d, skipped: %d' % (changed, same, skipped))


if __name__ == '__main__':
    main()
