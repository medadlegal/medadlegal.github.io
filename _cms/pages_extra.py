#!/usr/bin/env python3
"""بلوكات محتوى الصفحات اللي بعد الرئيسية والمؤسس والحجز ومجالات العمل.

كل صفحة هنا بتعرّف عناصرها مرة واحدة: المفتاح، العنصر، النوع، والاسم العربي
اللي بيظهر في اللوحة. المحرّك (`cms_engine.py`) بيستخدم نفس القايمة في:
  patch    بيحط data-cms على العنصر
  extract  بيقرأ القيمة من العنصر
  render   بيرجّع القيمة على العنصر

المفاتيح ثابتة: لو اتغيّرت، الصف القديم في `site_blocks` يبقى ميت. فأي إضافة
صفحة جديدة معناها مفاتيح جديدة، مش إعادة تسمية مفاتيح قديمة.
"""
import os
import sys

from bs4 import BeautifulSoup

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# صفحة -> ملف
PAGES = {
    'apps': 'apps/index.html',
    'apps/office': 'apps/medad-office/index.html',
    'apps/cashier': 'apps/elatsh-cashier/index.html',
    'apps/empire': 'apps/zero-to-empire/index.html',
    'contact': 'contact/index.html',
    'reviews': 'reviews/index.html',
    'members': 'members/index.html',
    'about': 'about/index.html',
    'library': 'library/index.html',
    'search': 'search/index.html',
    'legal': 'legal/index.html',
}


class Builder(object):
    """بيجمع بلوكات صفحة واحدة، ولو محددش على عنصر واحد بيسجّل المشكلة."""

    def __init__(self, page):
        self.page = page
        self.items = []
        self.problems = []

    def add(self, key, root, css, kind, label, hint=''):
        if root is None:
            self.problems.append('%s: مفيش أصل للبحث (%s)' % (key, css))
            return
        els = root.select(css)
        if len(els) != 1:
            self.problems.append('%s: %d عنصر (%s)' % (key, len(els), css))
            return
        self.items.append((key, els[0], kind, label, hint))

    def maybe(self, key, root, css, kind, label, hint=''):
        """زي add، بس العنصر اختياري: لو مش موجود أو مكرر يتخطى بهدوء."""
        if root is None:
            return
        els = root.select(css)
        if len(els) == 1:
            self.items.append((key, els[0], kind, label, hint))

    def pick(self, key, root, csses, kind, label, hint=''):
        # like add(), but try several selectors and take the first single match
        if root is None:
            self.problems.append('%s: no root (%s)' % (key, csses))
            return
        for css in csses:
            els = root.select(css)
            if len(els) == 1:
                self.items.append((key, els[0], kind, label, hint))
                return
        self.problems.append('%s: no match (%s)' % (key, ' | '.join(csses)))

    def each(self, fmt, root, css, kind, label, hint=''):
        if root is None:
            return
        for i, el in enumerate(root.select(css), 1):
            self.items.append((fmt.format(i=i), el, kind, label.format(i=i), hint))


def _sec_by_h2(soup, text):
    for sec in soup.select('main section'):
        h2 = sec.find('h2')
        if h2 is not None and h2.get_text(' ', strip=True).startswith(text):
            return sec
    return None


def _wrap(soup):
    return soup.select_one('main div.wrap')


# ---------------------------------------------------------------- التطبيقات
def _apps(soup):
    b = Builder('apps')
    hero = soup.select_one('main section:nth-of-type(1)')
    b.add('apps.hero.eyebrow', hero, '.eyebrow', 'text', 'السطر الصغير فوق العنوان')
    b.add('apps.hero.title', hero, 'h1', 'text', 'العنوان الرئيسي')
    b.add('apps.hero.lead', hero, 'p.lead', 'longtext', 'الجملة تحت العنوان')
    shop = soup.select_one('section#apps')
    b.add('apps.title', shop, 'h2', 'text', 'عنوان قسم التطبيقات')
    b.each('apps.c{i}.icon', shop, 'article img.app-icon', 'image', 'أيقونة التطبيق {i}')
    b.each('apps.c{i}.name', shop, 'article h3', 'text', 'اسم التطبيق {i}')
    b.each('apps.c{i}.kind', shop, 'article p.app-kind', 'text', 'نوع التطبيق {i}')
    b.each('apps.c{i}.desc', shop, 'article p.app-desc', 'longtext', 'وصف التطبيق {i}')
    b.each('apps.c{i}.dl', shop, 'article div:nth-of-type(3) a:nth-of-type(1)', 'link',
           'زر التنزيل — التطبيق {i}')
    b.each('apps.c{i}.more', shop, 'article div:nth-of-type(3) a:nth-of-type(2)', 'link',
           'زر التفاصيل — التطبيق {i}')
    how = soup.select_one('section#how')
    b.add('apps.how.title', how, 'h2', 'text', 'عنوان قسم «كيف يعمل المتجر»')
    b.each('apps.how.c{i}.t', how, 'div.card h3', 'text', 'عنوان البطاقة {i}')
    b.each('apps.how.c{i}.d', how, 'div.card p', 'longtext', 'نص البطاقة {i}')
    return b


def _app_page(soup, page, prefix, about_paras):
    """صفحة تطبيق واحدة: الهيرو + لوحة التنزيل + «عن التطبيق»."""
    b = Builder(page)
    hero = soup.select_one('main section.app-hero')
    b.add(prefix + '.name', hero, 'h1', 'text', 'اسم التطبيق')
    b.add(prefix + '.kind', hero, 'p.app-kind', 'text', 'نوع التطبيق')
    b.add(prefix + '.icon', hero, 'img.app-icon', 'image', 'أيقونة التطبيق')
    dl = soup.select_one('main section.download-panel')
    b.add(prefix + '.dl.btn', dl, 'a.btn', 'link', 'زر التنزيل')
    b.add(prefix + '.dl.note', dl, 'p:nth-of-type(1)', 'longtext', 'سطر تحت زر التنزيل')
    # تنبيه التوزيع فيه <b> جوه، فبيفضل ثابت زي أي فقرة فيها تنسيق داخلي.
    about = _sec_by_h2(soup, 'عن التطبيق')
    b.add(prefix + '.about.title', about, 'h2', 'text', 'عنوان «عن التطبيق»')
    for i in range(1, about_paras + 1):
        b.add(prefix + '.about.p%d' % i, about, 'p:nth-of-type(%d)' % i, 'longtext',
              'فقرة عن التطبيق %d' % i)
    return b


def _apps_office(soup):
    b = _app_page(soup, 'apps/office', 'office', 3)
    sign = _sec_by_h2(soup, 'التوقيع والترقية')
    b.add('office.sign.title', sign, 'h2', 'text', 'عنوان «التوقيع والترقية»')
    # الفقرات ١ و٢ و٤ فيها <b>/<span>، والتالتة نص خالص فبس هي القابلة للتعديل.
    b.add('office.sign.p3', sign, 'p:nth-of-type(3)', 'longtext',
          'فقرة التوقيع والترقية ٣')
    shots = _sec_by_h2(soup, 'صور من التطبيق')
    b.add('office.shots.title', shots, 'h2', 'text', 'عنوان «صور من التطبيق»')
    inst = _sec_by_h2(soup, 'التثبيت على أندرويد')
    b.add('office.install.title', inst, 'h2', 'text', 'عنوان «التثبيت على أندرويد»')
    # خطوات التثبيت فيها <span dir="ltr"> جوه أول سطر، والاستخراج بيفلطح
    # النص فيفقد اتجاه اسم الملف — فسايبينها ثابتة زي أي فقرة فيها تنسيق.
    rel = _sec_by_h2(soup, 'سجل الإصدارات')
    b.add('office.releases.title', rel, 'h2', 'text', 'عنوان «سجل الإصدارات»')
    ver = _sec_by_h2(soup, 'بيانات الإصدار')
    b.add('office.version.title', ver, 'h2', 'text', 'عنوان «بيانات الإصدار»')
    b.add('office.version.p1', ver, 'p:nth-of-type(1)', 'longtext', 'فقرة بيانات الإصدار ١')
    # فقرة ٢ فيها <b>/<span>، فبنسيبها ثابتة.
    b.add('office.version.link', ver, 'a', 'link', 'رابط ملف version.json')
    return b


def _apps_cashier(soup):
    return _app_page(soup, 'apps/cashier', 'cashier', 2)


def _apps_empire(soup):
    return _app_page(soup, 'apps/empire', 'empire', 2)


# ---------------------------------------------------------------- تواصل
def _contact(soup):
    b = Builder('contact')
    wrap = _wrap(soup)
    head = wrap.select_one('section:nth-of-type(1)')
    b.add('contact.title', head, 'h1', 'text', 'عنوان الصفحة')
    b.add('contact.lead', head, 'p:nth-of-type(1)', 'longtext', 'الجملة تحت العنوان')
    b.add('contact.cta', head, 'p:nth-of-type(2) a', 'link', 'رابط «اطلب استشارة أونلاين»')
    facts = wrap.select_one('section:nth-of-type(2)')
    b.pick('contact.addr', facts, ('[data-cms="contact.addr"]', '.fact:nth-of-type(2) div span:nth-of-type(1)'), 'text', 'العنوان')
    b.pick('contact.hours1', facts, ('[data-cms="contact.hours1"]', '.fact:nth-of-type(3) div span:nth-of-type(1)'), 'text',
          'مواعيد العمل — السبت للخميس')
    b.pick('contact.hours2', facts, ('[data-cms="contact.hours2"]', '.fact:nth-of-type(3) div span:nth-of-type(2)'), 'text',
          'مواعيد العمل — الجمعة')
    form = wrap.select_one('section:nth-of-type(3)')
    b.add('contact.form.title', form, 'h2', 'text', 'عنوان نموذج التواصل')
    b.add('contact.form.lead', form, ':scope > p:nth-of-type(1)', 'longtext', 'الجملة فوق النموذج')
    b.add('contact.form.note', form, 'form p.note', 'longtext', 'ملاحظة أسفل النموذج')
    b.add('contact.form.disclaimer', form, ':scope > p:nth-of-type(2)', 'longtext', 'تنبيه أسفل الصفحة')
    return b


# ---------------------------------------------------------------- التقييمات
def _reviews(soup):
    b = Builder('reviews')
    wrap = _wrap(soup)
    head = wrap.select_one('section:nth-of-type(1)')
    b.add('reviews.title', head, 'h1', 'text', 'عنوان الصفحة')
    b.add('reviews.lead', head, 'p:nth-of-type(1)', 'longtext', 'الجملة تحت العنوان')
    body = wrap.select_one('section:nth-of-type(2)')
    b.add('reviews.write.title', body, '#revWrite h2', 'text', 'عنوان «اكتب تقييمك»')
    b.add('reviews.write.note', body, '#revWrite > p.rev-note', 'longtext',
          'شرح فوق نموذج التقييم')
    b.add('reviews.paused', body, ':scope > p:nth-of-type(1)', 'longtext', 'سطر «استقبال التقييمات متوقف»')
    b.add('reviews.rule1', body, ':scope > p:nth-of-type(2)', 'longtext', 'قاعدة النشر ١')
    b.add('reviews.rule2', body, ':scope > p:nth-of-type(3)', 'longtext', 'قاعدة النشر ٢')
    b.add('reviews.wa', body, ':scope > p:nth-of-type(4) a:nth-of-type(1)', 'link',
          'زر «ابعت رأيك على واتساب»')
    b.add('reviews.contact', body, ':scope > p:nth-of-type(4) a:nth-of-type(2)', 'link',
          'زر «تواصل مع المكتب»')
    return b


# ---------------------------------------------------------------- الأعضاء
def _members(soup):
    b = Builder('members')
    wrap = _wrap(soup)
    head = wrap.select_one('section:nth-of-type(1)')
    b.add('members.title', head, 'h1', 'text', 'عنوان الصفحة')
    b.add('members.lead', head, 'p:nth-of-type(1)', 'longtext', 'الجملة تحت العنوان')
    body = wrap.select_one('section:nth-of-type(2)')
    b.add('members.founder.name', body, 'h2:nth-of-type(1)', 'text', 'اسم المؤسس')
    b.add('members.founder.role', body, 'p:nth-of-type(1)', 'longtext', 'صفة المؤسس')
    b.add('members.founder.btn', body, 'p:nth-of-type(2) a', 'link', 'زر «تعرّف على المؤسس»')
    b.add('members.partner.name', body, 'h2:nth-of-type(2)', 'text', 'اسم العضو الثاني')
    b.add('members.partner.role', body, 'p:nth-of-type(3)', 'longtext', 'صفة العضو الثاني')
    b.add('members.who.title', body, 'h2:nth-of-type(3)', 'text', 'عنوان «من يتابع معك»')
    b.add('members.who.text', body, 'p:nth-of-type(4)', 'longtext', 'نص «من يتابع معك»')
    return b


# ---------------------------------------------------------------- عن مِداد
def _about(soup):
    b = Builder('about')
    wrap = _wrap(soup)
    head = wrap.select_one('section:nth-of-type(1)')
    b.add('about.title', head, 'h1', 'text', 'عنوان الصفحة')
    body = wrap.select_one('section:nth-of-type(2)')
    b.add('about.p1', body, ':scope > p:nth-of-type(1)', 'longtext', 'الفقرة الأولى')
    b.add('about.p2', body, ':scope > p:nth-of-type(2)', 'longtext', 'الفقرة الثانية')
    b.add('about.btn1', body, ':scope > p:nth-of-type(3) a:nth-of-type(1)', 'link',
          'زر «تعرّف على المؤسس»')
    b.add('about.btn2', body, ':scope > p:nth-of-type(3) a:nth-of-type(2)', 'link', 'زر «الأعضاء»')
    proj = wrap.select_one('section:nth-of-type(3)')
    b.add('about.projects.title', proj, 'h2', 'text', 'عنوان «الابتكار والمشروعات»')
    b.add('about.projects.lead', proj, ':scope > p:nth-of-type(1)', 'longtext', 'نص قسم المشروعات')
    # قايمة المشروعات كل سطر فيها فيه رابط جوه، فبتفضل ثابتة.
    return b


# ---------------------------------------------------------------- المكتبة
def _library(soup):
    b = Builder('library')
    wrap = _wrap(soup)
    head = wrap.select_one('section:nth-of-type(1)')
    b.add('library.title', head, 'h1', 'text', 'عنوان الصفحة')
    b.add('library.lead', head, 'p:nth-of-type(1)', 'longtext', 'الجملة تحت العنوان')
    body = wrap.select_one('section:nth-of-type(2)')
    b.add('library.p1', body, ':scope > p:nth-of-type(1)', 'longtext', 'فقرة «المكتبة قيد الإعداد»')
    b.add('library.p2', body, ':scope > p:nth-of-type(2)', 'longtext', 'فقرة البديل')
    laws = body.select_one('div:nth-of-type(1)')
    b.add('library.laws.title', laws, 'h2 a', 'link', 'عنوان «مكتبة القوانين» (رابط)')
    b.add('library.laws.text', laws, ':scope > p:nth-of-type(1)', 'longtext', 'نص «مكتبة القوانين»')
    b.add('library.laws.btn', laws, ':scope > p:nth-of-type(2) a', 'link', 'زر «تصفح مكتبة القوانين»')
    res = body.select_one('div:nth-of-type(2)')
    b.add('library.research.title', res, 'h2 a', 'link',
          'عنوان «مركز البحث القانوني» (رابط)')
    b.add('library.research.text', res, ':scope > p:nth-of-type(1)', 'longtext',
          'نص «مركز البحث القانوني»')
    b.add('library.research.btn', res, ':scope > p:nth-of-type(2) a', 'link', 'زر «افتح المركز»')
    b.add('library.more.btn1', body, ':scope > p:nth-of-type(3) a:nth-of-type(1)', 'link',
          'زر «المقالات»')
    b.add('library.more.btn2', body, ':scope > p:nth-of-type(3) a:nth-of-type(2)', 'link',
          'زر «الفيديوهات»')
    return b


# ---------------------------------------------------------------- البحث
def _search(soup):
    b = Builder('search')
    head = soup.select_one('main section:nth-of-type(1) .in')
    b.add('search.title', head, 'h1', 'text', 'عنوان الصفحة')
    b.add('search.lead', head, 'p:nth-of-type(1)', 'longtext', 'الجملة تحت العنوان')
    b.add('search.hint', soup, 'main p.srch-hint', 'longtext', 'سطر تحت مربع البحث')
    b.add('search.empty', soup, '#srchEmpty > p.srch-empty-msg', 'longtext',
          'رسالة «مفيش نتائج»')
    # سطر «أو دوّر على جوجل» فيه الرابط نفسه، فبيفضل ثابت.
    b.add('search.google.btn', soup, '#srchEmpty a.srch-google', 'link',
          'زر البحث في جوجل')
    return b


# ---------------------------------------------------------------- فهرس مجالات العمل
def _legal_index(soup):
    b = Builder('legal')
    hero = soup.select_one('main section.mh')
    b.add('legal.kick', hero, '.kick', 'text', 'الكلمة الصغيرة فوق العنوان')
    b.add('legal.title', hero, 'h1', 'text', 'العنوان الرئيسي')
    b.add('legal.sub', hero, '.ar', 'text', 'الجملة تحت العنوان')
    b.add('legal.intro', hero, 'p.hsub', 'longtext', 'الوصف تحت الجملة')
    b.add('legal.btn1', hero, 'a.btn.btn-g', 'link', 'زر «احجز استشارة»')
    b.add('legal.btn2', hero, 'a.btn.btn-o', 'link', 'زر «كل مجالات العمل»')

    scope = soup.select_one('#scope')
    b.add('legal.scope.title', scope, 'h2', 'text', 'عنوان «المجالات الأساسية»')
    b.each('legal.scope.c{i}.t', scope, '.grid a.card h3', 'text', 'مجال أساسي {i} — الاسم')
    b.each('legal.scope.c{i}.d', scope, '.grid a.card p', 'longtext', 'مجال أساسي {i} — الوصف')

    more = soup.select_one('#how')
    b.add('legal.more.title', more, 'h2', 'text', 'عنوان «مجالات أخرى نعمل فيها»')
    b.each('legal.more.c{i}.t', more, '.grid a.card h3', 'text', 'مجال إضافي {i} — الاسم')
    b.each('legal.more.c{i}.d', more, '.grid a.card p', 'longtext', 'مجال إضافي {i} — الوصف')

    faq = soup.select_one('#faq')
    b.add('legal.faq.title', faq, 'h2', 'text', 'عنوان «أسئلة متكررة»')
    b.each('legal.faq.c{i}.t', faq, '.grid div.card h3', 'text', 'سؤال {i}')
    b.each('legal.faq.c{i}.d', faq, '.grid div.card p', 'longtext', 'جواب {i}')
    b.add('legal.faq.note', faq, ':scope > p.scope', 'longtext', 'تنويه أسفل الأسئلة')

    band = soup.select_one('main section.band.fband')
    b.add('legal.founder.name', band, 'h2', 'text', 'اسم المؤسس')
    b.add('legal.founder.role', band, 'span.role', 'text', 'صفة المؤسس')
    b.add('legal.founder.lead', band, 'p.lead', 'longtext', 'نبذة المؤسس')
    b.add('legal.founder.btn', band, 'a.btn', 'link', 'زر «الملف المهني»')

    other = soup.select('main section')[-1]
    b.add('legal.other.title', other, 'h2', 'text', 'عنوان «مجالات تانية»')
    b.each('legal.other.c{i}.t', other, '.grid a.card h3', 'text', 'مجال مختصر {i} — الاسم')
    b.each('legal.other.c{i}.d', other, '.grid a.card p', 'longtext', 'مجال مختصر {i} — الوصف')
    b.add('legal.other.cta.title', other, '.cta-box h3', 'text', 'عنوان صندوق الحجز')
    b.add('legal.other.cta.text', other, '.cta-box p', 'longtext', 'نص صندوق الحجز')
    b.add('legal.other.cta.btn', other, '.cta-box a.btn', 'link', 'زر الحجز')
    return b


BUILDERS = {
    'apps': _apps,
    'apps/office': _apps_office,
    'apps/cashier': _apps_cashier,
    'apps/empire': _apps_empire,
    'contact': _contact,
    'reviews': _reviews,
    'members': _members,
    'about': _about,
    'library': _library,
    'search': _search,
    'legal': _legal_index,
}


def items(page, soup=None):
    """عناصر الصفحة بالترتيب: (المفتاح، العنصر، النوع، الاسم، التلميح)."""
    if soup is None:
        path = os.path.join(ROOT, PAGES[page])
        with open(path, encoding='utf-8') as fh:
            soup = BeautifulSoup(fh.read(), 'html.parser')
    builder = BUILDERS[page](soup)
    for problem in builder.problems:
        sys.stderr.write('pages_extra %s: %s\n' % (page, problem))
    return builder.items


def all_blocks():
    """BLOCKS-style entries for every extra page, in page order."""
    out = {}
    for page in PAGES:
        try:
            rows = items(page)
        except Exception as exc:  # صفحة اتغيّرت شكلها: منكسرش المحرّك
            sys.stderr.write('pages_extra %s: %s\n' % (page, exc))
            rows = []
        out[page] = [(key, page, '[data-cms="%s"]' % key, kind, label, hint)
                     for key, el, kind, label, hint in rows]
    return out


if __name__ == '__main__':
    for page in PAGES:
        rows = items(page)
        print('%-14s %3d بلوك' % (page, len(rows)))
