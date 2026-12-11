"""بوابة الوقائع: مفيش كتابة عن موضوع من غير وقائع موثقة وحديثة.

الوقائع في _auto/facts.json (ملف في الريبو). كل واقعة لازم يكون فيها:
  source          — المصدر اللي اتاخد منه النص
  source_date     — تاريخ المستند/النص في المصدر
  last_reviewed   — آخر مرة المستشار أو إحنا راجعنا النص
الوقائع القديمة اللي لسه فيها verified_on بتتعامل كـ last_reviewed.
"""
import datetime

from .normalize import similarity, token_set

MIN_KEYWORD_HITS = 2
TOPIC_HITS = 2  # كلمتين من موضوع الواقعة نفسها على الأقل، مش كلمة واحدة

# كلمات قانونية عامة بتتكرر في كل واقعة تقريبًا، فمش دليل على إن الواقعة عن نفس
# الموضوع. بنشيلها من المقارنة عشان «مجلس النواب يناقش تعديل قانون» ميتحسبش
# مطابق لورقة وقائع عن النفقة.
GENERIC = {
    "قانون", "قوانين", "ماده", "مواد", "حكم", "احكام", "قرار", "قرارات",
    "تعديل", "تعديلات", "مصر", "مصري", "مصريه", "جديد", "جديده", "نص", "نصوص",
    "لائحه", "شان", "بشان", "عام", "عامه", "قانوني", "قانونيه", "تشريع",
}


def _key_tokens(text):
    return {t for t in token_set(text) if t not in GENERIC}


def _stem(token):
    """جذع خفيف: بيوحّد إضافي/إضافية وساعة/ساعات من غير ما يلمس المعنى."""
    return token.rstrip("ةهىي")


def _same_word(a, b):
    """نفس الكلمة أو صيغة قريبة منها (إضافي/الإضافية، أجر/أجور مش مطلوبة)."""
    if a == b:
        return True
    if _stem(a) == _stem(b):
        return True
    short, long = (a, b) if len(a) <= len(b) else (b, a)
    return len(short) >= 3 and long.startswith(short) and len(long) - len(short) <= 2


def _shared(left, right):
    """كلمات مشتركة مع السماح بصيغ قريبة من نفس الكلمة."""
    return {a for a in left if any(_same_word(a, b) for b in right)}


def _topic_similarity(title_tokens, topic_tokens):
    """تشابه الموضوع بعد استبعاد الكلمات العامة (قانون، حكم، جديد...)."""
    if not title_tokens or not topic_tokens:
        return 0.0
    shared = _shared(title_tokens, topic_tokens)
    if not shared:
        return 0.0
    jaccard = len(shared) / float(len(title_tokens | topic_tokens))
    contain = len(shared) / float(min(len(title_tokens), len(topic_tokens)))
    return max(jaccard, contain * 0.95)


def _score(title, fact):
    """(تشابه الموضوع، كلمات مشتركة مع الموضوع، إجمالي الكلمات المشتركة)."""
    topic_tokens = _key_tokens(fact.get("topic") or "")
    text_tokens = _key_tokens(fact.get("text") or "")
    title_tokens = _key_tokens(title)
    shared_topic = _shared(title_tokens, topic_tokens)
    shared_text = _shared(title_tokens, text_tokens)
    return (_topic_similarity(title_tokens, topic_tokens),
            len(shared_topic), len(shared_topic | shared_text))


def _date(value):
    if not value:
        return None
    try:
        return datetime.date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def fact_source(fact):
    return (fact.get("source") or fact.get("source_url") or "").strip()


def fact_source_date(fact):
    return _date(fact.get("source_date"))


def fact_last_reviewed(fact):
    return _date(fact.get("last_reviewed") or fact.get("verified_on"))


def months_between(a, b):
    return (b.year - a.year) * 12 + (b.month - a.month)


def _matches(title, fact, strict=False):
    """الواقعة بتتكلم عن نفس الموضوع؟

    لو المجال معروف بنقبل كلمتين مشتركتين. لو المجال مش معروف (موضوع جاي من
    بحث جوجل مثلًا) بنشدّد: تشابه واضح في عنوان الواقعة أو ٣ كلمات مشتركة،
    عشان مفيش واقعة مجال تاني تتحسب للموضوع بالغلط.
    """
    topic_similarity, topic_hits, all_hits = _score(title, fact)
    if topic_similarity >= 0.5:
        return True
    # لازم كلمتين على الأقل من الموضوع نفسه (أو تشابه ٠.٥+). كلمة واحدة مش كفاية:
    # «قانون العمل» في العنوان بتخلي «عمل» تتطابق مع أي مادة فيها كلمة عمل.
    if topic_hits < TOPIC_HITS:
        return False
    return all_hits >= (MIN_KEYWORD_HITS + 1 if strict else MIN_KEYWORD_HITS)


def find_facts(title, area, facts, max_age_months=12, today=None):
    """(ok, وقائع حديثة مطابقة, سبب الرفض لو مرفوض)."""
    today = today or datetime.date.today()
    if isinstance(today, str):
        today = datetime.date.fromisoformat(today)
    area_facts = [f for f in facts if (f.get("area") or "") == area] if area else []
    if area and not area_facts:
        return False, [], "مفيش وقائع موثقة لمجال «%s» في facts.json" % area
    pool = area_facts or facts
    matched = [f for f in pool if _matches(title, f, strict=not area)]
    if not matched:
        if area:
            return False, [], "المجال متاح (%s) بس مفيش وقائع عن الموضوع نفسه" % area
        return False, [], "مفيش وقائع موثقة عن الموضوع ده في facts.json"
    # الأقرب للموضوع الأول، عشان الكاتب ياخد أنسب وقائع مش أول وقائع في المكتبة.
    matched.sort(key=lambda f: _score(title, f), reverse=True)
    fresh, stale = [], []
    for f in matched:
        reviewed = fact_last_reviewed(f)
        if reviewed is None:
            stale.append(f)
        elif months_between(reviewed, today) <= max_age_months:
            fresh.append(f)
        else:
            stale.append(f)
    if not fresh:
        oldest = max((fact_last_reviewed(f) for f in stale if fact_last_reviewed(f)),
                     default=None)
        when = oldest.isoformat() if oldest else "غير معروف"
        return False, [], ("فيه وقائع عن الموضوع بس محتاجة مراجعة (آخر مراجعة %s، "
                           "الحد %d شهر)" % (when, max_age_months))
    return True, fresh, ""


def missing_fields(fact):
    """حقول ناقصة في واقعة — بتتطبع في التقرير عشان تتظبط."""
    out = []
    if not fact_source(fact):
        out.append("source")
    if not fact_source_date(fact):
        out.append("source_date")
    if not fact_last_reviewed(fact):
        out.append("last_reviewed")
    return out


def audit(facts):
    """فحص مكتبة الوقائع كلها: حقول ناقصة وقديمة. مش بيمنع التشغيل."""
    today = datetime.date.today()
    missing, stale = [], []
    for f in facts:
        bad = missing_fields(f)
        if bad:
            missing.append({"id": f.get("id"), "fields": bad})
        reviewed = fact_last_reviewed(f)
        if reviewed and months_between(reviewed, today) > 12:
            stale.append({"id": f.get("id"), "last_reviewed": reviewed.isoformat()})
    return {"missing_fields": missing, "stale": stale, "total": len(facts)}
