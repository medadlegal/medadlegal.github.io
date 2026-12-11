"""اقتراحات جوجل ويوتيوب التلقائية لبذور قانونية — مصدر مساعد.

الـ endpoint غير رسمي، فمعزول هنا: لو رجع أي حاجة غير متوقعة، المصدر بيفشل
لوحده والخط بيكمل. مفيش أي طلب متكرر سريع: بين كل بذر وبذر فاصل زمني.
"""
import json
import time

from ..models import Candidate
from ..normalize import normalize
from .base import Adapter

GOOGLE = "https://suggestqueries.google.com/complete/search?client=firefox&hl=ar&gl=eg&q=%s"
YOUTUBE = "https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&hl=ar&gl=eg&q=%s"

# لازم الاقتراح نفسه يلمس حاجة قانونية، وإلا ده ضجيج (اقتراحات دينية/عامة كتير)
LEGAL_WORDS = (
    "قانون", "عقوبه", "عقوبة", "حبس", "غرامه", "غرامة", "قضيه", "قضية", "دعوي",
    "دعوى", "محكمه", "محكمة", "نيابه", "نيابة", "تعويض", "نفقه", "نفقة", "ايجار",
    "إيجار", "شيك", "ميراث", "ورثه", "ورثة", "توكيل", "محامي", "جنحه", "جنحة",
    "جنايه", "جناية", "استئناف", "نقض", "تنفيذ", "حكم", "ماده", "مادة", "فصل تعسفي",
    "خلع", "طلاق", "حضانه", "حضانة", "ابتزاز", "سب", "قذف", "تشهير", "ضريبه",
    "ضريبة", "سجل تجاري", "شركه", "شركة", "عقد", "فسخ", "بطلان", "تقادم", "حقوق",
    "اجازه", "إجازة", "مرتب", "راتب", "تامينات", "تأمينات", "معاش", "خطأ طبي",
    "تعسفي", "انذار", "إنذار", "صحيفه", "صحيفة", "رسوم", "كفاله", "كفالة",
)


def _legal(title):
    t = " %s " % normalize(title)
    return any((" %s " % normalize(w)) in t for w in LEGAL_WORDS)


def parse_suggestions(raw):
    """رد جوجل: ["البذر", ["اقتراح1", ...], [], {...}]."""
    if isinstance(raw, (bytes, str)):
        raw = json.loads(raw)
    if not isinstance(raw, list) or len(raw) < 2 or not isinstance(raw[1], list):
        raise ValueError("شكل رد الاقتراحات غير متوقع")
    out = []
    for item in raw[1]:
        text = item if isinstance(item, str) else (item[0] if isinstance(item, list) and item else "")
        if isinstance(text, str) and text.strip():
            out.append(text.strip())
    return out


class AutocompleteAdapter(Adapter):
    name = "autocomplete"
    label = "الاقتراحات التلقائية (جوجل ويوتيوب)"

    def fetch_candidates(self):
        seeds = [s for s in (self.cfg.get("seeds") or []) if s.strip()]
        seeds = seeds[: int(self.cfg.get("max_seeds", 10))]
        pause = float(self.cfg.get("pause_seconds", 0.7))
        found, seen = [], set()
        for i, seed in enumerate(seeds):
            if i and pause:
                time.sleep(pause)
            for engine, url in (("google_suggest", GOOGLE), ("youtube_suggest", YOUTUBE)):
                try:
                    raw = self.http.get_json(url % self.http.quote(seed), retries=0)
                    suggestions = parse_suggestions(raw)
                except Exception as e:  # مصدر مساعد: الفشل هنا مش فشل الخط
                    self.warnings.append("%s: %s" % (engine, e))
                    continue
                for rank, text in enumerate(suggestions, 1):
                    if not _legal(text):
                        continue
                    key = normalize(text)
                    if key in seen:
                        continue
                    seen.add(key)
                    found.append(Candidate(title_ar=text, source=engine, rank=rank,
                                           signals={"seed": seed}))
        return found
