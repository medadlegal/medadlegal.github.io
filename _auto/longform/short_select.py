"""اختيار مشاهد الـShort من بيوت الفيديو الطويل — منطق صافي بيتاخد بالاختبارات.

القواعد (مواصفات المستشار):
  ١. هوك قوي في أول ثانيتين (بيوت قسم الهوك زي ما هي).
  ٢. من ٢ لـ ٣ نقاط أساسية، كل نقطة بيت واحد (أول بيت في القسم، وهو الأقوى).
  ٣. خطوة عملية واحدة.
  ٤. كارت ختامي مختصر (مدته من الإعدادات).
الصوت بيتاخد من ملفات البيوت نفسها — مفيش توليد جديد ومفيش قطع في نص جملة.
"""
import re

DIGIT_RE = re.compile(r"[0-9\u0660-\u0669]")


def _card_blob(script, beat):
    for section in script["sections"]:
        if section["id"] == beat["section"]:
            card = (section["beats"][beat["index"]].get("card") or {})
            return " ".join([str(card.get("title") or "")] + [str(x) for x in card.get("lines") or []])
    return ""


def _rank_points(script, beats):
    """النقاط اللي على شاشتها رقم أو مادة الأول، وبعدها الأطول."""
    by_section = {}
    for beat in beats:
        by_section.setdefault(beat["section"], []).append(beat)
    kinds = {s["id"]: s["kind"] for s in script["sections"]}
    points = [b for b in beats if kinds.get(b["section"]) == "point" and b["index"] == 0]
    return sorted(points, key=lambda b: (0 if DIGIT_RE.search(_card_blob(script, b)) else 1,
                                         -b["duration"]))


def select(script, beats, cfg):
    """بيرجع {ok, beats, seconds, points, errors, warnings}."""
    short = cfg["short"]
    errors, warnings = [], []
    end_seconds = short["end_card_seconds"]
    kinds = {s["id"]: s["kind"] for s in script["sections"]}

    hook_beats = [b for b in beats if kinds.get(b["section"]) == "hook"]
    if not hook_beats:
        return {"ok": False, "beats": [], "seconds": 0.0, "points": 0,
                "errors": ["مفيش بيوت هوك في السكريبت — مفيش Short."], "warnings": []}
    step_beats = [b for b in beats if kinds.get(b["section"]) == "steps"]
    if not step_beats:
        return {"ok": False, "beats": [], "seconds": 0.0, "points": 0,
                "errors": ["مفيش قسم خطوات في السكريبت — الـShort لازم فيه خطوة عملية."],
                "warnings": []}

    chosen = []
    total = 0.0
    for beat in hook_beats:
        if total + beat["duration"] > short["hook_max_seconds"] and chosen:
            break
        chosen.append(beat)
        total += beat["duration"]
    if total > short["hook_max_seconds"]:
        warnings.append("الهوك طوله %.1f ثانية أطول من المطلوب (%.1f)." % (total, short["hook_max_seconds"]))

    picked = 0
    for beat in _rank_points(script, beats):
        if picked >= short["max_points"]:
            break
        if total + beat["duration"] + end_seconds > short["max_seconds"]:
            continue
        chosen.append(beat)
        total += beat["duration"]
        picked += 1

    step = min(step_beats, key=lambda b: (0 if DIGIT_RE.search(_card_blob(script, b)) else 1,
                                          b["duration"]))
    if total + step["duration"] + end_seconds <= short["max_seconds"]:
        chosen.append(step)
        total += step["duration"]
    else:
        errors.append("قسم الخطوات مش داخل في الـShort (هيوصل %.1f ثانية)." % (total + step["duration"] + end_seconds))

    # لو الـShort لسه أقصر من الحد الأدنى، نضيف باقي بيوت الهوك (نفس مشهد الهوك الأصلي)
    # بدل ما نزوّد نقطة زيادة أو نكسر قاعدة الطول.
    extra_hooks = [b for b in hook_beats if b not in chosen]
    for beat in extra_hooks:
        if total + end_seconds >= short["min_seconds"]:
            break
        if total + beat["duration"] + end_seconds > short["max_seconds"]:
            break
        chosen.append(beat)
        total += beat["duration"]

    total += end_seconds
    if picked < short["min_points"]:
        errors.append("الـShort فيه %d نقاط والحد الأدنى %d." % (picked, short["min_points"]))
    if total < short["min_seconds"]:
        errors.append("طول الـShort %.1f ثانية أقل من الحد الأدنى %d." % (total, short["min_seconds"]))
    if total > short["max_seconds"]:
        errors.append("طول الـShort %.1f ثانية أطول من الحد الأقصى %d." % (total, short["max_seconds"]))

    order = {s["id"]: i for i, s in enumerate(script["sections"])}
    chosen.sort(key=lambda b: (order.get(b["section"], 99), b["index"]))
    return {"ok": not errors, "beats": chosen, "seconds": round(total, 2), "points": picked,
            "errors": errors, "warnings": warnings,
            "reason": "هوك + %d نقاط + خطوة + كارت ختامي" % picked}
