"""تهجئة المستشار: «سكنى» و«غير سكنى» بالألف المقصورة، مش «سكني».

بتتصلح في أي نص بيطلع للفيديو (السكريبت، الكروت، الترجمة، الميتاداتا)، والبوابة بترفض
أي «سكني» باقية. نصوص الوقائع في facts.json مش بتتعدل — دي نقول القانون بالحرف.
"""
import re

BAD_RE = re.compile(r"سكني")
FIX = {"سكني": "سكنى"}


def fix(text):
    if not isinstance(text, str):
        return text
    for bad, good in FIX.items():
        text = text.replace(bad, good)
    return text


def fix_script(script):
    """بيمشي على السكريبت كله (نصوص وكروت) ويصلّح التهجئة."""
    if isinstance(script, dict):
        return {k: fix_script(v) for k, v in script.items()}
    if isinstance(script, list):
        return [fix_script(v) for v in script]
    return fix(script)


def texts(script):
    """كل النصوص اللي بتطلع للمشاهد من السكريبت."""
    out = []
    for section in (script or {}).get("sections") or []:
        out.append(section.get("heading") or "")
        for beat in section.get("beats") or []:
            out.append(beat.get("sentence") or "")
            card = beat.get("card") or {}
            out.append(card.get("title") or "")
            out.extend(card.get("lines") or [])
    thumb = (script or {}).get("thumb") or {}
    out.append(thumb.get("title") or "")
    return [t for t in out if t]


def check(script):
    """بيرجع (errors, checks) لو فيه «سكنى» في أي نص."""
    errors = []
    for text in texts(script):
        if BAD_RE.search(text):
            errors.append("تهجئة غلط: «سكني» لازم تبقى «سكنى» — «%s»" % text[:60])
    return errors, {"spelling_ok": not errors}
