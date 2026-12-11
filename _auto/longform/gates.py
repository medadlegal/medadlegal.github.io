"""بوابات السكريبت قبل أي رندر: أرقام، مواد، عبارات ممنوعة، بنية، تاريخ الوقائع، جملة المسؤولية.

أي بوابة تفشل = مفيش نشر، والفيديو في حالة failed مع السبب.
"""
import re

from . import numbers, spelling

MARK = re.compile(r"\[\[\[?(.+?)\]\]\]?")
ARTICLE_RE = re.compile(r"الماد[ةه]\s*\(?\s*([0-9]{1,3})\s*\)?")
LAW_RE = re.compile(r"قانون\s*(?:رقم\s*)?([0-9]{1,3})\s*ل\s*سنة\s*([0-9]{4})")

SECTION_KINDS = ("hook", "context", "point", "steps", "disclaimer")


def spoken(sentence):
    return MARK.sub(r"\1", sentence or "").strip()


def beats_of(script):
    out = []
    for section in script.get("sections") or []:
        for beat in section.get("beats") or []:
            out.append((section, beat))
    return out


ORDINAL_RE = re.compile(r"^\s*([0-9\u0660-\u0669]{1,2})\s*[.)\-]\s*")


def screen_text(beat):
    """النص المكتوب على الشاشة. ترقيم الخطوات (1. 2. 3.) مش رقم واقعة، فبيتشال
    قبل فحص الأرقام عشان ميتحسبش رقم من عندنا."""
    card = beat.get("card") or {}
    parts = [card.get("title") or ""] + list(card.get("lines") or [])
    if card.get("badge"):
        parts.append(str(card["badge"]))
    cleaned = []
    for part in parts:
        part = ORDINAL_RE.sub("", str(part or ""))
        if part:
            cleaned.append(part)
    return "\n".join(cleaned)


def all_texts(script):
    """(موضع، النص) لكل نص منطوق أو مكتوب في السكريبت."""
    out = []
    for section, beat in beats_of(script):
        out.append(("صوت %s" % section["id"], spoken(beat.get("sentence"))))
        if screen_text(beat):
            out.append(("شاشة %s" % section["id"], screen_text(beat)))
    return out


def word_count(script):
    return sum(len(spoken(b.get("sentence")).split()) for _, b in beats_of(script))


# ---------------- البوابات ----------------

def check_structure(script, cfg, sheet_ids=(), kind="long"):
    errors, checks = [], {}
    spec = cfg["long"] if kind == "long" else cfg["short"]
    words_spec = cfg["script"] if kind == "long" else cfg["short_script"]
    sections = script.get("sections") or []
    if not sections:
        return ["السكريبت مفيهوش أقسام."], {}
    kinds = [s.get("kind") for s in sections]
    checks["sections"] = len(sections)
    checks["kinds"] = kinds
    if kinds.count("hook") != 1:
        errors.append("لازم قسم hook واحد بالظبط (لقيت %d)." % kinds.count("hook"))
    if kinds.count("disclaimer") != 1:
        errors.append("لازم قسم disclaimer واحد بالظبط (لقيت %d)." % kinds.count("disclaimer"))
    if kinds.count("steps") != 1:
        errors.append("لازم قسم steps واحد بالظبط (لقيت %d)." % kinds.count("steps"))
    points = kinds.count("point")
    checks["points"] = points
    if not (spec["min_points"] <= points <= spec["max_points"]):
        errors.append("عدد النقاط %d بره المدى %d-%d." % (points, spec["min_points"],
                                                        spec["max_points"]))
    for section in sections:
        n = len(section.get("beats") or [])
        if section.get("kind") == "point" and not (spec["beats_per_section_min"] <= n
                                                   <= spec["beats_per_section_max"]):
            errors.append("القسم %s فيه %d بيت، والمسموح %d-%d." % (
                section.get("id"), n, spec["beats_per_section_min"],
                spec["beats_per_section_max"]))
    steps = [s for s in sections if s.get("kind") == "steps"]
    if steps:
        n = len(steps[0].get("beats") or [])
        checks["steps"] = n
        if not (spec["min_steps"] <= n <= spec["max_steps"]):
            errors.append("الخطوات العملية %d، والمسموح %d-%d." % (n, spec["min_steps"],
                                                              spec["max_steps"]))
    words = word_count(script)
    checks["words"] = words
    # للـShort المدى تقريبي: القيد الحقيقي هو مدة الفيديو النهائية (٩٠–١٢٠ ثانية)
    lo = words_spec["min_words"] * (1.0 if kind == "long" else 0.85)
    if not (lo <= words <= words_spec["max_words"]):
        errors.append("عدد كلمات التعليق %d بره المدى %d-%d." % (
            words, words_spec["min_words"], words_spec["max_words"]))
    known = set(sheet_ids)
    for section in sections:
        if section.get("kind") != "disclaimer" and not section.get("fact_ids"):
            errors.append("القسم %s مش مربوط بأي واقعة." % section.get("id"))
        for fid in section.get("fact_ids") or []:
            if fid not in known:
                errors.append("القسم %s مربوط بواقعة مش موجودة أو مش نافذة: %s"
                              % (section.get("id"), fid))
    for beat in script.get("beats") or []:
        if not spoken(beat.get("sentence")):
            errors.append("بيت من غير نص منطوق.")
    return errors, checks


def check_numbers(script, sheet):
    allowed = numbers.allowed_values(sheet.number_source_text())
    errors, seen = [], []
    for label, text in all_texts(script):
        for token in numbers.extract(text, label):
            seen.append(token)
            if token["value"] not in allowed:
                errors.append("رقم مش في الوقائع: «%s» في %s." % (token["raw"], label))
    return errors, {"numbers": sorted({t["value"] for t in seen})}


def check_articles(script, sheet):
    """أي «المادة N» لازم تكون مادة واقعة من الوقائع المربوطة بالقسم نفسه."""
    errors = []
    article_by_fact = sheet.article_map()
    sheet_articles = set(article_by_fact.values())
    for section, beat in beats_of(script):
        text = spoken(beat.get("sentence")) + "\n" + screen_text(beat)
        for num in ARTICLE_RE.findall(numbers.to_latin_digits(text)):
            num = num.lstrip("0") or "0"
            allowed = {str(article_by_fact.get(fid)) for fid in (section.get("fact_ids") or [])}
            if num not in allowed and num not in sheet_articles:
                errors.append("المادة %s مذكورة في %s ومش في وقائع القسم." % (num, section.get("id")))
    for law_no, year in LAW_RE.findall(numbers.to_latin_digits(script.get("sections") and
                                                              "\n".join(spoken(b.get("sentence")) or ""
                                                                        for _, b in beats_of(script)) or "")):
        if "%s/%s" % (law_no, year) not in _sheet_laws(sheet):
            errors.append("قانون %s لسنة %s مش في الوقائع." % (law_no, year))
    return errors, {}


def _sheet_laws(sheet):
    out = set()
    for fact in sheet.facts:
        out.add("%s/%s" % (str(fact.get("law_no")).lstrip("0"), fact.get("law_year")))
    return out


def check_blocklist(script, phrases):
    errors = []
    haystack = "\n".join(t for _, t in all_texts(script))
    norm = numbers.normalize(numbers.to_latin_digits(haystack))
    for phrase, category in phrases:
        needle = numbers.normalize(numbers.to_latin_digits(phrase))
        if not needle:
            continue
        if category == "filler_words":
            # كلمة كاملة بس: «بص» ممنوعة، «بصراحة» مش ممنوعة، و«بيبقى» مسموحة
            # رغم إنها جواها «بقى».
            pattern = r"(?<![\w\u0600-\u06FF])%s(?![\w\u0600-\u06FF])" % re.escape(needle)
            if re.search(pattern, norm):
                errors.append("كلمة حشو ممنوعة (%s): «%s»." % (category, phrase))
        elif needle in norm:
            errors.append("عبارة ممنوعة (%s): «%s»." % (category, phrase))
    return errors, {}


def check_disclaimer(script, cfg):
    errors = []
    wanted = numbers.normalize(cfg["end_card"]["disclaimer"])
    found = False
    for section in script.get("sections") or []:
        if section.get("kind") != "disclaimer":
            continue
        for beat in section.get("beats") or []:
            text = numbers.normalize(spoken(beat.get("sentence")) + " " + screen_text(beat))
            if wanted and wanted in text:
                found = True
    if not found:
        errors.append("جملة المسؤولية مش موجودة بنصها في قسم disclaimer: «%s»." %
                      cfg["end_card"]["disclaimer"])
    return errors, {"disclaimer": found}


def check_as_of(script, sheet, cfg):
    """لو الموضوع فيه وقائع بتاريخ، لازم «حتى تاريخ كذا» تظهر بصوت ونص."""
    errors = []
    as_of = sheet.as_of()
    screen_line = cfg["as_of"]["screen_template"].format(as_of=as_of, as_of_words=numbers.date_words(as_of))
    voice_line = cfg["as_of"]["voice_template"].format(as_of=as_of, as_of_words=numbers.date_words(as_of))
    if not cfg["as_of"].get("require_voice_line", True):
        return [], {"as_of": as_of}
    spoken_all = numbers.normalize(" ".join(spoken(b.get("sentence")) or "" for _, b in beats_of(script)))
    screen_all = numbers.normalize(" ".join(screen_text(b) for _, b in beats_of(script)))
    want_voice = numbers.normalize(numbers.to_latin_digits(voice_line))
    want_screen = numbers.normalize(numbers.to_latin_digits(screen_line))
    if want_voice not in spoken_all:
        errors.append("جملة «%s» مش موجودة في الصوت." % voice_line)
    if want_screen not in screen_all:
        errors.append("جملة «%s» مش موجودة على الشاشة." % screen_line)
    return errors, {"as_of": as_of}


def run_script_gates(script, sheet, cfg, kind="long"):
    """كل بوابات النصوص. بيرجع dict فيه ok/errors/checks."""
    errors, checks = [], {}
    for fn, args in (
        (check_structure, (script, cfg, sheet.ids, kind)),
        (check_numbers, (script, sheet)),
        (check_articles, (script, sheet)),
        (check_disclaimer, (script, cfg)),
        (check_as_of, (script, sheet, cfg)),
        (spelling.check, (script,)),
    ):
        errs, chk = fn(*args)
        errors.extend(errs)
        checks.update(chk)
    return {"ok": not errors, "errors": errors, "checks": checks}
