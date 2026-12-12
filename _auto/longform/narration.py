"""التعليق الصوتي: طلب TTS واحد لكل قسم، وتوزيع مدة الصوت على بيوت القسم.

الـShort بيعيد استخدام نفس ملفات الصوت دي بالحرف — صفر طلبات TTS إضافية.
"""
import os
import re
import subprocess

from . import numbers


class Deferred(SystemExit):
    """مش فشل: الطلب مؤجل لبكرة عشان حصة Gemini."""


def section_text(section):
    return " ".join(str(b.get("sentence") or "") for b in section.get("beats") or [])


def plan(script, cfg):
    """أقسام السكريبت = طلبات TTS. بيرجع قائمة (id، نص)."""
    sections = script.get("sections") or []
    budget = cfg["voice"].get("max_requests_per_run", 10)
    if len(sections) > budget:
        raise Deferred("السكريبت فيه %d قسم والحد الأقصى لطلبات الصوت %d — لازم يتقسم."
                       % (len(sections), budget))
    return [(s["id"], section_text(s)) for s in sections]


def probe_duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def silent_speak(text, path, model, voice, seconds=None):
    """بديل للاختبار: نغمة هادية بنفس طول الكلام المتوقع. مش للاستخدام الحقيقي."""
    from .config import load
    cfg = load()
    words = len(str(text).split())
    seconds = seconds or max(0.8, words / float(cfg["script"]["words_per_second"]))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
                    "-i", "sine=frequency=220:duration=%.3f" % seconds,
                    "-af", "volume=0.35", "-ar", "24000", "-ac", "1", path], check=True)
    return path


SILENCE_RE = re.compile(r"silence_(start|end):\s*(-?[0-9.]+)")


def silences(path, noise_db=-35, min_len=0.12):
    """فترات السكوت في ملف الصوت — بنقطع عندها بس، عشان مفيش جملة تتقطع في نصها."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af",
                        "silencedetect=noise=%ddB:d=%.2f" % (noise_db, min_len),
                        "-f", "null", "-"], capture_output=True, text=True)
    marks = SILENCE_RE.findall(r.stderr or "")
    spans, start = [], None
    for kind, value in marks:
        if kind == "start":
            start = float(value)
        elif start is not None:
            spans.append((start, float(value)))
            start = None
    return spans


def _snap(boundaries, spans, tolerance=0.6):
    """تزحلق حدود البيوت لأقرب نص سكوت جوه +/- tolerance ثانية."""
    mids = [(a + b) / 2.0 for a, b in spans]
    out = []
    for value in boundaries:
        best = None
        for mid in mids:
            if abs(mid - value) <= tolerance and (best is None or abs(mid - value) < abs(best - value)):
                best = mid
        out.append(best if best is not None else value)
    return out


def cut(src, dst, start, duration):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "%.3f" % max(0.0, start),
                    "-t", "%.3f" % max(0.3, duration), "-i", src, "-ar", "24000", "-ac", "1",
                    "-c:a", "pcm_s16le", dst], check=True)
    return dst


def split_beats(section_file, section_duration, beats, out_dir, prefix):
    """تقسيم صوت القسم لملفات بيت بيت عند أقرب سكوت. بيرجع مسارات البيوت."""
    spans = silences(section_file)
    weights = [max(1.0, float(b.get("words") or 1)) for b in beats]
    total = sum(weights)
    bounds, acc = [0.0], 0.0
    for w in weights[:-1]:
        acc += w
        bounds.append(section_duration * acc / total)
    bounds.append(section_duration)
    inner = _snap(bounds[1:-1], spans)
    bounds = [0.0] + sorted(inner) + [section_duration]
    files = []
    for i, beat in enumerate(beats):
        start, end = bounds[i], bounds[i + 1]
        if end - start < 0.4:                      # حماية من التزحلق الزيادة
            start = bounds[i]
            end = min(section_duration, start + 0.4)
        path = os.path.join(out_dir, "%s-b%02d.wav" % (prefix, i + 1))
        cut(section_file, path, start, end - start)
        files.append({"file": path, "duration": end - start, "start": start})
    return files


def narrate(script, cfg, work_dir, speak=None, probe=None, quota_remaining=None):
    """بيرجع {"sections": [...], "beats": [...], "entries": [...], "requests": n}.

    طلب TTS واحد لكل قسم، والقسم بيتساب كملف واحد متصل — مفيش تقطيع ولا لزق.
    توقيت البيوت جوه القسم بيتوزع على عدد كلمات كل بيت (مجموعها = مدة القسم)،
    والفواصل بين الأقسام بس، بمدة موحّدة قصيرة.
    """
    speak = speak or _default_speak()
    probe = probe or probe_duration
    os.makedirs(work_dir, exist_ok=True)

    planned = plan(script, cfg)
    limit = cfg["gemini"].get("daily_request_limit", 20)
    if quota_remaining is not None and quota_remaining < len(planned):
        raise Deferred("متبقي %d طلب Gemini والمرحلة محتاجة %d — نأجل لبكرة."
                       % (quota_remaining, len(planned)))
    if len(planned) > limit:
        raise Deferred("المرحلة محتاجة %d طلب والحد اليومي في video_config.json هو %d."
                       % (len(planned), limit))

    model, voice = cfg["voice"]["model"], cfg["voice"]["name"]
    gap = float(cfg["voice"].get("section_gap_seconds", 0.4))
    sections, beats, entries = [], [], []
    cursor = 0.0
    beat_index = 0
    for n, section in enumerate(script["sections"]):
        sid = section["id"]
        text = section_text(section)
        path = os.path.join(work_dir, "%s.wav" % sid)
        speak(text, path, model, voice)
        _apply_voice_processing(path)
        duration = probe(path)
        if not duration or duration <= 0:
            raise SystemExit("الصوت بتاع القسم %s طوله صفر — TTS مردّش صوت." % sid)
        sections.append({"id": sid, "file": path, "duration": duration})
        entries.append({"at": beat_index, "file": path, "tail": gap if n < len(script["sections"]) - 1 else 0.0})

        group = section.get("beats") or []
        weights = [max(1, len(numbers.normalize(b.get("sentence") or "").split())) for b in group]
        total_w = float(sum(weights)) or 1.0
        start = cursor
        for i, (beat, w) in enumerate(zip(group, weights)):
            d = duration * w / total_w
            beats.append({"section": sid, "index": i, "text": beat.get("sentence"),
                          "file": path, "duration": round(d, 3), "start": round(start, 3)})
            start += d
            beat_index += 1
        cursor += duration + (gap if n < len(script["sections"]) - 1 else 0.0)

    total = cursor
    return {"sections": sections, "beats": beats, "entries": entries,
            "requests": len(planned), "total": round(total, 3)}


def _default_speak():
    import llm
    return llm.speak

def _apply_voice_processing(path):
    """نفس سلسلة الصوت المعتمدة المستخدمة في الشورت — إعداد واحد في video_config.json."""
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import llm
    from .config import load
    return llm.process_wav(path, (load().get("voice") or {}).get("processing"))
