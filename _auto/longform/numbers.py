"""استخراج الأرقام من نص عربي (رقمية أو مكتوبة بالحروف) لمقارنتها بورقة الوقائع.

الهدف: أي رقم أو مدة أو مادة في الفيديو لازم يكون موجود حرفيًا في الوقائع.
"""
import re

AR_DIGITS = "٠١٢٣٤٥٦٧٨٩"
TASHKEEL = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
DIGIT_RE = re.compile(r"[0-9\u0660-\u0669]+")

# كلمات الأرقام بالعامية والفصحى بعد التطبيع (أ→ا، ة→ه، ى→ي، بدون تشكيل)
LEXICON = {
    "واحد": 1, "واحده": 1, "احد": 1, "اتنين": 2, "اثنين": 2, "اثنان": 2, "تنين": 2,
    "تلاته": 3, "ثلاثه": 3, "تلات": 3, "ثلاث": 3,
    "اربعه": 4, "اربع": 4, "خمسه": 5, "خمس": 5, "سته": 6, "ست": 6,
    "سبعه": 7, "سبع": 7, "تمانيه": 8, "ثمانيه": 8, "تمان": 8, "ثمان": 8,
    "تسعه": 9, "تسع": 9, "عشره": 10, "عشر": 10,
    "حداشر": 11, "احدعشر": 11, "اتناشر": 12, "اثناعشر": 12, "اتناعشر": 12,
    "تلتاشر": 13, "ثلاثهعشر": 13, "اربعtاشر": 14, "اربعتاشر": 14, "اربعهعشر": 14,
    "خمستاشر": 15, "خمسهعشر": 15, "ستاشر": 16, "ستهعشر": 16,
    "سبعتاشر": 17, "سبعهعشر": 17, "تمنتاشر": 18, "ثمانيهعشر": 18,
    "تسعتاشر": 19, "تسعهعشر": 19,
    "عشرين": 20, "عشرون": 20, "تلاتين": 30, "ثلاثين": 30, "ثلاثون": 30,
    "اربعين": 40, "اربعون": 40, "خمسين": 50, "خمسون": 50,
    "ستين": 60, "ستون": 60, "سبعين": 70, "سبعون": 70,
    "تمانين": 80, "ثمانين": 80, "ثمانون": 80, "تسعين": 90, "تسعون": 90,
    "ميه": 100, "مايه": 100, "مائه": 100, "مئه": 100, "ميتين": 200, "مايتين": 200,
    "تلتميه": 300, "تلتمایه": 300, "اربعميه": 400, "اربعمايه": 400, "خمسميه": 500,
    "خمسمایه": 500, "ستميه": 600, "ستمایه": 600, "مايتان": 200, "مايتين": 200,
    "سبعميه": 700, "سبعمايه": 700, "تمانميه": 800, "تمانمايه": 800,
    "تسعميه": 900, "تسعمايه": 900,
    "الف": 1000, "الاف": 1000, "الفين": 2000, "الفان": 2000, "تلاتلاف": 3000,
    "مليون": 1000000, "مليونين": 2000000,
}

UNITS = {
    "يوم", "ايام", "شهر", "شهور", "اشهر", "سنه", "سنوات", "سنين", "اسابيع", "اسبوع",
    "ساعه", "ساعات", "دقيقه", "دقايق", "جنيه", "جنية", "جنيها", "جنيهات", "مره", "مرات", "جزء",
}

# المثنى: الكلمة نفسها معناها اتنين + وحدة، فمش محتاجة وحدة بعدها
DUALS = {
    "يومين": 2, "شهرين": 2, "سنتين": 2, "اسبوعين": 2, "ساعتين": 2,
    "دقيقتين": 2, "مرتين": 2, "حالتين": 2, "طرفين": 2,
}
PERCENT = {"في", "الميه", "بالميه", "%"}
REF_WORDS = {"ماده", "الماده", "مواد", "قانون", "القانون", "رقم", "بالماده", "تاريخ"}


def normalize(text):
    text = str(text or "")
    text = TASHKEEL.sub("", text)
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ٱ", "ا"), ("ى", "ي"), ("ة", "ه"), ("ؤ", "و"), ("ئ", "ي")):
        text = text.replace(a, b)
    return text


def to_latin_digits(text):
    return "".join(str(AR_DIGITS.index(ch)) if ch in AR_DIGITS else ch for ch in text)


def _tokens(text):
    norm = normalize(to_latin_digits(text))
    return [t for t in re.split(r"[^\w%]+", norm) if t]


def _strip_wa(token):
    if token.startswith("و") and len(token) > 1 and token[1:] in LEXICON:
        return token[1:]
    return token


def extract(text, label="", relevance=True):
    """بترجع لستة {value, raw, label}. relevance=True معناها بناخد الأرقام المكتوبة
    بالحروف اللي ليها وحدة قياس أو إشارة مادة/قانون بس (عشان «واحد من الناس» متتحسبش)."""
    out = []
    tokens = _tokens(text)
    consumed = set()
    for i, tok in enumerate(tokens):
        if i in consumed:
            continue
        if re.fullmatch(r"[0-9]+", tok):
            out.append({"value": int(tok), "raw": tok, "label": label, "kind": "digit"})
            continue
        base = _strip_wa(tok)
        if base in DUALS:
            out.append({"value": DUALS[base], "raw": tok, "label": label, "kind": "dual"})
            continue
        if base not in LEXICON:
            continue
        # تسلسل أرقام متصلة: «ميه وخمسه وعشرين»
        total, j, parts = LEXICON[base], i + 1, [tok]
        while j < len(tokens) and _strip_wa(tokens[j]) in LEXICON:
            total += LEXICON[_strip_wa(tokens[j])]
            parts.append(tokens[j])
            j += 1
        for k in range(i + 1, j):
            consumed.add(k)
        if relevance and not _relevant(tokens, i, j):
            continue
        out.append({"value": total, "raw": " ".join(parts), "label": label, "kind": "word"})
    return out


def _relevant(tokens, start, end):
    """الرقم بيتحسب لو له وحدة قياس، أو نسبة، أو إشارة مادة/قانون/تاريخ، أو اسم شهر بعده."""
    before = tokens[max(0, start - 2):start]
    after = tokens[end:end + 2]
    if any(t in REF_WORDS for t in before):
        return True
    if any(t in UNITS for t in after):
        return True
    if any(t in PERCENT for t in after):
        return True
    if any(t in _month_tokens() for t in after) or any(t in _month_tokens() for t in before):
        return True
    return False


def _month_tokens():
    return {normalize(m) for m in MONTHS}


def allowed_values(text):
    """كل الأرقام اللي واردة في نص الوقائع (من غير فلتر الصلة)."""
    return {t["value"] for t in extract(text, label="facts", relevance=False)}


def describe(tokens, limit=8):
    seen, out = set(), []
    for t in tokens:
        key = (t["value"], t["raw"])
        if key in seen:
            continue
        seen.add(key)
        out.append("%s (%s)" % (t["raw"], t["label"] or "بدون موضع"))
        if len(out) >= limit:
            break
    return "، ".join(out)

# ---------- قراءة التواريخ بالحروف (لازم التاريخ يتقال بالصوت مفهوم) ----------

ONES = ["", "واحد", "اثنان", "ثلاثة", "أربعة", "خمسة", "ستة", "سبعة", "ثمانية", "تسعة"]
TEENS = {10: "عشرة", 11: "أحد عشر", 12: "اثنا عشر", 13: "ثلاثة عشر", 14: "أربعة عشر",
         15: "خمسة عشر", 16: "ستة عشر", 17: "سبعة عشر", 18: "ثمانية عشر", 19: "تسعة عشر"}
TENS = {20: "عشرون", 30: "ثلاثون", 40: "أربعون", 50: "خمسون", 60: "ستون",
        70: "سبعون", 80: "ثمانون", 90: "تسعون"}
HUNDREDS = {100: "مائة", 200: "مئتان", 300: "ثلاثمائة", 400: "أربعمائة", 500: "خمسمائة",
            600: "ستمائة", 700: "سبعمائة", 800: "ثمانمائة", 900: "تسعمائة"}
MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس",
          "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def to_words(n):
    """رقم لفظي بالفصحى لحد ٩٩٩٩ — للتاريخ المنطوق."""
    n = int(n)
    if n == 0:
        return "صفر"
    if n < 10:
        return ONES[n]
    if n < 20:
        return TEENS[n]
    if n < 100:
        tens, unit = divmod(n, 10)
        base = TENS[tens * 10]
        return ("%s و%s" % (ONES[unit], base)) if unit else base
    if n < 1000:
        hundreds, rest = divmod(n, 100)
        base = HUNDREDS[hundreds * 100]
        return ("%s و%s" % (base, to_words(rest))) if rest else base
    thousands, rest = divmod(n, 1000)
    if thousands == 1:
        base = "ألف"
    elif thousands == 2:
        base = "ألفان"
    else:
        base = "%s آلاف" % to_words(thousands)
    return ("%s و%s" % (base, to_words(rest))) if rest else base


def date_words(iso):
    """«2026-12-11» ← «أحد عشر ديسمبر ألفان وستة وعشرون»."""
    parts = str(iso)[:10].split("-")
    if len(parts) != 3:
        return str(iso)
    year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
    if not (1 <= month <= 12):
        return str(iso)
    return "%s %s %s" % (to_words(day), MONTHS[month - 1], to_words(year))
