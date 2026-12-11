"""التنظيف والترشيح بالكود: تطبيع، تجميع المتشابه، استبعاد المنشور والقائمة السوداء."""
import datetime

from . import areas
from .blocklist import Blocklist
from .models import Topic
from .normalize import key_of, normalize, similarity, token_set


def _merge(target, cand):
    target.sources = sorted(set(target.sources) | {cand.source})
    target.members += 1
    target.is_new_law = target.is_new_law or cand.is_new_law
    if cand.area and not target.area:
        target.area = cand.area
    for k, v in (cand.signals or {}).items():
        if k in ("impressions", "ctr", "position", "views"):
            cur = target.signals.get(k)
            if cur is None:
                target.signals[k] = v
            elif k in ("impressions", "views"):
                target.signals[k] = max(cur, v)
        elif k not in target.signals:
            target.signals[k] = v
    # العنوان الأطول عادةً الأوصف
    if len(cand.title_ar) > len(target.title_ar) and len(cand.title_ar) <= 110:
        target.title_ar = cand.title_ar
    return target


def same_topic(a, b, threshold=0.82, min_shared=2, min_contain=0.75):
    """نفس الموضوع؟ كلمات مشتركة كفاية، أو تشابه عالي."""
    ta, tb = token_set(a), token_set(b)
    if not ta or not tb:
        return normalize(a) == normalize(b)
    shared = len(ta & tb)
    contain = shared / float(min(len(ta), len(tb)))
    return (shared >= min_shared and contain >= min_contain) or \
        similarity(a, b) >= threshold


def group(candidates, threshold=0.82, min_shared=2):
    """تجميع المرشحين المتشابهين في موضوع واحد. الترتيب ثابت (مش عشوائي)."""
    topics = []
    for cand in candidates:
        title = (cand.title_ar or "").strip()
        if not title:
            continue
        area = cand.area or areas.classify(title)[0]
        hit = None
        for t in topics:
            if same_topic(title, t.title_ar, threshold=threshold, min_shared=min_shared):
                hit = t
                break
        if hit is None:
            topics.append(Topic(
                key=key_of(title), title_ar=title, area=area,
                sources=[cand.source], signals=dict(cand.signals or {}),
                is_new_law=cand.is_new_law, url=cand.url,
                is_seasonal=cand.source == "seasonal"))
        else:
            _merge(hit, cand)
    return topics


def pre_score(topic, weights=None):
    """درجة أولية بالكود: كام مصدر قال الموضوع ده، وهل قانون جديد، وموسمه."""
    s = 0.0
    s += 2.0 * len(topic.sources)
    s += 1.5 * (1 if topic.is_new_law else 0)
    s += 1.5 * (1 if topic.is_seasonal else 0)
    sig = topic.signals or {}
    if sig.get("impressions"):
        s += min(3.0, sig["impressions"] / 200.0)
    if sig.get("views"):
        s += min(2.0, sig["views"] / 100000.0)
    if topic.area:
        s += 0.5
    return s


def _published_titles(articles_dir, published_slugs):
    """عناوين المقالات المنشورة فعلاً على الموقع."""
    import os
    import re
    out = []
    if os.path.isdir(articles_dir):
        for slug in sorted(os.listdir(articles_dir)):
            page = os.path.join(articles_dir, slug, "index.html")
            if not os.path.isfile(page):
                continue
            try:
                html = open(page, encoding="utf-8").read(4000)
            except OSError:
                continue
            m = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
            title = re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else slug.replace("-", " ")
            out.append((slug, title))
    for slug in published_slugs:
        out.append((slug, slug.replace("-", " ")))
    return out


def exclude_published(topics, articles_dir, published_slugs, threshold=0.8, recent_titles=None):
    """استبعاد أي موضوع ليه مقال موجود، أو اتنشر، أو اتاختار في آخر ٣٠ يوم."""
    published = _published_titles(articles_dir, published_slugs)
    for title in (recent_titles or []):
        published.append(("topic_log", title))
    allowed, blocked = [], []
    for t in topics:
        why = ""
        for slug, title in published:
            if similarity(t.title_ar, title) >= threshold:
                why = "قريب من مقال موجود: %s" % slug
                break
        if why:
            t.signals["blocked_reason"] = why
            blocked.append(t)
        else:
            allowed.append(t)
    return allowed, blocked


def apply_all(candidates, cfg, today, articles_dir, published_slugs,
              blocklist_path=None, recent_titles=None):
    """كل الترشيح بالكود قبل التقييم. بيرجع (topics, stats)."""
    topics = group(candidates)
    for t in topics:
        t.pre_score = pre_score(t)
    topics.sort(key=lambda t: (-t.pre_score, t.title_ar))

    bl = Blocklist.load(blocklist_path)
    allowed, blocked_bl = bl.apply(topics)
    allowed, blocked_pub = exclude_published(allowed, articles_dir, published_slugs,
                                             recent_titles=recent_titles)

    # المواضيع بلا مجال واضح بتتساب للمرحلة اللي بعدها (بوابة الوقائع بترفضها
    # وتكتب السبب)، بس مش بتاخد أولوية على مواضيع واضحة.
    limit = int(cfg.get("max_candidates_for_scoring", 40))
    allowed.sort(key=lambda t: (-t.pre_score, t.title_ar))
    stats = {
        "groups": len(topics),
        "blocked_blocklist": [{"title": t.title_ar, "why": t.signals.get("blocked_reason")}
                              for t in blocked_bl][:20],
        "blocked_published": [{"title": t.title_ar, "why": t.signals.get("blocked_reason")}
                              for t in blocked_pub][:20],
        "blocked_blocklist_count": len(blocked_bl),
        "blocked_published_count": len(blocked_pub),
    }
    return allowed[:limit], stats
