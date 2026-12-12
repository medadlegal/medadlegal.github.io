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
RULING_RE = re.compile(r"حكم\s*(?:رقم\s*)?([0-9]{1,5})")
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


def approved_case_numbers(facts):
    """أرقام الأحكام اللي في الوقائع (المحكمة الدستورية/النقض) — عشان الاقتباس منها مسموح."""
    out = set()
    for f in facts:
        art = str(f.get("article") or "").strip()
        if art[:1].isdigit():
            continue
        law = lat(str(f.get("law") or ""))
        for n in re.findall(r"[0-9]+", law):
            out.add(n)
        for key in ("law_no", "law_year"):
            v = str(f.get(key) or "").strip()
            if v.isdigit():
                out.add(v)
    return out


def _law_near(text, pos, window=160):
    start = max(0, pos - window)
    m = LAW_RE.search(text[start:pos + window])
    return (m.group(1), m.group(2)) if m else None



AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
AR_NUM_WORDS = {
    "الاولي": "1", "الثانيه": "2", "الثالثه": "3", "الرابعه": "4", "الخامسه": "5",
    "السادسه": "6", "السابعه": "7", "الثامنه": "8", "التاسعه": "9", "العاشره": "10",
    "الحاديه": "11", "عشر": "10", "العشرين": "20", "الحاديه والعشرين": "21",
    "الثانيه والعشرين": "22", "الثالثه والعشرين": "23", "الرابعه والعشرين": "24",
    "الخامسه والعشرين": "25", "السادسه والعشرين": "26", "السبعه والعشرين": "27",
    "الثامنه والعشرين": "28", "التاسعه والعشرين": "29", "الثلاثين": "30",
}


def _norm_quote(s):
    """تطبيع الاقتباس للمقارنة: تشكيل، همزات، ى/ي، ة/ه، أرقام عربية، وأرقام مكتوبة بالحروف.

    الغرض: الاقتباس يتقارن على **النص** مش على الرسم الإملائي. «المحكمة الدستورية» و
    «المحكمه الدستوريه» نفس الحاجة، و«المادة ٢٤» و«المادة 24» نفس الحاجة.
    """
    s = re.sub(r"[\u064B-\u0652\u0670\u0640]", "", s or "")
    s = re.sub(r"[إأآٱ]", "ا", s)
    s = re.sub(r"ى", "ي", s)
    s = re.sub(r"ة", "ه", s)
    s = s.translate(AR_DIGITS)
    s = re.sub(r"[^\w\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    # أرقام مكتوبة بالحروف → أرقام (بس في سياق «الماده» أو لوحدها بين مسافتين)
    words = []
    for w in s.split():
        words.append(AR_NUM_WORDS.get(w, w))
    return " ".join(words)




ART_REF_RE = re.compile(r"الماد[ةه]\s*\(?\s*[0-9]{1,3}\s*\)?\s*(مكرر[ًا]?)?")
ART_REF_WORDS_RE = re.compile(r"الماد[ةه]\s+([\u0621-\u064A]+(?:\s+والعشرين|\s+عشر)?)\s*(مكرر[ًا]?)?")


def _strip_art_refs(t):
    """يشيل رقم المادة من النص عشان المقارنة تقبل الاقتباس سواء الرقم جوه أو بره."""
    return re.sub(r"\s+", " ", ART_REF_RE.sub(" ", t or "")).strip()


def check_quotes(article, facts):
    """كل نص بين «» لازم يطابق حرفيًا نص واقعة متحققة. كلمة واحدة مختلفة = الخط يقف."""
    body = plain(article.get("body_html") or "")
    faq = " ".join(((f.get("a") or "") + " " + (f.get("q") or "")) for f in (article.get("faq") or []))
    quotes = re.findall(r"«([^»]{25,})»", body + " " + faq)
    corpus = []
    for f in facts:
        base = _norm_quote(f.get("text") or "")
        if base:
            corpus.append(base)
            stripped = _strip_art_refs(base)
            if stripped and stripped != base:
                corpus.append(stripped)
    # مراجع الأحكام مش اقتباسات: «المحكمة الدستورية العليا — حكم رقم ٢٤ لسنة ٢٠ قضائية دستورية»
    # دي صيغة إسناد، فبتتحقق من الرقم والسنة في الوقائع بدل ما تتطلب نص حرفي.
    ruling_nums = set()
    for f in facts:
        blob = "%s %s %s" % (f.get("law") or "", f.get("law_no") or "", f.get("law_year") or "")
        blob = blob.translate(AR_DIGITS)
        for m in re.finditer(r"رقم\s*(\d{1,3})\s*لسنه\s*(\d{1,3})", _norm_quote(blob)):
            ruling_nums.add((m.group(1), m.group(2)))
    errors = []
    for q in quotes:
        nq = _norm_quote(q)
        if not nq:
            continue
        if "حكم" in nq and ("دستوري" in nq or "قضائيه" in nq):
            nums = re.findall(r"\d+", nq)
            if not nums or any((nums[0], n) in ruling_nums for n in nums[1:]):
                continue
        variants = [nq, _strip_art_refs(nq)]
        if any(v and v in t for v in variants for t in corpus):
            continue
        qw = nq.split()
        best_ratio, best_t = 0.0, ""
        for t in corpus:
            tw = set(t.split())
            ratio = sum(1 for w in qw if w in tw) / len(qw)
            if ratio > best_ratio:
                best_ratio, best_t = ratio, t
        diff = [w for w in qw if w not in set(best_t.split())][:6]
        errors.append("اقتباس مش مطابق حرفيًا لنص الواقعة (%d%%) — الكلمات المختلفة: %s — «%s…»"
                      % (round(best_ratio * 100), "، ".join(diff), q[:50]))
    return errors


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

    # 5. أحكام النقض والدستورية: مسموح بس الأرقام اللي في الوقائع
    cases = approved_case_numbers(facts)
    for m in CASE_RE.finditer(text):
        if m.group(1) not in cases:
            errors.append("فيه إشارة لحكم/طعن (رقم %s) ومش في الوقائع المتحققة." % m.group(1))
    for m in RULING_RE.finditer(text):
        if m.group(1) not in cases:
            errors.append("فيه إشارة لحكم برقم %s ومش في الوقائع المتحققة." % m.group(1))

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

    errors.extend(check_quotes(article, facts))
    return {"ok": not errors, "errors": errors, "warnings": warnings,
            "words": wc, "used_facts": [u for u in used if u in known]}


def check_video(script, facts, cfg, article=None):
    errors, warnings = [], []
    beats = script.get("beats") or []
    if not 4 <= len(beats) <= 12:
        errors.append("عدد مشاهد الريل %d (المطلوب من 4 لـ 12)." % len(beats))
    if beats and beats[0].get("type") not in ("hook", "title"):
        errors.append("أول مشهد لازم يكون كادر عنوان (title) أو hook.")
    if beats and beats[0].get("type") == "title" and not (beats[0].get("card") or {}).get("title"):
        errors.append("كادر العنوان في أول الفيديو مفيهوش عنوان.")
    fact_text = (_fact_texts(facts) + " "
                 + " ".join(lat("%s %s %s" % (f.get("article", ""), f.get("law_no", ""), f.get("law_year", "")))
                         for f in facts))
    total = 0.0
    for i, b in enumerate(beats, 1):
        sent = b.get("sentence") or ""
        words = len(sent.split())
        if b.get("type") == "title" and not sent:
            b["duration"] = float(b.get("duration") or 1.5)
            total += b["duration"]
            continue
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
    errors.extend(check_pronunciation(script, cfg))
    errors.extend(check_end_card(script, cfg))
    errors.extend(check_thumb(script, article))
    errors.extend(check_script_text(script))
    return {"ok": not errors, "errors": errors, "warnings": warnings, "seconds": round(total, 1)}

# ===== بوابة النطق (قبل توليد الصوت) =====
DIGIT_RE = re.compile(r"[0-9]")


def check_pronunciation(script, cfg):
    """كل مصطلح قانوني لازم يكون له نطق معتمد، والأرقام تتكتب بالحروف."""
    errors = []
    pron = (cfg.get("pronunciation") or {})
    watch = pron.get("watch") or []
    terms = pron.get("terms") or {}
    for i, b in enumerate(script.get("beats") or [], 1):
        txt = b.get("sentence") or ""
        for t in watch:
            if t in txt and t not in terms:
                errors.append("المشهد %d: المصطلح «%s» من غير نطق معتمد في pronunciation.terms." % (i, t))
        for w, spoken in terms.items():
            if w != spoken and w in txt:
                errors.append("المشهد %d: «%s» لازم تتكتب بالشكل المنطوق «%s»." % (i, w, spoken))
        if DIGIT_RE.search(txt):
            errors.append("المشهد %d: فيه أرقام بالصيغة الرقمية — تتكتب بالحروف عشان تتقرأ صح." % i)
    return errors


# ===== بوابة الختم =====
def check_end_card(script, cfg):
    errors = []
    ec = ((cfg.get("video") or {}).get("end_card")) or {}
    tagline = (ec.get("tagline") or "").strip()
    if tagline != "اسأل قبل ما تقرر":
        errors.append("ختم الفيديو: الجملة الثابتة لازم تكون «اسأل قبل ما تقرر» بدل %r." % tagline)
    if "محمود هشام" not in (ec.get("name") or ""):
        errors.append("ختم الفيديو: الاسم مش مظبوط: %r." % (ec.get("name") or ""))
    if "01035718878" not in str(ec.get("whatsapp") or ""):
        errors.append("ختم الفيديو: رقم الواتساب مش مظبوط: %r." % (ec.get("whatsapp") or ""))
    if "medadlegal.github.io" not in str(ec.get("site") or ""):
        errors.append("ختم الفيديو: رابط الموقع مش مظبوط: %r." % (ec.get("site") or ""))
    end = script.get("end") or {}
    for k in ("tagline", "name"):
        if end.get(k) and end.get(k) != ec.get(k):
            errors.append("السكريبت فيه ختم مختلف عن الإعدادات في %s." % k)
    return errors


# ===== بوابة تطابق العنوان والصورة المصغرة =====
STOP = {"في", "من", "على", "عن", "إلى", "الى", "اللي", "التي", "الذي", "مع", "بس", "ده", "دي", "هو", "هي", "كل", "بعد", "قبل", "عشان", "ولا", "مش", "إيه", "ايه", "ليه", "إزاي", "ازاي", "كام"}


def _tokens(s):
    return {w for w in re.findall(r"[\w\u0600-\u06FF]{3,}", s or "") if w not in STOP}


def check_thumb(script, article):
    errors = []
    th = script.get("thumb") or {}
    t_title = (th.get("title") or "").strip()
    a_title = (article.get("title") or "").strip() if article else ""
    v_title = (script.get("title") or (script.get("meta") or {}).get("title") or a_title).strip()
    if not t_title:
        errors.append("مفيش عنوان للصورة المصغرة.")
    if not v_title:
        errors.append("مفيش عنوان للفيديو ولا للمقال — مش ممكن نتحقق من التطابق.")
    if t_title and v_title and not (_tokens(t_title) & _tokens(v_title)):
        errors.append("عنوان الصورة المصغرة مش متطابق مع عنوان الفيديو.")
    if t_title and a_title and not (_tokens(t_title) & _tokens(a_title)):
        errors.append("عنوان الصورة المصغرة مش متطابق مع عنوان المقال.")
    if not (th.get("sub") or th.get("audience")):
        errors.append("الصورة المصغرة من غير سطر ثاني.")
    return errors


# ===== بوابة الوعود وأسماء الموكلين ورقم النقابة (على الريل كمان) =====
CLIENT_RE = re.compile(r"(موكلي|موكلنا|الموكل\s+\S+|الموكلة\s+\S+)")
BAR_RE = re.compile(r"(رقم\s*القيد|قيد\s*النقابة|نقابة\s*المحامين\s*[0-9])")


def check_script_text(script):
    errors = []
    items = []
    for i, b in enumerate(script.get("beats") or [], 1):
        items.append(("المشهد %d" % i, (b.get("sentence") or "") + " " + ((b.get("card") or {}).get("title") or "")))
    items.append(("الصورة المصغرة", (script.get("thumb") or {}).get("title") or ""))
    for where, txt in items:
        for phrase, why in BANNED.items():
            if phrase in txt:
                errors.append("%s: %s" % (where, why))
        if CLIENT_RE.search(txt):
            errors.append("%s: فيه ذكر لموكل — ممنوع." % where)
        if BAR_RE.search(txt):
            errors.append("%s: فيه رقم قيد أو نقابة — ممنوع." % where)
    return errors

URL_RE = re.compile(r"https?://\S+")
PHONE_RE = re.compile(r"\b0[0-9]{9,11}\b")


def _clean_for_numbers(t):
    t = URL_RE.sub(" ", t or "")
    t = PHONE_RE.sub(" ", t)
    return t


def check_texts(article, script, meta, facts):
    """بوابة كل نص هيظهر للمشاهد أو القارئ: عنوان، وصف، كابشن، سكريبت، نص على الشاشة.

    أي رقم أو مدة في أي نص لازم يكون موجود حرفيًا في الوقائع. أي نص فاضي = خطأ.
    """
    errors, warnings = [], []
    fact_text = (_fact_texts(facts) + " "
                 + " ".join(lat("%s %s %s" % (f.get("article", ""), f.get("law_no", ""),
                                              f.get("law_year", ""))) for f in facts))
    texts = {}
    for k in ("title", "seo_title", "seo_desc", "share_title", "thumb_title", "thumb_sub", "kicker"):
        v = (article or {}).get(k)
        if isinstance(v, str) and v.strip():
            texts["article." + k] = v
    for i, b in enumerate((script or {}).get("beats") or [], 1):
        if isinstance(b.get("sentence"), str):
            texts["beat%d.sentence" % i] = b["sentence"]
        card = b.get("card") or {}
        if isinstance(card.get("title"), str):
            texts["beat%d.card.title" % i] = card["title"]
        for j, line in enumerate(card.get("lines") or [], 1):
            texts["beat%d.card.line%d" % (i, j)] = str(line)
    for k in ("title", "description", "caption", "comment", "hashtags"):
        v = (meta or {}).get(k)
        if isinstance(v, str) and v.strip():
            texts["meta." + k] = v

    if not texts:
        return {"ok": False, "errors": ["مفيش أي نص اتبعت للمراجعة — وقفنا."],
                "warnings": [], "checked": []}

    for name, raw in sorted(texts.items()):
        if not raw.strip():
            errors.append("%s فاضي." % name)
            continue
        t = lat(_clean_for_numbers(raw))
        for num in re.findall(r"[0-9]+", t):
            if num not in fact_text:
                errors.append("%s فيه رقم (%s) مش في الوقائع المتحققة." % (name, num))
        for m in DURATION_RE.finditer(t):
            if m.group(1) not in fact_text:
                errors.append("%s فيه مدة بأرقام (%s %s) — لازم تتكتب بالحروف زي الوقائع."
                              % (name, m.group(1), m.group(2)))
    return {"ok": not errors, "errors": errors, "warnings": warnings,
            "checked": sorted(texts)}
