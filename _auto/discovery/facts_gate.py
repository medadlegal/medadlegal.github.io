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
    topic = fact.get("topic") or ""
    if topic and similarity(title, topic) >= 0.5:
        return True
    shared = _key_tokens(title) & (_key_tokens(topic) | _key_tokens(fact.get("text") or ""))
    return len(shared) >= (3 if strict else MIN_KEYWORD_HITS)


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
