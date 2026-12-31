#!/usr/bin/env python3
"""خط إنتاج مِداد اليومي: برومبت ورا برومبت، وبوابات تحقق في النص، ونشر وسجل.

المراحل:
  1) اختيار الموضوع      prompts/01-topic.md
  2) كتابة المقال         prompts/02-article.md
  3) المراجعة             prompts/03-review.md  +  gates.check_article
  4) النشر على الموقع     publish.py (صفحة + صورة + كارت + sitemap + CHANGES)
  5) سكريبت الريل         prompts/04-video-script.md  +  gates.check_video
  6) التعليق والرندر      video.py (Charon TTS + قالب _video)
  7) بيانات يوتيوب        prompts/05-metadata.md
  8) الرفع                youtube.py
  9) تقرير                _auto/runs/<date>.md + ملخص التشغيل

أمثلة:
  python3 _auto/pipeline.py                     # تشغيل كامل
  python3 _auto/pipeline.py --no-upload         # من غير رفع على يوتيوب
  python3 _auto/pipeline.py --offline _auto/fixtures/first-article.json   # تجربة من غير موديل
"""
import argparse
import datetime
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import gates  # noqa: E402
import killswitch  # noqa: E402
import quota  # noqa: E402
import dedup  # noqa: E402
import videocheck  # noqa: E402
import llm  # noqa: E402
import publish  # noqa: E402
import video  # noqa: E402


def load_cfg():
    return json.load(open(os.path.join(HERE, "config.json"), encoding="utf-8"))


def load_facts():
    """الوقائع القابلة للاستخدام بس: أي واقعة عليها usable=false متدخلش الخط أصلًا."""
    data = json.load(open(os.path.join(HERE, "facts.json"), encoding="utf-8"))["facts"]
    return [f for f in data if f.get("usable") is not False]


def prompt(name):
    return open(os.path.join(HERE, "prompts", name), encoding="utf-8").read()


def fill(tpl, **kw):
    for k, v in kw.items():
        tpl = tpl.replace("{{%s}}" % k, v)
    left = re.findall(r"\{\{[A-Z_]+\}\}", tpl)
    if left:
        raise SystemExit("متغيرات مش متعوضة في البرومبت: %s" % sorted(set(left)))
    return tpl


def is_ruling(fact):
    """واقعة حكم محكمة (مش مادة قانون): رقم المادة مش رقم."""
    art = str(fact.get("article") or "").strip()
    return not art[:1].isdigit()


def facts_block(facts):
    out = []
    for f in facts:
        if is_ruling(f):
            out.append(
                "- id: %s\n  الحكم: %s\n  الجزء: %s\n  الموضوع: %s\n  النص الحرفي: «%s»\n  المصدر: %s"
                % (f["id"], f["law"], f["article"], f.get("topic", ""), f["text"], f["source_url"]))
        else:
            out.append(
                "- id: %s\n  القانون: %s\n  المادة: %s\n  الموضوع: %s\n  النص الحرفي: «%s»\n  المصدر: %s"
                % (f["id"], f["law"], f["article"], f.get("topic", ""), f["text"], f["source_url"]))
    return "\n".join(out) if out else "(مفيش وقائع متحققة في المجال ده — ممنوع أي رقم في المقال)"


def existing_articles():
    out = []
    base = os.path.join(ROOT, "articles")
    for slug in sorted(os.listdir(base)):
        p = os.path.join(base, slug, "index.html")
        if not os.path.isfile(p):
            continue
        html = open(p, encoding="utf-8").read()
        m = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
        title = re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else slug
        out.append("- %s — %s" % (slug, title))
    return "\n".join(out)


def topic_for_area(cfg, area):
    return [t for t in cfg["topics"] if t.get("area") == area] or cfg["topics"]


PUBLISHED = os.path.join(HERE, "published.json")


def recently_published(days=30):
    """slugs اللي اتنشرت في آخر N يوم — ممنوع تتكرر."""
    try:
        data = json.load(open(PUBLISHED, encoding="utf-8"))
    except Exception:
        return set()
    cutoff = datetime.date.today() - datetime.timedelta(days=days)
    out = set()
    for t in data.get("topics") or []:
        d = (t.get("date") or "").strip()
        if not d:
            continue
        try:
            when = datetime.date.fromisoformat(d)
        except ValueError:
            continue
        if when >= cutoff:
            out.add(t.get("slug") or "")
    return {x for x in out if x}


def record_published(slug, url, day=None):
    day = day or datetime.date.today().isoformat()
    try:
        data = json.load(open(PUBLISHED, encoding="utf-8"))
    except Exception:
        data = {"topics": []}
    data["topics"] = [t for t in (data.get("topics") or []) if t.get("slug") != slug]
    data["topics"].append({"slug": slug, "date": day, "url": url})
    json.dump(data, open(PUBLISHED, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def areas_with_facts(facts):
    """المجالات اللي عندنا فيها وقائع موثقة — ممنوع نبني موضوع على وقائع مجال تاني."""
    return {f.get("area") for f in facts if f.get("area")}


def stage_topic_legacy(cfg, facts):
    """الاختيار القديم من قائمة topics في config.json — بيشتغل بس لو الاكتشاف متعطّل."""
    pending = [t for t in cfg["topics"]
               if not os.path.exists(os.path.join(ROOT, "articles", t["slug"], "index.html"))]
    if not pending:
        raise SystemExit("كل المواضيع في القائمة اتكتبت — ضيف مواضيع جديدة في config.json")
    covered = areas_with_facts(facts)
    topics = [t for t in pending if t.get("area") in covered]
    recent = recently_published(30)
    if recent:
        topics = [t for t in topics if t["slug"] not in recent]
    kept = []
    for t in topics:
        text = t.get("title_ar") or t.get("angle") or t["slug"].replace("-", " ")
        dup, why = dedup.covered(text)
        if dup:
            print("[منع التكرار] %s اتشال: %s" % (t["slug"], why))
            continue
        kept.append(t)
    topics = kept
    if not topics:
        raise SystemExit(
            "كل المواضيع المتاحة في المجالات المغطاة اتنشرت في آخر ٣٠ يوم — مفيش تكرار. "
            "ضيف مواضيع جديدة في config.json أو وقائع لمجال تاني."
        )
    if not topics:
        raise SystemExit(
            "مفيش موضوع متاح في مجال عنده وقائع موثقة. المجالات المغطاة: %s — ضيف وقائع أو مواضيع فيها."
            % ", ".join(sorted(covered))
        )
    p = fill(prompt("01-topic.md"),
             TOPICS="\n".join("- %s | %s | %s" % (t["slug"], t["area"], t["angle"]) for t in topics),
             EXISTING=existing_articles())
    chosen = llm.generate_json(p, cfg["models"]["text"], temperature=0.4)
    slug = (chosen.get("slug") or "").strip()
    if not slug:
        raise SystemExit("الموديل مرجّعش موضوع — وقفنا.")
    topic = next((t for t in topics if t["slug"] == slug), None)
    if not topic:
        raise SystemExit("الموديل اختار موضوع مش في القائمة: %s" % slug)
    topic = dict(topic)
    topic["angle"] = chosen.get("angle") or topic["angle"]
    return topic


def _facts_for_topic(topic, facts):
    """وقائع الموضوع: بالـ IDs اللي الاكتشاف اختارها، وإلا بمجال الموضوع."""
    ids = set(topic.get("facts_ids") or [])
    if ids:
        picked = [f for f in facts if f["id"] in ids]
        if picked:
            return picked
    return [f for f in facts if f.get("area") == topic.get("area")]


def topic_from_file(path):
    """موضوع مختار من مرحلة الموافقة (topic_decisions) أو من ملف يدوي."""
    data = json.load(open(path, encoding="utf-8"))
    topic = data.get("topic") or data
    if not isinstance(topic, dict) or not topic.get("slug"):
        raise SystemExit("ملف الموضوع مش فيه slug: %s" % path)
    topic.setdefault("angle", topic.get("title_ar") or topic["slug"])
    return topic


def stage_topic(cfg, facts, today=None):
    """الاختيار الجديد: مرحلة «اكتشاف الموضوع».

    بيرجع (topic, discovery_result, تقرير نصي). لو مفيش موضوع بوقائع موثقة،
    topic بيبقى None والتقرير بيقول السبب — ومفيش نشر.
    """
    import discovery
    import discovery.report as discovery_report

    topic, result = discovery.discover(cfg, facts, today=today)
    return topic, result, discovery_report.section(result)


def _script_rules():
    """قواعد برومبت السكريبت من غير بلوك المقال (لأن المقال بيتكتب في نفس النداء)."""
    s = prompt("04-video-script.md")
    i = s.find("## المقال اللي الريل مبني عليه")
    j = s.find("## الوقائع المتحققة")
    if i != -1 and j != -1 and j > i:
        s = s[:i] + s[j:]
    return s


def stage_article_and_script(cfg, topic, facts):
    """نداء واحد بيكتب المقال والسكريبت مع بعض — بيوفّر طلب كامل من حصة اليوم."""
    area_facts = _facts_for_topic(topic, facts)
    if not area_facts:
        raise SystemExit(
            "مفيش وقائع موثقة للموضوع %r (ولا للمجال %r) — ممنوع نستخدم وقائع مجال تاني."
            % (topic.get("title_ar") or topic.get("slug"), topic.get("area"))
        )
    fb = facts_block(area_facts)
    art_p = fill(prompt("02-article.md"), TOPIC="%s — %s" % (topic["slug"], topic["angle"]), FACTS=fb)
    script_p = _script_rules().replace("{{FACTS}}", fb)
    p = (
        art_p
        + "\n\n---\n\n"
        + script_p
        + "\n\n## الرد المطلوب\n"
        + "ارجع JSON واحد فيه المقال والسكريبت مع بعض، بالشكل ده بالحرف:\n"
        + '{"article": { ...نفس شكل رد برومبت المقال بالحرف... }, '
        + '"script": { ...نفس شكل رد برومبت السكريبت بالحرف... }}\n'
        + "السكريبت يكون لنفس المقال اللي كتبته فوق، وبنفس الـ slug.\n"
        + "مفيش أي كلام بره الـ JSON.\n"
    )
    out = llm.generate_json(p, cfg["models"]["text"], cfg["article"].get("temperature", 0.75))
    art = out.get("article") or {}
    script = out.get("script") or {}
    if not art.get("body_html") or not (script.get("beats") or []):
        raise SystemExit("الرد المدمج ناقص (article/script) — شغّل بالمسار القديم --legacy.")
    art.setdefault("slug", topic["slug"])
    script.setdefault("slug", art.get("slug") or topic["slug"])
    return art, script, area_facts


def stage_article(cfg, topic, facts):
    area_facts = _facts_for_topic(topic, facts)
    if not area_facts:
        raise SystemExit(
            "مفيش وقائع موثقة للموضوع %r (ولا للمجال %r) — ممنوع نستخدم وقائع مجال تاني."
            % (topic.get("title_ar") or topic.get("slug"), topic.get("area"))
        )
    p = fill(prompt("02-article.md"),
             TOPIC="%s — %s" % (topic["slug"], topic["angle"]),
             FACTS=facts_block(area_facts))
    art = llm.generate_json(p, cfg["models"]["text"], cfg["article"].get("temperature", 0.75))
    art.setdefault("slug", topic["slug"])
    return art, area_facts


def _texts_for_polish(art, script, meta):
    out = []
    for k in ("title", "seo_title", "seo_desc", "share_title", "thumb_title", "thumb_sub"):
        v = (art or {}).get(k)
        if isinstance(v, str) and v.strip():
            out.append("[%s] %s" % (k, v))
    for i, b in enumerate((script or {}).get("beats") or [], 1):
        if b.get("sentence"):
            out.append("[مشهد %d] %s" % (i, b["sentence"]))
        card = b.get("card") or {}
        if card.get("title"):
            out.append("[كارت %d عنوان] %s" % (i, card["title"]))
        for line in (card.get("lines") or []):
            out.append("[كارت %d سطر] %s" % (i, line))
    for k in ("title", "description", "caption"):
        v = (meta or {}).get(k)
        if isinstance(v, str) and v.strip():
            out.append("[%s] %s" % (k, v))
    return "\n".join(out)


def _review_model(cfg):
    """موديل المراجعة القانونية لازم يكون مختلف عن موديل الكتابة."""
    writer = (cfg.get("models") or {}).get("text") or ""
    forced = (cfg.get("models") or {}).get("review")
    if forced:
        return forced
    return "gemini-3.8-flash" if "3.5" in writer else "gemini-3.5-flash"


def _content_for_review(art, script):
    parts = ["العنوان: %s" % (art.get("title") or ""), "", art.get("body_html") or ""]
    for i, b in enumerate((script or {}).get("beats") or [], 1):
        parts.append("مشهد %d: %s" % (i, b.get("sentence") or ""))
        card = b.get("card") or {}
        if card.get("title"):
            parts.append("  كارت: %s" % card["title"])
        for line in (card.get("lines") or []):
            parts.append("  - %s" % line)
    return "\n".join(parts)


def stage_legal_review(cfg, art, script, facts):
    """مراجعة قانونية بموديل تاني. أي خطأ أو أي تعطل = وقف، مش تعدية."""
    model = _review_model(cfg)
    p = fill(prompt("09-legal-review.md"), FACTS=facts_block(facts),
             CONTENT=_content_for_review(art, script))
    try:
        out = llm.generate_json(p, model, temperature=0.1)
    except SystemExit:
        raise
    except Exception as e:
        raise SystemExit("المراجعة القانونية التانية اتعطلت (%s) — وقفنا من غير نشر." % e)
    issues = [str(x) for x in (out.get("issues") or []) if str(x).strip()]
    if out.get("ok") is not True or issues:
        raise SystemExit("المراجعة القانونية التانية رفضت النشر:\n  - " + "\n  - ".join(issues[:10]))
    print("[6/8] المراجعة القانونية التانية نجحت (موديل %s)" % model)
    return True


def stage_polish(cfg, art, script, meta=None):
    """مراجعة الصياغة العربية لكل نص. أي مشكلة أو أي تعطل = وقف، مش تعدية."""
    texts = _texts_for_polish(art, script, meta)
    if not texts.strip():
        raise SystemExit("مفيش نصوص لمراجعة الصياغة — وقفنا.")
    p = fill(prompt("08-polish.md"), TEXTS=texts)
    try:
        out = llm.generate_json(p, cfg["models"]["text"], temperature=0.1)
    except SystemExit:
        raise
    except Exception as e:
        raise SystemExit("خطوة مراجعة الصياغة اتعطلت (%s) — وقفنا من غير نشر." % e)
    issues = [str(x) for x in (out.get("issues") or []) if str(x).strip()]
    if out.get("ok") is not True or issues:
        raise SystemExit("مراجعة الصياغة رفضت النشر:\n  - " + "\n  - ".join(issues[:10]))
    return True


def stage_review(cfg, art, facts):
    p = fill(prompt("03-review.md"), FACTS=facts_block(facts),
             ARTICLE=json.dumps(art, ensure_ascii=False, indent=1))
    rev = llm.generate_json(p, cfg["models"]["text"], temperature=0.2)
    if rev.get("verdict") == "fix" and isinstance(rev.get("fixed_article"), dict):
        fixed = rev["fixed_article"]
        fixed.setdefault("slug", art["slug"])
        return fixed, rev.get("issues") or []
    return art, rev.get("issues") or []


def stage_repair(cfg, art, facts, errors, topic=None):
    """محاولة تصليح واحدة بعد رسوب بوابة المقال.

    الموديل بياخد كل وقائع المجال مش اللي استخدمها بس — من غيره بيتحاسب على اختياره
    من غير ما يشوف البدائل، فيخترع مواد. (حادثة ١٢ ديسمبر.)
    """
    area = (topic or {}).get("area") or art.get("area")
    pool = [f for f in facts if (f.get("area") or "") == area] or facts
    p = fill(prompt("06-repair.md"), FACTS=facts_block(pool),
             ERRORS="\n".join("- %s" % e for e in errors),
             ARTICLE=json.dumps(art, ensure_ascii=False, indent=1)[:20000])
    out = llm.generate_json(p, cfg["models"]["text"], temperature=0.2)
    fixed = out.get("article") or art
    fixed.setdefault("slug", art["slug"])
    return fixed, out.get("what_changed") or "", pool


def stage_video(cfg, art, facts):
    p = fill(prompt("04-video-script.md"), FACTS=facts_block(facts),
             ARTICLE=json.dumps(art, ensure_ascii=False, indent=1)[:12000])
    return llm.generate_json(p, cfg["models"]["text"], temperature=0.7)


def _numbers_text(facts):
    """نفس نص الأرقام اللي بوابة الريل بتقارن بيه."""
    return (gates._fact_texts(facts) + " "
            + " ".join(gates.lat("%s %s %s" % (f.get("article", ""), f.get("law_no", ""), f.get("law_year", "")))
                       for f in facts))


def _scene_bad_numbers(script, facts):
    """[(رقم المشهد, [أرقام مش موثقة])] — نفس قاعدة بوابة الريل بالحرف."""
    ft = _numbers_text(facts)
    out = []
    for i, b in enumerate(script.get("beats") or [], 1):
        card = b.get("card") or {}
        card_text = " ".join([str(card.get("title", ""))] + [str(x) for x in (card.get("lines") or [])])
        nums = [n for n in re.findall(r"[0-9]+", gates.lat(b.get("sentence") or "") + " " + gates.lat(card_text))
                if n not in ft]
        if nums:
            out.append((i, nums))
    return out


def stage_script_repair(cfg, art, script, facts, bad, attempt=1):
    """إعادة كتابة المشاهد اللي فيها أرقام مش موثقة — من غير ما نلمس باقي السكريبت."""
    scenes = "\n".join("- المشهد %d: الأرقام %s" % (i, ", ".join(nums)) for i, nums in bad)
    p = fill(prompt("11-script-repair.md"), FACTS=facts_block(facts), SCENES=scenes,
             SCRIPT=json.dumps({k: script.get(k) for k in ("beats", "thumb")},
                               ensure_ascii=False, indent=1)[:14000])
    out = llm.generate_json(p, cfg["models"]["text"], temperature=0.2 if attempt > 1 else 0.4)
    beats = out.get("beats") or []
    if isinstance(beats, list) and len(beats) == len(script.get("beats") or []):
        fixed = dict(script)
        fixed["beats"] = beats
        return fixed, out.get("what_changed") or ""
    alt = out.get("script") or {}
    if alt.get("beats"):
        alt.setdefault("thumb", script.get("thumb"))
        return alt, out.get("what_changed") or ""
    return script, "التصليح رجّع شكل مش صالح — سيبناه زي ما هو"


def _drop_or_strip_bad_scenes(script, facts):
    """آخر حل: نشيل المشاهد اللي فيها أرقام مش موثقة، ولو مش ممكن ننضّف الأرقام نفسها."""
    bad = {i for i, _ in _scene_bad_numbers(script, facts)}
    beats = list(script.get("beats") or [])
    keep = [b for i, b in enumerate(beats, 1) if i not in bad]
    if bad and len(keep) >= 4 and keep[0].get("type") in ("hook", "title"):
        fixed = dict(script)
        fixed["beats"] = keep
        return fixed, sorted(bad)
    ft = _numbers_text(facts)

    def clean(text):
        return re.sub(r"[0-9\u0660-\u0669]+",
                      lambda m: m.group(0) if gates.lat(m.group(0)) in ft else "", str(text))

    for b in beats:
        if b.get("sentence"):
            b["sentence"] = clean(b["sentence"])
        card = b.get("card") or {}
        if card.get("title"):
            card["title"] = clean(card["title"])
        if card.get("lines"):
            card["lines"] = [clean(x) for x in card["lines"]]
    return script, []


def stage_metadata(cfg, art, script):
    p = fill(prompt("05-metadata.md"),
             VIDEO=json.dumps({k: script.get(k) for k in ("beats", "thumb")}, ensure_ascii=False)[:8000],
             ARTICLE=json.dumps({k: art.get(k) for k in ("title", "seo_desc", "kicker")},
                                ensure_ascii=False))
    return llm.generate_json(p, cfg["models"]["text"], temperature=0.6)


def _draft_section(art):
    """المقال كامل جوه تقرير الـdry-run: مسودة للمراجعة، مش نشر."""
    lines = ["", "## المسودة الكاملة", "- العنوان: %s" % (art.get("title") or ""),
             "- السلاج: %s" % (art.get("slug") or ""), ""]
    lines.append(art.get("body_html") or "")
    faq = art.get("faq") or []
    if faq:
        lines.append("")
        lines.append("## الأسئلة الشائعة")
        for q in faq:
            if isinstance(q, dict):
                lines.append("### %s" % (q.get("q") or q.get("question") or ""))
                lines.append(str(q.get("a") or q.get("answer") or ""))
    return "\n".join(lines) + "\n"


def report(today, cfg, art, facts_used, gate_article, gate_video, video_out, yt, extra=""):
    lines = []
    lines.append("# تشغيل %s" % today)
    lines.append("")
    lines.append("## المقال")
    lines.append("- العنوان: %s" % art["title"])
    lines.append("- الرابط: %s/articles/%s/" % (cfg["site"]["base_url"], art["slug"]))
    lines.append("- عدد الكلمات: %s" % gate_article.get("words", "?"))
    lines.append("- الوقائع المستخدمة: %s" % (", ".join(f["id"] for f in facts_used) or "مفيش"))
    lines.append("- بوابة التحقق: %s" % ("نجحت" if gate_article["ok"] else "فشلت"))
    if gate_article["warnings"]:
        lines.append("- ملاحظات: " + " / ".join(gate_article["warnings"]))
    if video_out:
        lines.append("")
        lines.append("## الريل")
        lines.append("- المدة: %.1f ثانية" % video_out["duration"])
        lines.append("- الملف: %s" % os.path.relpath(video_out["mp4"], ROOT))
        lines.append("- بوابة التحقق: %s" % ("نجحت" if gate_video["ok"] else "فشلت"))
    if yt:
        lines.append("")
        lines.append("## يوتيوب")
        lines.append("- الرابط: %s" % yt.get("url"))
        lines.append("- معاد النشر: %s" % (yt.get("publish_local") or "فورًا"))
        lines.append("- الصورة المصغرة: %s" % yt.get("thumb", "?"))
        lines.append("- التعليق: %s" % yt.get("comment", "?"))
        lines.append("- ملاحظة: تثبيت التعليق يدوي من تطبيق يوتيوب (الـ API مش بيسمح بالتثبيت).")
    if extra:
        lines.append("")
        lines.append(extra)
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", help="ملف فيه article + script + metadata جاهزين (تجربة)")
    ap.add_argument("--no-video", action="store_true")
    ap.add_argument("--no-upload", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="كل حاجة ما عدا الكتابة على الموقع")
    ap.add_argument("--legacy", action="store_true",
                    help="المسار القديم: نداء منفصل لكل مرحلة (4-5 طلبات)")
    ap.add_argument("--no-audio", action="store_true",
                    help="يولّد ويحكم ويسجّل طلب التعليق الصوتي وينتظر WAVs — من غير TTS ولا رندر")
    ap.add_argument("--topic-file", help="موضوع مختار من مرحلة الموافقة (JSON فيه topic أو الحقول)")
    ap.add_argument("--no-discovery", action="store_true",
                    help="تخطي الاكتشاف واستخدام القائمة القديمة في config.json")
    args = ap.parse_args()

    killswitch.guard("بداية التشغيل")
    cfg = load_cfg()
    facts = load_facts()
    today = datetime.date.today().isoformat()
    discovery_section = ""

    # بوابة الحصة: منبدأش شغل مش هنقدر نكمله
    MARGIN = 2
    need_article = 4 + MARGIN   # موضوع + مقال/سكريبت + صياغة + مراجعة قانونية
    need_full = 5 + MARGIN      # + الميتاداتا
    left = quota.remaining()
    print("[quota] %s" % quota.summary())
    if left < need_article:
        raise SystemExit(
            "مؤجل — حصة: متبقي %d طلب والناقص %d لتشغيلة مقال بس. مفيش بداية النهاردة."
            % (left, need_article)
        )
    defer_video = False
    if left < need_full:
        defer_video = True
        print("[quota] الفيديو والرفع اتأجلوا لبكرة — حصة (متبقي %d، المطلوب %d)." % (left, need_full))

    if args.offline:
        fx = json.load(open(args.offline, encoding="utf-8"))
        art, script, meta = fx["article"], fx["script"], fx.get("metadata") or {}
        used_ids = set(art.get("used_facts") or [])
        facts = [f for f in facts if f["id"] in used_ids] or facts
        print("[offline] بنستخدم محتوى جاهز من %s" % args.offline)
    else:
        if args.topic_file:
            topic = topic_from_file(args.topic_file)
            print("[1/8] الموضوع (مختار في مرحلة الموافقة): %s" % topic["slug"])
            if topic.get("chosen_by"):
                discovery_section = "## اكتشاف الموضوع\n- الموضوع المختار: %s\n- اختاره: %s" % (
                    topic.get("title_ar") or topic["slug"], topic["chosen_by"])
        elif (cfg.get("discovery") or {}).get("enabled") and not args.no_discovery:
            topic, dres, discovery_section = stage_topic(cfg, facts, today=today)
            if not topic:
                print("[1/8] مفيش موضوع بوقائع موثقة — مفيش نشر النهاردة.")
                print(discovery_section)
                body = ("# تشغيل %s\n\n## مفيش نشر النهاردة\n- السبب: %s\n\n%s\n"
                        % (today, dres.reason or "غير معروف", discovery_section))
                if not args.dry_run:
                    log = publish.write_run_log(today, body)
                    print("سجل التشغيل: %s" % os.path.relpath(log, ROOT))
                summary = os.environ.get("GITHUB_STEP_SUMMARY")
                if summary:
                    with open(summary, "a", encoding="utf-8") as f:
                        f.write(body)
                raise SystemExit("مفيش نشر النهاردة: %s" % (dres.reason or "مفيش موضوع"))
            print("[1/8] الموضوع: %s" % topic["slug"])
        else:
            topic = stage_topic_legacy(cfg, facts)
            print("[1/8] الموضوع (القائمة القديمة): %s" % topic["slug"])
        if getattr(args, "legacy", False):
            art, facts = stage_article(cfg, topic, facts)
            print("[2/8] المقال اتكتب: %s" % art.get("title"))
            art, issues = stage_review(cfg, art, facts)
            print("[3/8] المراجعة: %d ملاحظة" % len(issues))
            script = stage_video(cfg, art, facts)
            print("[4/8] سكريبت الريل: %d مشهد" % len(script.get("beats") or []))
        else:
            art, script, facts = stage_article_and_script(cfg, topic, facts)
            print("[2/8] المقال والسكريبت في نداء واحد: %s (%d مشهد)"
                  % (art.get("title"), len(script.get("beats") or [])))
            art, issues = stage_review(cfg, art, facts)
            print("[3/8] المراجعة: %d ملاحظة" % len(issues))

    if not publish.slugify_ok(art.get("slug")):
        raise SystemExit("slug مش صالح: %r" % art.get("slug"))

    # بوابة المقال
    ga = gates.check_article(art, facts, cfg["article"])
    for e in ga["errors"]:
        print("  ✗ %s" % e)
    for w in ga["warnings"]:
        print("  ! %s" % w)
    if not ga["ok"]:
        print("  محاولة تصليح واحدة بكل وقائع المجال…")
        art, repair_note, pool = stage_repair(cfg, art, facts, ga["errors"], topic)
        print("  التصليح: %s" % (repair_note or "—"))
        ga = gates.check_article(art, facts, cfg["article"])
        for e in ga["errors"]:
            print("  ✗ %s" % e)
        if not ga["ok"]:
            raise SystemExit("المقال اتوقف عند بوابة التحقق — مفيش نشر. (%d مشكلة)" % len(ga["errors"]))
    print("[5/8] بوابة المقال نجحت (%d كلمة)" % ga["words"])

    used = [f for f in facts if f["id"] in set(ga["used_facts"])]

    # بوابة الريل
    gv = gates.check_video(script, facts, cfg, art)
    for e in gv["errors"]:
        print("  ✗ %s" % e)
    if not gv["ok"]:
        def _nums(gs):
            return [e for e in gs["errors"] if "مش في الوقائع" in e], \
                   [e for e in gs["errors"] if "مش في الوقائع" not in e]
        num_err, other_err = _nums(gv)
        # أرقام مش موثقة وبس: تصليح المشاهد نفسها، مش وقف الخط
        if num_err and not other_err:
            for attempt in (1, 2):
                bad = _scene_bad_numbers(script, facts)
                print("  محاولة تصليح للسكريبت (%d): %d مشهد بأرقام مش موثقة…" % (attempt, len(bad)))
                script, note = stage_script_repair(cfg, art, script, facts, bad, attempt=attempt)
                print("  التصليح: %s" % (note or "—"))
                gv = gates.check_video(script, facts, cfg, art)
                for e in gv["errors"]:
                    print("  ✗ %s" % e)
                num_err, other_err = _nums(gv)
                if gv["ok"] or other_err:
                    break
            if not gv["ok"] and num_err and not other_err:
                script, dropped = _drop_or_strip_bad_scenes(script, facts)
                if dropped:
                    print("  شيلنا %d مشهد فيه أرقام مش موثقة: %s" % (len(dropped), dropped))
                else:
                    print("  شيلنا الأرقام المش موثقة من نص المشاهد.")
                gv = gates.check_video(script, facts, cfg, art)
                for e in gv["errors"]:
                    print("  ✗ %s" % e)
        if not gv["ok"]:
            raise SystemExit("الريل اتوقف عند بوابة التحقق — المقال كمان مش هينشر. (%d مشكلة)"
                             % len(gv["errors"]))
    print("[6/8] بوابة الريل نجحت (%.1f ثانية)" % gv["seconds"])

    # بوابة كل النصوص
    gt = gates.check_texts(art, script, None, facts)
    for e in gt["errors"]:
        print("  ✗ %s" % e)
    if not gt["ok"]:
        raise SystemExit("بوابة النصوص اتوقفت — مفيش نشر. (%d مشكلة)" % len(gt["errors"]))
    print("[6/8] بوابة النصوص نجحت (%d نص)" % len(gt["checked"]))

    # مراجعة الصياغة
    stage_polish(cfg, art, script, None)
    print("[6/8] مراجعة الصياغة نجحت")

    # المراجعة القانونية التانية بموديل مختلف
    stage_legal_review(cfg, art, script, facts)

    if args.no_audio:
        req_dir = os.path.join(ROOT, "_video", "content", "auto", today)
        os.makedirs(req_dir, exist_ok=True)
        lines = [video.spoken(b.get("sentence", "")) for b in (script.get("beats") or [])]
        req = {"date": today, "slug": art.get("slug"), "title": art.get("title"),
               "lines": [{"n": i + 1, "text": t} for i, t in enumerate(lines) if t]}
        json.dump(req, open(os.path.join(req_dir, "narration-request.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        json.dump({"article": art, "script": script, "gate": ga, "gate_video": gv},
                  open(os.path.join(req_dir, "content.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        print("[no-audio] طلب تعليق صوتي: %d سطر. مفيش TTS ولا رندر في التشغيل ده." % len(req["lines"]))
        for l in req["lines"]:
            print("  %d. %s" % (l["n"], l["text"]))
        print("[no-audio] الملف: %s" % os.path.relpath(os.path.join(req_dir, "narration-request.json"), ROOT))
        print("[quota] %s" % quota.summary())
        return 0

    if args.dry_run:
        # --dry-run: مفيش كتابة على الموقع ولا رفع. بنحفظ تقرير التشغيلة + المسودة
        # كاملة في _auto/runs/<date>.md عشان تتراجع قبل أي نشر.
        body = report(today, cfg, art, used, ga, gv, None, None, extra=discovery_section)
        body += _draft_section(art)
        log = publish.write_run_log(today, body)
        print("\n" + body)
        print("[dry-run] مش هنكتب على الموقع ولا نرفع حاجة. المسودة: %s" % os.path.relpath(log, ROOT))
        print("[quota] %s" % quota.summary())
        return 0

    # النشر على الموقع
    page = publish.write_page(art, used, today)
    thumbs = publish.render_thumb(art["slug"], art.get("thumb_title") or art["title"],
                                  art.get("thumb_sub") or (art.get("kicker") or ""))
    has_webp = any(t.endswith(".webp") for t in thumbs)
    publish.insert_card(art, has_webp)
    publish.touch_articles_index_date(today)
    publish.update_sitemap(art, today)
    print("[7/8] الموقع: %s" % os.path.relpath(page, ROOT))
    record_published(art["slug"], "%s/articles/%s/" % (cfg["site"]["base_url"], art["slug"]), today)

    # الريل
    vout = None
    if not args.no_video and not defer_video:
        vout = video.produce(script, art, cfg, art["slug"])
        print("[7/8] الريل: %s (%.1f ثانية)" % (os.path.relpath(vout["mp4"], ROOT), vout["duration"]))
    else:
        print("[7/8] الريل: اتخطى (--no-video)")

    # فحص الفيديو النهائي قبل أي رفع
    if vout:
        exp = (sum((b.get("duration") or 0) for b in (script.get("beats") or [])) + 1.5) or None
        vc = videocheck.check_video_file(
            vout["mp4"], expected_seconds=exp,
            max_seconds=cfg.get("video", {}).get("max_seconds", 62),
            endcard_reference=os.path.join(ROOT, "_video", "assets", "endcard-reference.png"))
        print("[فحص الفيديو] %s %s" % ("نجح" if vc["ok"] else "فشل", vc["checks"]))
        if not vc["ok"]:
            raise SystemExit("فحص الفيديو النهائي فشل — مفيش رفع: " + " | ".join(vc["errors"]))

    # يوتيوب
    yt = None
    if not args.no_upload and vout and not defer_video:
        import youtube
        meta = meta if args.offline else stage_metadata(cfg, art, script)
        if not (meta.get("description") or "").startswith("http"):
            meta["description"] = cfg["site"]["base_url"] + "\n\n" + (meta.get("description") or "")
        up = youtube.upload(vout["mp4"], meta, cfg)
        thumb_res = youtube.set_thumbnail(up["id"], vout["thumb_wide"])
        comment_res = "skipped"
        if cfg["video"].get("post_comment") and meta.get("comment"):
            comment_res = youtube.post_comment(up["id"], meta["comment"])
        yt = {"url": up["url"], "publish_local": up.get("publish_local"),
              "thumb": thumb_res, "comment": comment_res}
        print("[8/8] يوتيوب: %s" % up["url"])
    else:
        print("[8/8] يوتيوب: اتخطى")

    # سجل المواضيع: الموضوع اتنشر وفين
    if (cfg.get("discovery") or {}).get("enabled"):
        try:
            import discovery.store as dstore
            fields = {"status": "published",
                      "article_url": "%s/articles/%s/" % (cfg["site"]["base_url"], art["slug"])}
            if yt:
                fields["video_url"] = yt.get("url")
            dstore.Store(log=print).update_topic(art["slug"], fields)
        except Exception as e:
            print("[topic_log] التحديث اتحطّ — %s" % e)

    # السجل والتقرير
    entry = ["## %s — مقال تلقائي" % publish.ar_date(today),
             "- مقال جديد: [%s](%s/articles/%s/) (%d كلمة)" % (art["title"], cfg["site"]["base_url"],
                                                              art["slug"], ga["words"])]
    if vout:
        entry.append("- ريل: %.1f ثانية، مرفوع على يوتيوب%s" %
                     (vout["duration"], (": " + yt["url"]) if yt else " (من غير رفع)"))
    publish.append_changes("\n".join(entry))
    body = report(today, cfg, art, used, ga, gv, vout, yt, extra=discovery_section)
    log = publish.write_run_log(today, body)
    print("\n" + body)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(body)
    print("سجل التشغيل: %s" % os.path.relpath(log, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
