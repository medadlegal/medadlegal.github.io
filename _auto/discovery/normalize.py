"""تطبيع النص العربي وتشابه العناوين — كود بحت، من غير أي خدمة خارجية.

القواعد مبنية على التطبيع الشائع في البحث العربي: تشكيل وعلامات، توحيد الألف
والياء والتاء المربوطة، وحذف التطويل والترقيم. الهدف تجميع الصيغ المختلفة لنفس
السؤال («الشيك» / «شيك» / «الشيكات») في موضوع واحد.
"""
import re

_DIACRITICS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")
_TATWEEL = "\u0640"
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
# ترقيم عربي (فاصلة، فاصلة منقوطة، علامة استفهام، نقطتان، إلخ) + أي رمز
_PUNCT = re.compile(r"[\u060C\u061B\u061F\u066A-\u066D\u06D4\u06DD\u06DE"
                    r"\u200B-\u200F\u0640!\"#$%&'()*+,\-./:;<=>?@\[\\\]^_`{|}~]+",
                    re.UNICODE)
_SPACES = re.compile(r"\s+")

# كلمات وظيفية مالهاش قيمة في التجميع
STOPWORDS = {
    "في", "من", "على", "عن", "الى", "إلى", "مع", "او", "أو", "و", "ثم", "لكن",
    "هل", "ما", "ماذا", "كيف", "ازاي", "إزاي", "امتى", "إمتى", "ليه", "لماذا",
    "هو", "هي", "هما", "انا", "أنا", "انت", "أنت", "كل", "بعض", "اي", "أي",
    "دي", "ده", "دا", "اللي", "التي", "الذي", "لو", "ان", "أن", "إن", "قد",
    "بعد", "قبل", "حتى", "بين", "عند", "عندي", "فيه", "فيها", "مش", "لا",
    "ولا", "مفيش", "كان", "كانت", "يكون", "تكون", "ضروري", "لازم", "ممكن",
    "ايه", "إيه", "فين", "بتاع", "بتاعة", "بتاعت", "ده", "كده", "يعني", "بس",
}

# بادئات شائعة بتتكرر على نفس الكلمة
_PREFIXES = ("وال", "بال", "كال", "فال", "لل", "ال", "وب", "ول", "و")


def strip_diacritics(text):
    return _DIACRITICS.sub("", text or "").replace(_TATWEEL, "")


def normalize(text):
    """تطبيع كامل: بيتحفظ بيه مفتاح التجميع، ومقارنة المواضيع المنشورة."""
    t = strip_diacritics(text or "")
    t = t.translate(_DIGITS)
    t = t.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ٱ", "ا")
    t = t.replace("ى", "ي").replace("ئ", "ي").replace("ؤ", "و")
    t = t.replace("ة", "ه")
    t = _PUNCT.sub(" ", t)
    t = _SPACES.sub(" ", t).strip()
    return t


_SUFFIXES = (("ات", 5), ("يين", 6), ("ين", 6), ("ون", 6))


def _stem(tok):
    for p in _PREFIXES:
        if len(tok) > len(p) + 2 and tok.startswith(p):
            tok = tok[len(p):]
            break
    for suf, min_len in _SUFFIXES:
        if len(tok) >= min_len and tok.endswith(suf):
            return tok[: -len(suf)]
    return tok


def tokens(text):
    """كلمات مفتاحية: مطبّعة، من غير كلمات وظيفية، ومقصوصة البادئات."""
    out = []
    for raw in normalize(text).split():
        if len(raw) < 3 or raw in STOPWORDS:
            continue
        tok = _stem(raw)
        if len(tok) < 3 or tok in STOPWORDS:
            continue
        out.append(tok)
    return out


def token_set(text):
    return set(tokens(text))


def jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / float(len(a | b))


def similarity(a_title, b_title):
    """تشابه عنوانين: 0 لـ 1. بيجمع Jaccard مع احتواء الكلمات المفتاحية."""
    a, b = token_set(a_title), token_set(b_title)
    if not a or not b:
        return 1.0 if normalize(a_title) == normalize(b_title) else 0.0
    j = jaccard(a, b)
    contain = len(a & b) / float(min(len(a), len(b)))
    return max(j, contain * 0.95)


def key_of(title):
    """مفتاح تجميع ثابت: كلمات الموضوع مرتبة."""
    return " ".join(sorted(token_set(title)))


def contains_phrase(text, phrase):
    """بحث عن عبارة مطبّعة ككلمات كاملة (مش جزء من كلمة)."""
    hay = " %s " % normalize(text)
    needle = " %s " % normalize(phrase)
    return needle in hay
