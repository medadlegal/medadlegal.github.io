#!/usr/bin/env python3
"""بوابات التحقق: اللي بيمنع أي رقم مادة أو ادعاء غير متحقق من إنه ينشر.

الفكرة: مفيش ثقة في الموديل. كل رقم قانوني في المقال أو الريل لازم يتطابق مع بند
موجود في facts.json، وإلا الخط بيوقف ومينشرش حاجة.
"""
import re

AR2LAT = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")

ARTICLE_RE = re.compile(r"الماد[ةه]\s*\(?\s*([0-9]{1,3})\s*\)?\s*(مكرر[ًا]?)?")
LAW_RE = re.compile(r"قانون\s*(?:رقم\s*)?([0-9]{1,3})\s*ل\s*سنة\s*([0-9]{4})")
CASE_RE = re.compile(r"(?:الطعن|نقض|الدستورية|قضائية)\s*(?:رقم\s*)?([0-9]{1,5})")
PERCENT_RE = re.compile(r"([0-9]{1,3})\s*(?:%|في\s*المية|بالمية)")
MONEY_RE = re.compile(r"([0-9][0-9,\.]{2,})\s*(?:جنيه|جنية|ج\.م)")
DURATION_RE = re.compile(r"([0-9]{1,3})\s*(يوم|أيام|شهر|شهور|سنة|سنوات|سنين|أسبوع|أسابيع|ساعة|ساعات)")

BANNED = {
    "مضمون": "وعد بنتيجة مضمونة — ممنوع في أي محتوى للمكتب.",
    "بنضمن": "وعد بنتيجة مضمونة — ممنوع.",
    "هنكسب": "وعد بكسب القضية — ممنوع.",
    "نسبة نجاح": "رقم نجاح مش مسنود — ممنوع.",
    "أكثر من 20 سنة": "ادعاء خبرة غير متحقق — ممنوع.",
    "أكثر من عشرين سنة": "ادعاء خبرة غير متحقق — ممنوع.",
    "أفضل محامي": "تفضيل غير مسنود — ممنوع.",
}

ALLOWED_ICONS = {"scale", "document", "gavel", "child", "pen", "lock", "clock", "warn"}
ALLOWED_TONES = {"fact", "dark", "warn", "fact step"}
HTML_BAD = re.compile(r"<\s*(script|iframe|object|embed|style|form)\b", re.I)
HTML_HANDLER = re.compile(r"\son[a-z]+\s*=", re.I)


def lat(s):
    return (s or "").translate(AR2LAT)


def plain(html):
    txt = re.sub(r"<br\s*/?>", "\n", html or "")
    txt = re.sub(r"</(p|h2|h3|li|blockquote|div)>", "\n", txt)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = txt.replace("&nbsp;", " ").replace("&amp;", "&").replace("&quot;", '"')
    return re.sub(r"[ \t]+", " ", txt).strip()


def word_count(html):
    return len([w for w in plain(html).split() if w.strip()])


def _fact_texts(facts):
    return "\n".join(lat(f.get("text", "")) for f in facts)


def approved_refs(facts):
    """(رقم القانون, السنة, رقم المادة) لكل بند متحقق."""
    laws, arts = set(), set()
    for f in facts:
        law_no, year = str(f.get("law_no", "")), str(f.get("law_year", ""))
        art = lat(str(f.get("article", "")))
        m = re.match(r"([0-9]+)\s*(مكرر[ًا]?)?", art)
        if not m:
            continue
        art_no = m.group(1)
        bis = bool(m.group(2))
        laws.add((law_no, year))
        arts.add((law_no, year, art_no, bis))
    return laws, arts


def _law_near(text, pos, window=160):
    start = max(0, pos - window)
    m = LAW_RE.search(text[start:pos + window])
    return (m.group(1), m.group(2)) if m else None


def check_article(article, facts, limits):
    """بيرجع dict فيه ok / errors / warnings / used_facts."""
    errors, warnings = [], []
    body = article.get("body_html") or ""
    full = " ".join([article.get("title", ""), plain(body), " ".join(
        a for f in article.get("faq", []) for a in (f.get("q", ""), f.get("a", "")))])
    text = lat(full)
    fact_text = _fact_texts(facts)
    laws, arts = approved_refs(facts)

    # 1. HTML نظيف
    if HTML_BAD.search(body):
        errors.append("المقال فيه HTML ممنوع (script/iframe/style/form).")
    if HTML_HANDLER.search(body):
        errors.append("المقال فيه on-handler في HTML.")
    if "<img" in body.lower():
        errors.append("المقال فيه صور — المقالات من غير صور جوه النص.")

    # 2. الطول
    wc = word_count(body)
    if wc < limits.get("min_words", 850):
        errors.append("المقال قصير: %d كلمة (الحد الأدنى %d)." % (wc, limits.get("min_words", 850)))
    if wc > limits.get("max_words", 1900):
        warnings.append("المقال طويل: %d كلمة." % wc)

    # 3. أرقام المواد
    for m in ARTICLE_RE.finditer(text):
        art_no, bis = m.group(1), bool(m.group(2))
        law = _law_near(text, m.start())
        if law:
            if (law[0], law[1], art_no, bis) not in arts:
                errors.append("المادة %s من قانون %s لسنة %s مش في الوقائع المتحققة." %
                              (art_no, law[0], law[1]))
        else:
            if not any(a[2] == art_no and a[3] == bis for a in arts):
                errors.append("المادة %s مذكورة من غير قانون معروف ومش في الوقائع." % art_no)

    # 4. أرقام القوانين
    for m in LAW_RE.finditer(text):
        if (m.group(1), m.group(2)) not in laws:
            errors.append("قانون %s لسنة %s مش في الوقائع المتحققة." % (m.group(1), m.group(2)))

    # 5. أحكام النقض والدستورية
    for m in CASE_RE.finditer(text):
        errors.append("فيه إشارة لحكم/طعن (رقم %s) ومش في الوقائع المتحققة." % m.group(1))

    # 6. النسب والمبالغ
    for m in PERCENT_RE.finditer(text):
        if m.group(1) not in fact_text:
            errors.append("نسبة %s%% مش في الوقائع المتحققة." % m.group(1))
    for m in MONEY_RE.finditer(text):
        if m.group(1).replace(",", "") not in fact_text.replace(",", ""):
            errors.append("مبلغ %s مش في الوقائع المتحققة." % m.group(1))
    for m in DURATION_RE.finditer(text):
        if m.group(1) not in fact_text:
            errors.append("مدة (%s %s) بأرقام ومش في الوقائع — اكتب المدة بالحروف أو راجعها."
                          % (m.group(1), m.group(2)))

    # 7. الوعود
    for phrase, why in BANNED.items():
        if phrase in text:
            errors.append(why)

    # 8. الشكل
    h2 = len(re.findall(r"<h2\b", body, re.I))
    if h2 < 3:
        errors.append("المقال فيه %d عناوين h2 بس (المطلوب 3 على الأقل)." % h2)
    faq = article.get("faq") or []
    if len(faq) < 3:
        errors.append("أسئلة شائعة أقل من 3.")

    # 9. الوقائع المستخدمة
    used = article.get("used_facts") or []
    known = {f["id"] for f in facts}
    bad = [u for u in used if u not in known]
    if bad:
        errors.append("used_facts فيها IDs مش موجودة: %s" % ", ".join(bad))
    notes = (article.get("notes_for_review") or "").strip()
    if notes:
        warnings.append("ملاحظات من الكاتب: %s" % notes[:300])

    return {"ok": not errors, "errors": errors, "warnings": warnings,
            "words": wc, "used_facts": [u for u in used if u in known]}


def check_video(script, facts, cfg):
    errors, warnings = [], []
    beats = script.get("beats") or []
    if not 4 <= len(beats) <= 12:
        errors.append("عدد مشاهد الريل %d (المطلوب من 4 لـ 12)." % len(beats))
    if beats and beats[0].get("type") != "hook":
        errors.append("أول مشهد لازم يكون hook.")
    fact_text = (_fact_texts(facts) + " "
                 + " ".join(lat("%s %s %s" % (f.get("article", ""), f.get("law_no", ""), f.get("law_year", "")))
                         for f in facts))
    total = 0.0
    for i, b in enumerate(beats, 1):
        sent = b.get("sentence") or ""
        words = len(sent.split())
        if words < 4:
            errors.append("المشهد %d كلامه قصير جدًا." % i)
        if words > 26:
            warnings.append("المشهد %d طويل (%d كلمة) — الصوت هيسرع أو المشهد هيطول." % (i, words))
        dur = round(words / 2.8 + 0.6, 2)
        dur = max(2.5, min(7.0, dur))
        b["duration"] = dur
        total += dur
        card = b.get("card") or {}
        if card.get("icon") and card["icon"] not in ALLOWED_ICONS:
            errors.append("المشهد %d فيه أيقونة مش مسموحة: %s" % (i, card["icon"]))
        tone = (card.get("tone") or "fact").split()
        if tone and tone[0] not in ALLOWED_TONES:
            errors.append("المشهد %d فيه tone مش مسموح: %s" % (i, card.get("tone")))
        card_text = " ".join([str(card.get("title", ""))] + [str(x) for x in (card.get("lines") or [])])
        for num in re.findall(r"[0-9]+", lat(sent) + " " + lat(card_text)):
            if num not in fact_text:
                errors.append("المشهد %d فيه رقم (%s) مش في الوقائع المتحققة." % (i, num))
    max_s = cfg.get("video", {}).get("max_seconds", 80)
    if total > max_s:
        errors.append("مدة الريل %.1f ثانية (الحد %d)." % (total, max_s))
    thumb = script.get("thumb") or {}
    if not thumb.get("title"):
        warnings.append("مفيش عنوان للصورة المصغرة — هيستخدم عنوان المقال.")
    return {"ok": not errors, "errors": errors, "warnings": warnings, "seconds": round(total, 1)}
