"""مراجعة عربية قبل الـTTS: نحو وإعراب ومعاجم، والبوابة بترفض أي ملاحظة لسه مفتوحة.

الفكرة: التصحيح الرخيص قبل الصوت. أي خطأ في السكريبت بيتلقط هنا قبل ما نصرف حصة TTS،
وأي ملاحظة مش متصلحة بتوقف المرحلة (مفيش صوت ولا رندر) لحد ما تتحل.

الملاحظات نوعين:
- «خطأ»: لازم يتصلح. لو معاه استبدال واضح (from ← to) بيتطبق أوتوماتيك، ولو لسه موجود
  بعد التطبيق البوابة بترفض.
- «تحسين»: اقتراح أسلوب. بيتسجل ومش بيوقف المرحلة، إلا لو cfg قال غير كده.
"""
import json

NOTE_KINDS = ("نحو", "إعراب", "معجم", "تهجئة", "أسلوب")
ERROR = "خطأ"
SUGGESTION = "تحسين"

PROMPT = """أنت مدقّق لغة عربية صارم بتراجع سكريبت فيديو قانوني قبل التسجيل الصوتي.

المطلوب منك: تراجع النصوص دي نحوًا وإعرابًا ومعجمًا (استخدام الكلمة في معناها الصحيح)،
وتركّز على الأخطاء اللي بتتسمع في الكلام: ضمائر غلط، مطابقة عدد/نوع، حروف جر غلط،
كلمة عامية في غير موضعها، أو مصطلح قانوني مستخدم غلط.

قواعد لازم تلتزم بها:
١) النص جوه «...» هو نقل حرفي من القانون — ممنوع تعدّله أو تقترح تعديله، ولو فيه كلمة
   شكلها غريب اكتب ملاحظة بس من غير استبدال.
٢) الأرقام وأرقام المواد والتواريخ ممنوع تتغير.
٣) اللهجة مصرية عامية مقصودة — متطلبش فصحى ومتعتبرش العامية غلط.
٤) كل ملاحظة لازم تكون محددة: الجملة، المشكلة، والتصحيح المقترح. لو مفيش خطأ حقيقي،
   ارجع بقائمة فاضية بدل ما تخترع ملاحظات.

رجّع JSON بالشكل ده بالظبط:
{"notes": [{"severity": "خطأ" أو "تحسين", "kind": "نحو" أو "إعراب" أو "معجم" أو "تهجئة" أو "أسلوب",
            "text": "الجملة كما هي", "issue": "المشكلة في سطر", "suggestion": "التصحيح في سطر",
            "from": "الكلمة أو العبارة الغلط (اختياري)", "to": "البديل (اختياري)"}]}

النصوص:
"""


def _items(script):
    """(المسار، النص) لكل نص بيطلع للمشاهد — بنستخدمه في المراجعة والتطبيق."""
    out = []
    for si, section in enumerate((script or {}).get("sections") or []):
        if section.get("heading"):
            out.append(("sections.%d.heading" % si, section["heading"]))
        for bi, beat in enumerate(section.get("beats") or []):
            out.append(("sections.%d.beats.%d.sentence" % (si, bi), beat.get("sentence") or ""))
            card = beat.get("card") or {}
            if card.get("title"):
                out.append(("sections.%d.beats.%d.card.title" % (si, bi), card["title"]))
            for li, line in enumerate(card.get("lines") or []):
                out.append(("sections.%d.beats.%d.card.lines.%d" % (si, bi, li), line))
    thumb = (script or {}).get("thumb") or {}
    if thumb.get("title"):
        out.append(("thumb.title", thumb["title"]))
    return [(p, t) for p, t in out if t]


def _set(script, path, value):
    parts = path.split(".")
    parent = script
    for part in parts[:-1]:
        parent = parent[int(part)] if part.isdigit() else parent[part]
    last = parts[-1]
    if last.isdigit():
        parent[int(last)] = value
    else:
        parent[last] = value


def review(script, cfg, generate_json=None):
    """بيرجع {"notes": [...], "checked": n}. بيرفع ReviewUnavailable لو الموديل مش رادّ."""
    ar = cfg.get("arabic_review") or {}
    if generate_json is None:
        import llm
        generate_json = llm.generate_json
    items = _items(script)
    if not items:
        return {"notes": [], "checked": 0}
    prompt = PROMPT + "\n".join("%d) %s" % (i + 1, t) for i, (_, t) in enumerate(items))
    try:
        data = generate_json(prompt, ar.get("model") or (cfg.get("models") or {}).get("text"),
                             temperature=0.2)
    except SystemExit as exc:            # llm.py بيرفع SystemExit لما الحصة تخلص
        raise ReviewUnavailable(str(exc))
    except Exception as exc:             # أي عطل تاني: مانعديش المراجعة بالسكوت
        raise ReviewUnavailable("%s: %s" % (type(exc).__name__, exc))

    raw = (data or {}).get("notes") or []
    notes = []
    for i, note in enumerate(raw):
        if not isinstance(note, dict):
            continue
        severity = note.get("severity") if note.get("severity") in (ERROR, SUGGESTION) else ERROR
        notes.append({"id": i + 1, "severity": severity,
                      "kind": note.get("kind") if note.get("kind") in NOTE_KINDS else "نحو",
                      "text": (note.get("text") or "").strip(),
                      "issue": (note.get("issue") or "").strip(),
                      "suggestion": (note.get("suggestion") or "").strip(),
                      "from": (note.get("from") or "").strip(),
                      "to": (note.get("to") or "").strip(),
                      "applied": False, "open": True})
    return {"notes": notes, "checked": len(items)}


class ReviewUnavailable(Exception):
    """المراجعة مش قادرة تشتغل (حصة/عطل) — المرحلة تتأجل، مفيش صوت من غير مراجعة."""


def apply_fixes(script, notes):
    """بيطبّق الاستبدالات الواضحة (from ← to) ويرجّع (script, notes بعد التحديث)."""
    fixed = json.loads(json.dumps(script, ensure_ascii=False))
    out = []
    for note in notes:
        frm, to = note.get("from") or "", note.get("to") or ""
        applied = False
        if frm and to and frm != to:
            for path, text in _items(fixed):
                if frm in text:
                    _set(fixed, path, text.replace(frm, to))
                    applied = True
        note = dict(note, applied=applied, open=not applied)
        out.append(note)
    return fixed, out


def check(notes, cfg=None):
    """البوابة: أي «خطأ» لسه مفتوح = رفض. التحسينات بتتسجل ومش بتوقف."""
    ar = (cfg or {}).get("arabic_review") or {}
    block_suggestions = bool(ar.get("block_on_suggestions"))
    errors, open_errors, open_suggestions = [], [], []
    for note in notes:
        if not note.get("open"):
            continue
        line = "%s (%s): %s — %s" % (note.get("kind"), note.get("severity"),
                                     note.get("text") or note.get("issue"), note.get("suggestion"))
        if note.get("severity") == ERROR:
            open_errors.append(line)
        else:
            open_suggestions.append(line)
    if open_errors:
        errors.append("مراجعة عربية: %d ملاحظة خطأ لسه مفتوحة — أولها: %s"
                      % (len(open_errors), open_errors[0]))
    if block_suggestions and open_suggestions:
        errors.append("مراجعة عربية: %d اقتراح أسلوب لسه مفتوح — أولها: %s"
                      % (len(open_suggestions), open_suggestions[0]))
    return errors, {"arabic_notes": len(notes), "arabic_open_errors": len(open_errors),
                    "arabic_open_suggestions": len(open_suggestions),
                    "arabic_applied": sum(1 for n in notes if n.get("applied"))}
