"""أخبار القوانين: RSS من نقابة المحامين والصحف المصرية + بحث أخبار جوجل.

مفيش scraping: بنقرا الـ feed الرسمي زي ما هو. أي خبر فيه إشارة قانون جديد
أو تعديل بياخد علامة is_new_law.
"""
import re

from ..models import Candidate
from ..normalize import normalize
from .base import Adapter

NEW_LAW_HINTS = ("تعديل", "قانون جديد", "مشروع قانون", "قرار بقانون", "لائحه",
                 "لائحة", "الجريده الرسميه", "الجريدة الرسمية", "الوقائع المصريه",
                 "الوقائع المصرية", "مجلس النواب", "يصدر قانون", "قانون رقم")
LEGAL_HINTS = ("قانون", "محكمه", "محكمة", "نيابه", "نيابة", "عقوبه", "عقوبة", "حبس",
               "غرامه", "غرامة", "قضاء", "حكم", "احكام", "أحكام", "قضيه", "قضية",
               "تشريع", "لائحه", "لائحة", "محامي", "محامين", "نقض", "استئناف",
               "تعويض", "نفقه", "نفقة", "حضانه", "حضانة", "ميراث", "ايجار", "إيجار",
               "شيك", "ضريبه", "ضريبة", "توكيل", "تعديل قانون")


NEWS_PREFIXES = ("عاجل", "رويترز", "مصر", "خاص", "بالفيديو", "صور")


def clean_title(title, max_len=110):
    """عناوين الأخبار بتيجي طويلة وبجزء تاني بعد «..» — بناخد الجزء الأول."""
    t = (title or "").strip()
    if ".." in t:
        head = t.split("..")[0].strip()
        if len(head) >= 12:
            t = head
    t = re.sub(r"\s+", " ", t).strip(" -—|")
    # «مصر.. قانون كذا» / «رويترز: قانون كذا» — بنشيل بادئة الخبر
    for prefix in NEWS_PREFIXES:
        for sep in ("..", ":", " -", "|"):
            head = "%s%s" % (prefix, sep)
            if t.startswith(head) and len(t) > len(head) + 12:
                t = t[len(head):].strip()
                break
    return t[:max_len].strip()


def _has(title, words):
    t = " %s " % normalize(title)
    return any((" %s " % normalize(w)) in t for w in words)


def parse_feed(raw, feed_name, is_new_law_default=False, limit=30):
    """feedparser لو متاح، وإلا قراءة XML مباشرة."""
    items = []
    try:
        import feedparser
        parsed = feedparser.parse(raw)
        entries = parsed.get("entries") or []
        for e in entries:
            items.append({
                "title": (e.get("title") or "").strip(),
                "link": (e.get("link") or "").strip(),
                "published": (e.get("published") or e.get("updated") or "")[:32],
            })
    except ImportError:
        items = _parse_minimal(raw)
    out = []
    for it in items[:limit]:
        title = clean_title(it.get("title") or "")
        if not title:
            continue
        out.append((title, it.get("link") or "", it.get("published") or ""))
    return out


def _parse_minimal(raw):
    """قراءة RSS/Atom بأقل اعتماد ممكن — للحالات اللي feedparser مش متاح فيها."""
    import xml.etree.ElementTree as ET
    if isinstance(raw, str):
        raw = raw.encode("utf-8")
    items = []
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return items
    for node in root.iter():
        tag = node.tag.split("}")[-1].lower()
        if tag not in ("item", "entry"):
            continue
        title = link = published = ""
        for child in node:
            ctag = child.tag.split("}")[-1].lower()
            if ctag == "title" and not title:
                title = (child.text or "").strip()
            elif ctag == "link" and not link:
                link = (child.text or "").strip() or (child.get("href") or "").strip()
            elif ctag in ("pubdate", "published", "updated", "date") and not published:
                published = (child.text or "").strip()
        items.append({"title": title, "link": link, "published": published})
    return items


class RssAdapter(Adapter):
    name = "rss"
    label = "أخبار القوانين (RSS)"

    def fetch_candidates(self):
        feeds = self.cfg.get("feeds") or []
        per_feed = int(self.cfg.get("max_items_per_feed", 30))
        out = []
        for feed in feeds:
            name = feed.get("name") or feed.get("url") or "feed"
            url = feed.get("url") or ""
            if not url:
                continue
            try:
                raw = self.http.get_text(url, retries=0)
            except Exception as e:
                self.warnings.append("%s: %s" % (name, e))
                continue
            for rank, (title, link, published) in enumerate(
                    parse_feed(raw, name, limit=per_feed), 1):
                if not _has(title, LEGAL_HINTS):
                    continue
                out.append(Candidate(
                    title_ar=title, source=self.name, rank=rank, url=link or None,
                    published_at=published[:10] or None,
                    is_new_law=_has(title, NEW_LAW_HINTS),
                    signals={"feed": name}))
        return out
