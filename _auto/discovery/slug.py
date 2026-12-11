"""توليد slug لاتيني من عنوان عربي، من غير أي مكتبة ترجمة صوتية."""
import hashlib
import re

_MAP = {
    "ا": "a", "أ": "a", "إ": "a", "آ": "a", "ب": "b", "ت": "t", "ث": "th",
    "ج": "g", "ح": "h", "خ": "kh", "د": "d", "ذ": "z", "ر": "r", "ز": "z",
    "س": "s", "ش": "sh", "ص": "s", "ض": "d", "ط": "t", "ظ": "z", "ع": "a",
    "غ": "gh", "ف": "f", "ق": "k", "ك": "k", "ل": "l", "م": "m", "ن": "n",
    "ه": "h", "ة": "a", "و": "w", "ؤ": "w", "ي": "y", "ى": "a", "ئ": "y",
    "ء": "", "لا": "la",
}


def transliterate(text):
    out = []
    for ch in (text or ""):
        if ch in _MAP:
            out.append(_MAP[ch])
        elif ch.isascii() and (ch.isalnum() or ch in " -_"):
            out.append(ch.lower())
        else:
            out.append(" ")
    return re.sub(r"[^a-z0-9]+", "-", "".join(out)).strip("-")


def make_slug(title, prefix="topic", max_len=48):
    """slug صالح لقاعدة publish.slugify_ok: حروف لاتينية صغيرة وأرقام وشُرَط."""
    base = transliterate(title)[:max_len].strip("-")
    if len(base) < 3:
        base = "%s-%s" % (prefix, hashlib.sha1((title or "").encode("utf-8")).hexdigest()[:8])
    return re.sub(r"-{2,}", "-", base).strip("-")
