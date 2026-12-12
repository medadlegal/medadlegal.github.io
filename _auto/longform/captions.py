"""الترجمة المحروقة: بناء SRT من توقيت البيوت، وفحص التزامن وعدم التداخل."""
import os
import re

CUE_RE = re.compile(r"(\d+)\n(\d\d):(\d\d):(\d\d),(\d\d\d) --> (\d\d):(\d\d):(\d\d),(\d\d\d)\n(.*?)(?=\n\n|\Z)",
                    re.S)


def stamp(seconds):
    seconds = max(0.0, float(seconds))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return "%02d:%02d:%06.3f" % (int(h), int(m), s)


MARK = re.compile(r"\[+|\]+")


def strip_marks(text):
    return MARK.sub("", text)


def wrap(text, max_chars=95):
    """تقسيم السطر الطويل عند أقرب مسافة، كل سطر في حدود max_chars."""
    words = str(text or "").split()
    if not words:
        return ""
    lines, cur = [], words[0]
    for word in words[1:]:
        if len(cur) + 1 + len(word) <= max_chars:
            cur += " " + word
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return "\n".join(lines)


CHUNK_MAX = 7


def _chunk(times, words, max_words=CHUNK_MAX):
    """تجميع الكلمات في مقاطع ٦–٨ كلمات بنفس منطق الرندر (CHUNK_MAX في scene.js)."""
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        at_break = bool(re.search(r"[.،؟!:؛]$", w))
        # نفس قاعدة الرندر: ممنوع نقطع قبل بداية عبارة مميزة ([[...]])
        nxt_em = i + 1 < len(words) and words[i + 1].startswith("[") and not w.startswith("[")
        in_em = w.startswith("[") and not w.endswith("]")
        if (len(cur) >= max_words and not nxt_em and not in_em) or (at_break and len(cur) >= 3) or i == len(words) - 1:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    # مقطع بكلمة واحدة ضعيف — بندمجه في اللي قبله
    for i in range(len(out) - 1, 0, -1):
        if len(out[i]) < 2:
            out[i - 1] = out[i - 1] + out[i]
            out.pop(i)
    return out


def build(beats, path, max_chars=95):
    """beats: [{'text':..., 'start':..., 'duration':...}]

    لو البيت فيه `wordTimes` (توقيت مقاس من الصوت، ثواني من بداية البيت) بنبني المقطع
    من توقيت الكلمات نفسه بدل مدد البيتس. من غيره السلوك زي ما هو بالظبط.
    """
    blocks = []
    for beat in beats:
        words = str(beat.get("text") or "").split()
        times = beat.get("wordTimes")
        if times and len(times) == len(words):
            base = float(beat["start"])
            chunks = _chunk(times, words)
            for ci, idxs in enumerate(chunks):
                start = base + max(0.0, float(times[idxs[0]]))
                nxt = chunks[ci + 1][0] if ci + 1 < len(chunks) else None
                if nxt is not None:
                    end = base + max(0.0, float(times[nxt])) - 0.02
                else:
                    end = base + max(0.0, float(times[idxs[-1]])) + 0.6
                end = max(start + 0.4, end)
                blocks.append("%d\n%s --> %s\n%s\n" % (len(blocks) + 1,
                                                       stamp(start).replace(".", ","),
                                                       stamp(end).replace(".", ","),
                                                       wrap(strip_marks(" ".join(words[i] for i in idxs)), max_chars)))
            continue
        start = beat["start"]
        end = start + max(0.4, beat["duration"] - 0.08)
        blocks.append("%d\n%s --> %s\n%s\n" % (len(blocks) + 1, stamp(start).replace(".", ","),
                                               stamp(end).replace(".", ","),
                                               wrap(beat["text"], max_chars)))
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(blocks))
    return path


def parse(path):
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    cues = []
    for m in CUE_RE.finditer(raw):
        start = int(m.group(2)) * 3600 + int(m.group(3)) * 60 + int(m.group(4)) + int(m.group(5)) / 1000
        end = int(m.group(6)) * 3600 + int(m.group(7)) * 60 + int(m.group(8)) + int(m.group(9)) / 1000
        cues.append({"start": start, "end": end, "text": m.group(10).strip()})
    return cues


def check(path, expected_cues=None, cfg=None):
    """ترجمة موجودة، مش فاضية، مفيش تداخل، مفيش سطر طويل، والتزامن معقول."""
    errors, checks = [], {}
    if not os.path.exists(path):
        return ["ملف الترجمة مش موجود: %s" % path], {}
    cues = parse(path)
    checks["cues"] = len(cues)
    if not cues:
        return ["ملف الترجمة فاضي أو مش مقروء."], checks
    if expected_cues is not None and len(cues) != expected_cues:
        errors.append("عدد سطور الترجمة %d مش %d." % (len(cues), expected_cues))
    max_chars = (cfg or {}).get("gates", {}).get("max_caption_chars", 95)
    prev_end = -1
    for i, cue in enumerate(cues, 1):
        if cue["end"] <= cue["start"]:
            errors.append("السطر %d مدته صفر." % i)
        if cue["start"] < prev_end - 0.05:
            errors.append("السطر %d بيتداخل مع اللي قبله." % i)
        for line in cue["text"].split("\n"):
            if len(line) > max_chars:
                errors.append("السطر %d أطول من %d حرف (%d)." % (i, max_chars, len(line)))
        if not cue["text"].strip():
            errors.append("السطر %d فاضي." % i)
        prev_end = cue["end"]
    checks["first"] = cues[0]["start"]
    checks["last"] = cues[-1]["end"]
    return errors, checks


def words_per_second(text, duration):
    words = len(str(text or "").split())
    if duration <= 0:
        return None
    return words / duration
