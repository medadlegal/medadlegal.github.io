#!/usr/bin/env python3
"""MEDAD CMS engine.

Turns the hand-written pages into a data-driven site:

  patch    add data-section / data-cms / data-cms-list attributes to the HTML
           (idempotent, safe to run again)
  extract  read the patched pages and write _cms/seed/site_content.json
  render   render the pages from a content JSON (verification + static sync)
  sql      generate sql/04-cms.sql from the seed JSON

The same keys are used by assets/medad-cms.js, which renders the same values
in the browser from Supabase. Keep the two in step.
"""
import json
import os
import re
import sys

from bs4 import BeautifulSoup, NavigableString

import pages_extra

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = os.path.join(ROOT, '_cms', 'seed', 'site_content.json')

# eyebrow text -> section key (order in the file does not matter)
SECTIONS = {
    'SERVICES': 'services',
    'PRACTICE AREAS': 'areas',
    'HOW IT WORKS': 'how',
    'YOUTUBE': 'youtube',
    'FOUNDER': 'founder',
    'PARTNERSHIP': 'partnership',
    'FAQ': 'faq',
    'CONSULTATION': 'consult',
    'LEGAL INSIGHTS': 'articles',
    'KNOWLEDGE RESOURCES': 'knowledge',
    'ABOUT': 'about',
    'CONTACT': 'contact',
}

SECTION_LABELS = {
    'hero': 'الهيرو (أول الشاشة)',
    'services': 'الخدمات القانونية',
    'areas': 'مجالات العمل',
    'how': 'كيف نبدأ',
    'youtube': 'فيديوهات يوتيوب',
    'founder': 'المؤسس (مختصر الرئيسية)',
    'partnership': 'الشراكة',
    'faq': 'الأسئلة الشائعة',
    'consult': 'اطلب استشارة',
    'articles': 'أحدث المقالات',
    'knowledge': 'مصادر المعرفة',
    'about': 'عن مِداد',
    'contact': 'تواصل',
}

PAGES = {
    'home': 'index.html',
    'founder': 'founder/index.html',
    'book': 'book/index.html',
}

# صفحات مجالات العمل: كلها على نفس القالب، فالبلوكات بتتولّد من الصفحة نفسها
LEGAL_SLUGS = ['criminal', 'family', 'civil', 'corporate', 'realestate', 'labour', 'contracts',
               'arbitration', 'banking', 'business', 'company-formation', 'compensation',
               'administrative', 'cybercrime', 'foreigners', 'inheritance', 'insurance',
               'ip', 'it', 'litigation', 'socialins', 'tax',
               'state-council', 'military-courts']
for _slug in LEGAL_SLUGS:
    PAGES['legal/' + _slug] = 'legal/%s/index.html' % _slug

# (key, page, selector, kind, label, hint)
BLOCKS = [
    # ---------------- الرئيسية ----------------
    ('home.hero.badge', 'home', 'section[data-section="hero"] .hp span', 'text', 'سطر التعريف فوق الاسم', ''),
    ('home.hero.photo', 'home', 'section[data-section="hero"] .hp img', 'image', 'صورة الهيرو', ''),
    ('home.hero.kick', 'home', 'section[data-section="hero"] .kick', 'text', 'الكلمة الصغيرة فوق العنوان', ''),
    ('home.hero.title', 'home', 'section[data-section="hero"] h1', 'text', 'العنوان الرئيسي', ''),
    ('home.hero.sub', 'home', 'section[data-section="hero"] .ar', 'text', 'الجملة تحت العنوان', ''),
    ('home.hero.desc', 'home', 'section[data-section="hero"] .hsub', 'longtext', 'الوصف تحت الجملة', ''),
    ('home.hero.btn1', 'home', 'section[data-section="hero"] a.hero-primary', 'link', 'زر «اطلب استشارة»', ''),
    ('home.hero.btn2', 'home', 'section[data-section="hero"] a.hero-link', 'link', 'زر «تعرّف على المؤسس»', ''),

    ('home.services.eyebrow', 'home', 'section[data-section="services"] .eyebrow', 'text', 'عنوان القسم الصغير', ''),
    ('home.services.title', 'home', 'section[data-section="services"] h2', 'text', 'عنوان القسم', ''),
    ('home.services.cta', 'home', 'section[data-section="services"] a.btn-primary', 'link', 'زر أسفل الخدمات', ''),
    ('home.services.more', 'home', 'section[data-section="services"] p > a.more', 'link', 'رابط «المجالات التفصيلية»', ''),

    ('home.areas.eyebrow', 'home', 'section[data-section="areas"] .eyebrow', 'text', 'عنوان القسم الصغير', ''),
    ('home.areas.title', 'home', 'section[data-section="areas"] h2', 'text', 'عنوان القسم', ''),
    ('home.areas.more', 'home', '#areas > div.areas-head:nth-of-type(1) > a.more:nth-of-type(1)', 'link', 'رابط «كل المجالات»', ''),
    ('home.areas.scope', 'home', '#services > p.scope:nth-of-type(1)', 'longtext', 'سطر النطاق الجغرافي', ''),

    ('home.how.eyebrow', 'home', 'section[data-section="how"] .eyebrow', 'text', 'عنوان القسم الصغير', ''),
    ('home.how.title', 'home', 'section[data-section="how"] h2', 'text', 'عنوان القسم', ''),

    ('home.youtube.eyebrow', 'home', 'section[data-section="youtube"] .eyebrow', 'text', 'عنوان القسم الصغير', ''),
    ('home.youtube.title', 'home', '#learn > div.yt-card:nth-of-type(3) > h3:nth-of-type(1)', 'text', 'عنوان القسم', ''),
    ('home.youtube.lead', 'home', '#learn > div.yt-card:nth-of-type(3) > p.lead:nth-of-type(1)', 'text', 'الجملة التعريفية', ''),
    ('home.youtube.btn1', 'home', '#learn > div.yt-card:nth-of-type(3) > p:nth-of-type(2) > a.btn.btn-g:nth-of-type(1)', 'link', 'زر القناة', ''),
    ('home.youtube.btn2', 'home', '#learn > div.yt-card:nth-of-type(3) > p:nth-of-type(2) > a.btn.btn-ghost:nth-of-type(2)', 'link', 'زر صفحة الفيديوهات', ''),

    ('home.founder.eyebrow', 'home', 'section[data-section="founder"] .eyebrow', 'text', 'عنوان القسم الصغير', ''),
    ('home.founder.title', 'home', 'section[data-section="founder"] h2', 'text', 'اسم المؤسس', ''),
    ('home.founder.lead', 'home', 'section[data-section="founder"] p.lead', 'longtext', 'نبذة المؤسس', ''),
    ('home.founder.photo', 'home', 'section[data-section="founder"] img.portrait', 'image', 'صورة المؤسس', ''),
    ('home.founder.btn', 'home', '[data-cms="home.founder.btn"]', 'link', 'زر صفحة المؤسس', ''),

    ('home.partnership.eyebrow', 'home', 'section[data-section="partnership"] .eyebrow', 'text', 'عنوان القسم الصغير', ''),
    ('home.partnership.title', 'home', 'section[data-section="partnership"] h2', 'text', 'عنوان الشراكة', ''),
    ('home.partnership.name', 'home', 'section[data-section="partnership"] .tm h3', 'text', 'اسم الشريك', ''),
    ('home.partnership.role', 'home', 'section[data-section="partnership"] .tm p', 'text', 'صفة الشريك', ''),
    ('home.partnership.photo', 'home', 'section[data-section="partnership"] .tm img', 'image', 'صورة الشريك', ''),
    ('home.partnership.quote', 'home', 'section[data-section="partnership"] p.tj', 'longtext', 'جملة عن الشراكة', ''),
    ('home.partnership.btn1', 'home', 'section[data-section="partnership"] a.btn-ghost:nth-of-type(1)', 'link', 'زر أول', ''),
    ('home.partnership.btn2', 'home', 'section[data-section="partnership"] a.btn-ghost:nth-of-type(2)', 'link', 'زر ثاني', ''),

    ('home.reviews.eyebrow', 'home', 'section[data-section="reviews"] .eyebrow', 'text', 'السطر الصغير فوق عنوان الآراء', ''),
    ('home.reviews.title', 'home', 'section[data-section="reviews"] h2', 'text', 'عنوان قسم الآراء', ''),
    ('home.reviews.cta', 'home', 'section[data-section="reviews"] a.rev-all', 'link', 'رابط «شوف كل آراء العملاء» في نهاية القسم', ''),
    ('home.faq.eyebrow', 'home', 'section[data-section="faq"] .eyebrow', 'text', 'عنوان القسم الصغير', ''),
    ('home.faq.title', 'home', 'section[data-section="faq"] h2', 'text', 'عنوان القسم', ''),

    ('home.consult.eyebrow', 'home', '#consult > div.section-head:nth-of-type(1) > div:nth-of-type(1) > span.eyebrow:nth-of-type(1)', 'text', 'عنوان القسم الصغير', ''),
    ('home.consult.title', 'home', '#consult > div.section-head:nth-of-type(1) > div:nth-of-type(1) > h2:nth-of-type(1)', 'text', 'عنوان القسم', ''),
    ('home.consult.box_title', 'home', 'section[data-section="consult"] .cta-box > h3', 'text', 'عنوان الصندوق', ''),
    ('home.consult.box_text', 'home', 'section[data-section="consult"] .cta-box > p', 'longtext', 'نص الصندوق', ''),

    ('home.articles.eyebrow', 'home', 'section[data-section="articles"] .eyebrow', 'text', 'عنوان القسم الصغير', ''),
    ('home.articles.title', 'home', 'section[data-section="articles"] h2', 'text', 'عنوان القسم', ''),

    ('home.knowledge.eyebrow', 'home', 'section[data-section="knowledge"] .eyebrow', 'text', 'عنوان القسم الصغير', ''),
    ('home.knowledge.title', 'home', 'section[data-section="knowledge"] h2', 'text', 'عنوان القسم', ''),
    ('home.knowledge.lead', 'home', 'section[data-section="knowledge"] p.lead', 'text', 'الجملة التعريفية', ''),

    ('home.about.title', 'home', '#about > details.about-acc:nth-of-type(1) > summary:nth-of-type(1) > span.acc-title:nth-of-type(2)', 'text', 'عنوان القسم', ''),
    ('home.about.lead', 'home', 'section[data-section="about"] p.lead', 'longtext', 'نص «عن مِداد»', ''),
    ('home.about.more', 'home', 'section[data-section="about"] a', 'link', 'رابط «اقرأ المزيد»', ''),

    ('home.contact.eyebrow', 'home', '#consult > div.contact-block:nth-of-type(3) > div.section-head:nth-of-type(1) > div:nth-of-type(1) > span.eyebrow:nth-of-type(1)', 'text', 'عنوان القسم الصغير', ''),
    ('home.contact.title', 'home', '#consult > div.contact-block:nth-of-type(3) > div.section-head:nth-of-type(1) > div:nth-of-type(1) > h3:nth-of-type(1)', 'text', 'عنوان القسم', ''),

    ('footer.tagline', 'home', 'footer small', 'text', 'سطر تحت الشعار في الفوتر', ''),
    ('footer.trust', 'home', 'footer .trust-note', 'longtext', 'سطر الثقة أسفل الفوتر', ''),

    # ---------------- صفحة المؤسس ----------------
    ('founder.name', 'founder', 'main h1#name', 'text', 'الاسم الظاهر', ''),
    ('founder.role', 'founder', 'main p.role', 'text', 'الصفة', ''),
    ('founder.photo', 'founder', 'main img.avatar', 'image', 'الصورة الشخصية', ''),
    ('founder.about1', 'founder', 'main p[data-cms="founder.about1"]', 'longtext', 'نبذة عن الشخصية — الفقرة الأولى', ''),
    ('founder.about2', 'founder', 'main p[data-cms="founder.about2"]', 'longtext', 'نبذة عن الشخصية — الفقرة الثانية', ''),
    ('founder.about3', 'founder', 'main p[data-cms="founder.about3"]', 'longtext', 'نبذة عن الشخصية — الفقرة الثالثة', ''),
    ('founder.vision1', 'founder', 'main p[data-cms="founder.vision1"]', 'longtext', 'الرؤية القانونية — الفقرة الأولى', ''),
    ('founder.vision2', 'founder', 'main p[data-cms="founder.vision2"]', 'longtext', 'الرؤية القانونية — الفقرة الثانية', ''),
    ('founder.vision3', 'founder', 'main p[data-cms="founder.vision3"]', 'longtext', 'الرؤية القانونية — الفقرة الثالثة', ''),
    ('founder.medad1', 'founder', 'main p[data-cms="founder.medad1"]', 'longtext', 'مِداد — الفقرة الأولى', ''),
    ('founder.medad2', 'founder', 'main p[data-cms="founder.medad2"]', 'longtext', 'مِداد — الفقرة الثانية', ''),
    ('founder.medad3', 'founder', 'main p[data-cms="founder.medad3"]', 'longtext', 'مِداد — الفقرة الثالثة', ''),
    ('founder.areas', 'founder', 'main ul[data-cms="founder.areas"]', 'longtext', 'مجالات الاهتمام والممارسة', 'كل مجال في سطر'),
    ('founder.future1', 'founder', 'main p[data-cms="founder.future1"]', 'longtext', 'الرؤية المستقبلية — الفقرة الأولى', ''),
    ('founder.future2', 'founder', 'main p[data-cms="founder.future2"]', 'longtext', 'الرؤية المستقبلية — الفقرة الثانية', ''),
    ('founder.philosophy', 'founder', 'main blockquote[data-cms="founder.philosophy"]', 'longtext', 'فلسفته (نص الاقتباس)', ''),
    ('founder.interests', 'founder', 'main ul.tags', 'longtext', 'الاهتمامات', 'كل اهتمام في سطر'),
    ('founder.cta_btn', 'founder', 'main .cta-end-btn a', 'link', 'زر دعوة التواصل', ''),
    ('founder.cta_text', 'founder', 'main .cta-end > p:not(.cta-end-btn)', 'longtext', 'نص دعوة التواصل', ''),
    ('founder.foot_contact', 'founder', 'main p.foot-contact', 'longtext', 'بيانات الاتصال أسفل الصفحة', ''),
    ('founder.disclaimer', 'founder', 'main p.disclaimer', 'longtext', 'تنويه أسفل الصفحة', ''),

    # ---------------- صفحة الحجز ----------------
    ('book.title', 'book', 'main h1', 'text', 'عنوان الصفحة', ''),
    ('book.intro', 'book', 'main .page-head p', 'longtext', 'الجملة تحت العنوان', ''),
    ('book.note', 'book', 'main form p.note:-soup-contains("هذا طلب حجز")', 'longtext', 'ملاحظة أسفل النموذج', ''),
    ('book.disclaimer', 'book', 'main footer p.disclaimer', 'longtext', 'تنويه أسفل الصفحة', ''),
]

LIST_ATTRS = [
    # (attr value, page, selector, kind)
    ('home_items:services', 'home', 'section[data-section="services"] .svc', 'home_items'),
    ('home_items:areas', 'home', 'section[data-section="areas"] .grid', 'home_items'),
    ('home_items:how', 'home', 'section[data-section="how"] .grid', 'home_items'),
    ('faqs', 'home', 'section[data-section="faq"] .faq', 'faqs'),
    ('testimonials', 'home', 'section[data-section="reviews"] .grid', 'reviews'),
]


# ---------------------------------------------------------------- legal pages
LEGAL_SECTION_NAMES = {
    'scope': 'ما الذي نعمل عليه',
    'docs': 'المستندات',
    'venue': 'الجهة المختصة',
    'factors': 'ما يؤثر في المدة والتكلفة',
    'how': 'كيف نعمل على الملف',
    'examples': 'حالات توضيحية',
    'faq': 'أسئلة متكررة',
    'cases': 'أنواع القضايا',
}


SCRIPT_TAG = '<script defer src="{p}assets/medad-cms.js?v=8"></script>'


def page_path(page):
    return os.path.join(ROOT, PAGES[page])


def read(page):
    with open(page_path(page), encoding='utf-8') as fh:
        return fh.read()


def soup_of(page):
    return BeautifulSoup(read(page), 'html.parser')


def _legal_items(slug, soup=None):
    """يولّد عناصر صفحة مجال عمل بالترتيب: (المفتاح، العنصر، النوع، الاسم، التلميح)."""
    page = 'legal/' + slug
    if soup is None:
        soup = soup_of(page)
    out = []
    hero = soup.select_one('main section.mh')
    if hero:
        for key, sel, kind, label in (
                ('kick', '.kick', 'text', 'الكلمة الصغيرة فوق العنوان'),
                ('title', 'h1', 'text', 'العنوان الرئيسي'),
                ('sub', '.ar', 'text', 'الجملة تحت العنوان'),
                ('intro', '.hsub', 'longtext', 'الوصف تحت الجملة')):
            el = hero.select_one(sel)
            if el is not None:
                out.append(('%s.%s' % (slug, key), el, kind, label, ''))
    for sec in soup.select('main section[id]'):
        sid = sec.get('id')
        name = LEGAL_SECTION_NAMES.get(sid, sid)
        head = sec.select_one('.section-head')
        h2 = (head.select_one('h2') if head else None) or sec.select_one('h2')
        if h2 is not None:
            out.append(('%s.%s.h2' % (slug, sid), h2, 'text', 'عنوان قسم: %s' % name, ''))
        if head is not None:
            lead = head.find_next_sibling('p')
            if lead is not None and lead.name == 'p' and lead.find(['b', 'strong', 'a', 'em', 'i', 'br']) is None:
                out.append(('%s.%s.lead' % (slug, sid), lead, 'longtext', 'الفقرة التعريفية: %s' % name, ''))
        ci = 0
        for grid in sec.select('.grid'):
            for card in grid.find_all(recursive=False):
                ci += 1
                h3 = card.find('h3')
                par = card.find('p')
                if h3 is not None:
                    out.append(('%s.%s.c%d.t' % (slug, sid, ci), h3, 'text',
                                '%s — عنوان %d' % (name, ci), ''))
                if par is not None and par.find(['b', 'strong', 'a', 'em', 'i', 'br']) is None:
                    out.append(('%s.%s.c%d.d' % (slug, sid, ci), par, 'longtext',
                                '%s — وصف %d' % (name, ci), ''))
        li = 0
        for ul in sec.select('ul'):
            li += 1
            out.append(('%s.%s.list%d' % (slug, sid, li), ul, 'longtext',
                        '%s — القائمة' % name, 'كل سطر = عنصر في القائمة'))
    return out


def _legal_blocks(slug):
    page = 'legal/' + slug
    return [(key, page, '[data-cms="%s"]' % key, kind, label, hint)
            for key, el, kind, label, hint in _legal_items(slug)]




BLOCKS += [b for _s in LEGAL_SLUGS for b in _legal_blocks(_s)]

# صفحات إضافية (التطبيقات، التواصل، التقييمات، الأعضاء، عن مِداد، المكتبة،
# البحث، وفهرس مجالات العمل). تعريفها في pages_extra.py.
PAGES.update(pages_extra.PAGES)
EXTRA = pages_extra.all_blocks()
for _page in pages_extra.PAGES:
    BLOCKS += EXTRA.get(_page, [])


def save(page, soup):
    html = str(soup)
    with open(page_path(page), 'w', encoding='utf-8') as fh:
        fh.write(html)


# ---------------------------------------------------------------- patch
def patch():
    report = []
    for page in PAGES:
        soup = soup_of(page)
        main = soup.find('main')
        # hero
        # منطق إظهار/ترتيب الأقسام يخص الرئيسية وحدها: أي قسم فيه
        # data-section بيتأثر بـ home_sections (يتخفي أو يتنقل)، وده كان
        # بيحرّك أقسام صفحات المجالات وصفحات تانية.
        if page == 'home':
            hero = main.find('section', class_='mh')
            if hero and not hero.get('data-section'):
                hero['data-section'] = 'hero'
            for sec in main.find_all('section'):
                if sec.get('data-section'):
                    continue
                eyebrow = sec.find('span', class_='eyebrow')
                if not eyebrow:
                    continue
                key = SECTIONS.get(eyebrow.get_text(strip=True).upper())
                if key:
                    sec['data-section'] = key
        for key, pg, sel, kind, label, hint in BLOCKS:
            if pg != page or pg.startswith('legal/'):
                continue
            els = soup.select(sel)
            if len(els) != 1:
                report.append('BLOCK %s -> %d matches (%s)' % (key, len(els), sel))
                continue
            el = els[0]
            if el.get('data-cms') != key:
                el['data-cms'] = key
        for attr, pg, sel, kind in LIST_ATTRS:
            if pg != page:
                continue
            els = soup.select(sel)
            if len(els) != 1:
                report.append('LIST %s -> %d matches (%s)' % (attr, len(els), sel))
                continue
            els[0]['data-cms-list'] = attr
        # الصفحات الإضافية: العناصر جاهزة من pages_extra
        if page in pages_extra.PAGES:
            for key, el, kind, label, hint in pages_extra.items(page, soup):
                el['data-cms'] = key
        # صفحات مجالات العمل: البلوكات بتتحط على العناصر نفسها بالترتيب
        slug = page.split('/', 1)[1] if page.startswith('legal/') else None
        if slug:
            for key, el, kind, label, hint in _legal_items(slug, soup):
                el['data-cms'] = key
        # script tag, page-relative
        depth = PAGES[page].count('/')
        prefix = '../' * depth if depth else './'
        tag = SCRIPT_TAG.format(p=prefix)
        if 'assets/medad-cms.js' not in str(soup):
            body = soup.find('body')
            body.append(BeautifulSoup(tag, 'html.parser'))
        save(page, soup)
    return report


# ---------------------------------------------------------------- extract
BR = '\u00a7BR\u00a7'


def text_of(el):
    return el.get_text(' ', strip=True)


def block_text(el):
    """Text of a block, with <br> kept as a line break and <p> children as
    separate paragraphs."""
    clone = BeautifulSoup(str(el), 'lxml')
    root = clone.find()
    for br in root.find_all('br'):
        br.replace_with(NavigableString(BR))
    parts = []
    inner = root.find_all('p', recursive=False)
    if inner:
        for sub in inner:
            parts.append(_clean(sub.get_text('', strip=False)))
    else:
        parts.append(_clean(root.get_text('', strip=False)))
    return '\n\n'.join(x for x in parts if x)


def _clean(raw):
    lines = []
    for line in raw.split(BR):
        line = re.sub(r'\s+', ' ', line).strip()
        if line:
            lines.append(line)
    return '\n'.join(lines)


def extract():
    data = {'blocks': {}, 'sections': [], 'home_items': [], 'faqs': []}
    for order, (key, pg, sel, kind, label, hint) in enumerate(BLOCKS):
        soup = soup_of(pg)
        els = soup.select(sel)
        if len(els) != 1:
            # بلوك قديم مش لاقي عنصره في الصفحة الحالية: نتخطاه بدل ما نوقف الاستخراج
            print('extract: skip %s (%d matches)' % (key, len(els)))
            continue
        el = els[0]
        row = {'page': pg, 'label': label, 'hint': hint, 'kind': kind, 'order': order,
               'ar': '', 'en': '', 'text_ar': ''}
        if kind == 'link':
            row['ar'] = el.get('href', '')
            row['text_ar'] = text_of(el)
            row['en'] = ''
        elif kind == 'image':
            row['ar'] = el.get('src', '')
            row['text_ar'] = el.get('alt', '')
        elif el.name in ('ul', 'ol'):
            row['ar'] = items_to_lines(el)
        elif key == 'founder.interests':
            row['ar'] = items_to_lines(el)
        else:
            row['ar'] = block_text(el)
        data['blocks'][key] = row
    # sections
    soup = soup_of('home')
    for sec in soup.find_all('section', attrs={'data-section': True}):
        key = sec['data-section']
        if any(s['key'] == key for s in data['sections']):
            continue
        data['sections'].append({'key': key, 'label': SECTION_LABELS.get(key, key),
                                 'order': len(data['sections']) * 10, 'visible': True})
    # lists
    data['home_items'] = extract_home_items()
    data['faqs'] = extract_faqs()
    os.makedirs(os.path.dirname(SEED), exist_ok=True)
    with open(SEED, 'w', encoding='utf-8') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    return data


def items_to_lines(el):
    return '\n'.join(li.get_text(' ', strip=True) for li in el.find_all('li'))


def lines_to_text(el):
    """Flatten a block that holds several <p> into blank-line separated text."""
    ps = el.find_all('p', recursive=False) or [el]
    return '\n\n'.join(p.get_text(' ', strip=True) for p in ps)


def extract_home_items():
    out = []
    soup = soup_of('home')
    specs = [
        ('services', 'section[data-section="services"] .svc a.card'),
        ('areas', 'section[data-section="areas"] .grid a.card'),
        ('how', 'section[data-section="how"] .grid .card'),
    ]
    for group, sel in specs:
        for i, el in enumerate(soup.select(sel)):
            icon = el.select_one('.ico svg')
            tag = el.select_one('.feat-tag')
            h3 = el.find('h3')
            title = h3.get_text(' ', strip=True)
            if tag:
                title = title.replace(tag.get_text(' ', strip=True), '').strip()
            out.append({
                'group': group,
                'seed_key': '%s-%d' % (group, i + 1),
                'title_ar': title,
                'desc_ar': el.find('p').get_text(' ', strip=True) if el.find('p') else '',
                'icon': str(icon) if icon else '',
                'link': el.get('href', ''),
                'tag_ar': tag.get_text(' ', strip=True) if tag else '',
                'highlight': 'feat' in (el.get('class') or []),
                'order': (i + 1) * 10,
                'visible': True,
            })
    return out


def extract_faqs():
    soup = soup_of('home')
    out = []
    for i, el in enumerate(soup.select('section[data-section="faq"] .faq details')):
        out.append({'seed_key': 'faq-%d' % (i + 1),
                    'question_ar': el.find('summary').get_text(' ', strip=True),
                    'answer_ar': el.find('p').get_text(' ', strip=True),
                    'order': (i + 1) * 10, 'visible': True})
    return out


# ---------------------------------------------------------------- render
def set_text(el, value):
    for child in list(el.children):
        child.extract()
    render_text(el, value)


def render_text(el, value):
    """Write plain text into an element: blank line -> paragraph break,
    single newline -> <br>."""
    for child in list(el.children):
        child.extract()
    for i, para in enumerate(value.split('\n\n')):
        if i:
            el.append(BeautifulSoup('<br/><br/>', 'html.parser'))
        for j, line in enumerate(para.split('\n')):
            if j:
                el.append(BeautifulSoup('<br/>', 'html.parser'))
            el.append(NavigableString(line))


def set_link(el, href, label):
    el['href'] = href
    if label:
        set_text(el, label)


def render_block(el, kind, row):
    if el.name in ('ul', 'ol'):
        render_line_items(el, row['ar'])
        return
    if kind == 'link':
        set_link(el, row['ar'], row.get('text_ar', ''))
    elif kind == 'image':
        el['src'] = row['ar']
        if row.get('text_ar'):
            el['alt'] = row['text_ar']
    elif row['page'] == 'founder' and row['label'] == 'الاهتمامات':
        render_line_items(el, row['ar'])
    else:
        render_text(el, row['ar'])


def render_line_items(el, value):
    lines = [x.strip() for x in value.split('\n') if x.strip()]
    if el.name == 'ul':
        for li in el.find_all('li'):
            li.decompose()
        for line in lines:
            li = BeautifulSoup('<li></li>', 'html.parser').li
            li.string = line
            el.append(li)
    else:
        # "عنوان — وصف" per line, rendered as a list of small cards
        rows = el.select('[data-item]')
        for r in rows:
            r.decompose()
        for line in lines:
            if '—' in line:
                title, desc = [x.strip() for x in line.split('—', 1)]
            elif ' - ' in line:
                title, desc = [x.strip() for x in line.split(' - ', 1)]
            else:
                title, desc = line, ''
            node = BeautifulSoup(
                '<div data-item><strong>%s</strong>%s</div>' % (
                    title, ('<span>%s</span>' % desc) if desc else ''), 'html.parser')
            el.append(node)


def render_paragraphs(el, value):
    parts = [x.strip() for x in value.split('\n\n') if x.strip()]
    ps = el.find_all('p', recursive=False)
    if len(ps) == len(parts) and ps:
        for p, part in zip(ps, parts):
            set_text(p, part)
        return
    if el.name == 'p':
        set_text(el, ' '.join(parts))
        return
    for p in ps:
        p.decompose()
    for part in parts:
        p = BeautifulSoup('<p></p>', 'html.parser').p
        p.string = part
        el.append(p)


def render_home_items(container, group, items):
    items = [i for i in items if i['group'] == group and i.get('visible', True)]
    items.sort(key=lambda i: i.get('order', 0))
    for child in list(container.children):
        if getattr(child, 'name', None):
            child.extract()
    html = []
    for it in items:
        if group == 'services':
            icon = ''
            if it.get('icon'):
                icon = '<span class="ico">%s</span>' % it['icon']
            tag = (' <span class="feat-tag">%s</span>' % it['tag_ar']) if it.get('tag_ar') else ''
            html.append('<a class="card%s" href="%s">%s<h3>%s%s</h3><p>%s</p></a>' % (
                ' feat' if it.get('highlight') else '', it.get('link', ''), icon,
                it['title_ar'], tag, it['desc_ar']))
        elif group == 'areas':
            html.append('<a class="card" href="%s"><h3>%s</h3><p>%s</p></a>' % (
                it.get('link', ''), it['title_ar'], it['desc_ar']))
        else:
            html.append('<div class="card"><span class="stepn">%d</span><h3>%s</h3><p>%s</p></div>' % (
                it.get('order', 0) // 10, it['title_ar'], it['desc_ar']))
    container.append(BeautifulSoup(''.join(html), 'html.parser'))


def render_faqs(container, faqs):
    faqs = [f for f in faqs if f.get('visible', True)]
    faqs.sort(key=lambda f: f.get('order', 0))
    for child in list(container.children):
        if getattr(child, 'name', None):
            child.extract()
    html = ''.join('<details class="faq-item"><summary>%s</summary><p>%s</p></details>' % (
        f['question_ar'], f['answer_ar']) for f in faqs)
    container.append(BeautifulSoup(html, 'html.parser'))


def esc(value):
    """HTML-escape a plain text value before it goes into the page."""
    from html import escape
    return escape('' if value is None else str(value), quote=False)


REVIEW_CAP = 3


def render_home_reviews(container, reviews, section):
    """كروت قسم «آراء العملاء» في الصفحة الرئيسية.

    القاعدة: المميز لو موجود، وإلا المنشور بترتيبه العادي، وبحد أقصى REVIEW_CAP.
    القسم بيختفي بس لو مفيش أي تقييم منشور. القسم نصّي بالكامل: نجوم التقييم
    والاسم ونص الرأي، بدون أي روابط أو صور جوه الكارت، والرابط الوحيد هو اللي
    في آخر القسم اللي بيوصل لصفحة الآراء. وفوق الكروت سطر بالمتوسط والعدد عشان
    القسم يبان مقصود حتى لو فيه تقييم واحد. التذييل بيتبني من الأجزاء اللي فيها
    قيمة بس، فالتقييم بدون اسم بيظهر بالصفة لوحدها من غير شرطة معلقة.
    """
    rows = [r for r in (reviews or []) if (r.get('quote') or '').strip()]
    featured = [r for r in rows if r.get('featured')]
    shown = (featured or rows)[:REVIEW_CAP]
    for child in list(container.children):
        if getattr(child, 'name', None):
            child.extract()
    count_el = section.select_one('.rev-home-count') if section is not None else None
    if section is not None:
        if shown:
            section.attrs.pop('hidden', None)
            section.attrs.pop('style', None)
        else:
            section['hidden'] = ''
            section['style'] = 'display:none'
    if count_el is not None:
        count_el.clear()
        if shown:
            rated = [r for r in rows if isinstance(r.get('rating'), int) and r.get('rating') > 0]
            parts = []
            if rated:
                avg = round(sum(r['rating'] for r in rated) / float(len(rated)), 1)
                parts.append('متوسط التقييم %s من 5' % ('%g' % avg))
            parts.append('عدد التقييمات: %d' % len(rows))
            count_el.append(' · '.join(parts))
    if not shown:
        return
    html = []
    for r in shown:
        who = (r.get('name') or '').strip()
        role = (r.get('role') or '').strip()
        service = (r.get('service') or '').strip()
        source = (r.get('source') or '').strip()
        meta = ' · '.join([p for p in [role, service] if p])
        if source:
            meta = ('%s · المصدر: %s' % (meta, source)) if meta else ('المصدر: %s' % source)
        rating = r.get('rating')
        stars = ''
        if isinstance(rating, int) and 0 < rating <= 5:
            filled = u'★' * rating
            empty = u'☆' * (5 - rating)
            rest = ('<span style="opacity:.35">%s</span>' % empty) if empty else ''
            stars = ('<p class="rev-home-stars" style="margin:0 0 10px;display:flex;'
                     'align-items:center;gap:8px;line-height:1" aria-label="%d من 5">'
                     '<span aria-hidden="true" style="color:#B18A55;letter-spacing:2px;font-size:1rem">%s%s</span>'
                     '<span style="font-size:.9rem;color:var(--ink-soft)">%d من 5</span></p>'
                     % (rating, filled, rest, rating))
        if who and meta:
            foot = ('<footer><b>%s</b><span style="margin:0 .35em;opacity:.6">—</span>%s</footer>'
                    % (esc(who), esc(meta)))
        elif who:
            foot = '<footer><b>%s</b></footer>' % esc(who)
        elif meta:
            foot = '<footer>%s</footer>' % esc(meta)
        else:
            foot = ''
        html.append('<div class="card">%s<blockquote style="margin:0 0 10px;line-height:1.9">%s</blockquote>%s</div>'
                    % (stars, esc(r.get('quote')), foot))
    container.append(BeautifulSoup(''.join(html), 'html.parser'))


def render(data, write=True):
    for page in PAGES:
        before = soup_of(page)
        before_text = before.get_text('\n', strip=True)
        soup = soup_of(page)
        changed = False
        for key, pg, sel, kind, label, hint in BLOCKS:
            if pg != page:
                continue
            row = data['blocks'].get(key)
            if not row:
                continue
            els = soup.select(sel)
            if len(els) != 1:
                continue
            if not (row.get('ar') or row.get('text_ar')):
                continue  # empty value -> keep the default in the page
            if key in ('home.hero.btn1', 'home.services.cta', 'founder.cta_btn'):
                set_link(els[0], '/book/', 'احجز استشارة')
            else:
                render_block(els[0], kind, row)
            changed = True
        if page == 'home':
            for attr, pg, sel, kind in LIST_ATTRS:
                els = soup.select(sel)
                if len(els) != 1:
                    continue
                if kind == 'home_items':
                    render_home_items(els[0], attr.split(':')[1], data.get('home_items', []))
                elif kind == 'faqs':
                    render_faqs(els[0], data.get('faqs', []))
                elif kind == 'reviews':
                    render_home_reviews(els[0], data.get('reviews', []),
                                        soup.select_one('section[data-section="reviews"]'))
        if write and changed and soup.get_text('\n', strip=True) != before_text:
            save(page, soup)
    return True


# ---------------------------------------------------------------- sql
def q(value):
    tag = '$md$'
    text = '' if value is None else str(value)
    if tag in text:
        tag = '$md2$'
    return '%s%s%s' % (tag, text, tag)


def gen_sql(seed_path=SEED):
    with open(seed_path, encoding='utf-8') as fh:
        data = json.load(fh)
    out = []
    for key, row in data['blocks'].items():
        out.append(
            "insert into public.site_blocks(page,key,label_ar,hint_ar,kind,value_ar,text_ar,value_en,sort_order)\n"
            "values (%s,%s,%s,%s,%s,%s,%s,%s,%d)\n"
            "on conflict (page,key) do nothing;" % (
                q(row['page']), q(key), q(row['label']), q(row.get('hint', '')),
                q(row['kind']), q(row['ar']), q(row.get('text_ar', '')),
                q(row.get('en', '')), row['order']))
    for sec in data['sections']:
        out.append(
            "insert into public.home_sections(key,label_ar,sort_order,visible)\n"
            "values (%s,%s,%d,%s)\non conflict (key) do nothing;" % (
                q(sec['key']), q(sec['label']), sec['order'], 'true' if sec['visible'] else 'false'))
    for it in data['home_items']:
        out.append(
            "insert into public.home_items(seed_key,grp,title_ar,desc_ar,icon,link,tag_ar,highlight,sort_order,visible)\n"
            "values (%s,%s,%s,%s,%s,%s,%s,%s,%d,true)\non conflict (seed_key) do nothing;" % (
                q(it['seed_key']), q(it['group']), q(it['title_ar']), q(it['desc_ar']),
                q(it.get('icon', '')), q(it.get('link', '')), q(it.get('tag_ar', '')),
                'true' if it.get('highlight') else 'false', it['order']))
    for f in data['faqs']:
        out.append(
            "insert into public.faqs(seed_key,question_ar,answer_ar,sort_order,visible)\n"
            "values (%s,%s,%s,%d,true)\non conflict (seed_key) do nothing;" % (
                q(f['seed_key']), q(f['question_ar']), q(f['answer_ar']), f['order']))

    for key, row in data.get('settings', {}).items():
        out.append(
            "insert into public.site_settings(key,value_ar,value_en,is_public)\n"
            "values (%s,%s,%s,true)\non conflict (key) do nothing;" % (
                q(key), q(row.get('ar', '')), q(row.get('en', ''))))
    for i, m in enumerate(data.get('menus', [])):
        out.append(
            "insert into public.menus(seed_key,location,label_ar,url,sort_order,visible)\n"
            "values (%s,%s,%s,%s,%d,true)\non conflict (seed_key) do nothing;" % (
                q(m['seed_key']), q(m['location']), q(m['label_ar']), q(m['url']), m['order']))
    for c in data.get('consult_types', []):
        out.append(
            "insert into public.consult_types(seed_key,label_ar,price_egp,note_ar,sort_order,visible)\n"
            "values (%s,%s,%s,%s,%d,true)\non conflict (seed_key) do nothing;" % (
                q(c['seed_key']), q(c['label_ar']),
                ('%d' % c['price_egp']) if c.get('price_egp') is not None else 'null',
                q(c.get('note_ar', '')), c['order']))
    for h in data.get('hours', []):
        out.append(
            "insert into public.availability_hours(seed_key,weekday,start_time,end_time,visible)\n"
            "values (%s,%d,%s,%s,true)\non conflict (seed_key) do nothing;" % (
                q(h['seed_key']), h['weekday'], q(h['from']), q(h['to'])))
    lw = data.get('lawyer')
    if lw:
        out.append(
            "update public.lawyer set name_ar = coalesce(nullif(name_ar, ''), %s),\n"
            "  title_ar = coalesce(nullif(title_ar, ''), %s),\n"
            "  bio_ar = coalesce(nullif(bio_ar, ''), %s),\n"
            "  photo_url = coalesce(nullif(photo_url, ''), %s),\n"
            "  quals = case when quals = '{}' then %s::text[] else quals end,\n"
            "  experience = case when experience = '{}' then %s::text[] else experience end\n"
            "where id = 1;" % (
                q(lw['name_ar']), q(lw['title_ar']), q(lw['bio_ar']), q(lw['photo_url']),
                q('{' + ','.join('"%s"' % x for x in lw['quals']) + '}'),
                q('{' + ','.join('"%s"' % x for x in lw['experience']) + '}')))
    rl = data.get('reels')
    if rl:
        out.append(
            "update public.reels_config set brand_ar = coalesce(nullif(brand_ar, ''), %s),\n"
            "  whatsapp = coalesce(nullif(whatsapp, ''), %s),\n"
            "  site_url = coalesce(nullif(site_url, ''), %s),\n"
            "  logo_url = coalesce(nullif(logo_url, ''), %s)\nwhere id = 1;" % (
                q(rl['brand_ar']), q(rl['whatsapp']), q(rl['site_url']), q(rl['logo_url'])))
    return '\n'.join(out)


def main(argv):
    cmd = argv[1] if len(argv) > 1 else ''
    if cmd == 'patch':
        for line in patch():
            print(line)
        print('patched')
    elif cmd == 'extract':
        d = extract()
        print('blocks=%d sections=%d items=%d faqs=%d' % (
            len(d['blocks']), len(d['sections']), len(d['home_items']), len(d['faqs'])))
    elif cmd == 'render':
        path = argv[2] if len(argv) > 2 else SEED
        with open(path, encoding='utf-8') as fh:
            data = json.load(fh)
        render(data)
        print('rendered from', path)
    elif cmd == 'sql':
        path = argv[2] if len(argv) > 2 else SEED
        print(gen_sql(path))
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main(sys.argv)
