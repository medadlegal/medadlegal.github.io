"""بوابة استمرارية الصوت: القسم لازم يطلع من TTS كلام متصل، من غير قطع ولا سكتات غريبة.

الفحص على ملف صوت كل قسم: أطول سكوت جواه، عدد السكتات المتوسطة، ومستوى الصوت العام.
القطع اللي المستشار سمعه في النسخة القديمة كان جاي من تقطيع القسم بيت بيت ولزقه تاني،
فالبوابة دي بتمنع رجوعه.
"""
import re
import subprocess

SILENCE_RE = re.compile(r"silence_(start|end):\s*(-?[0-9.]+)")
RMS_RE = re.compile(r"RMS level dB:\s*(-?[0-9.]+)")


def _run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def silences(path, noise_db=-40, min_len=0.12):
    r = _run(["ffmpeg", "-hide_banner", "-i", path, "-af",
              "silencedetect=noise=%ddB:d=%.2f" % (noise_db, min_len), "-f", "null", "-"])
    spans, start = [], None
    for kind, value in SILENCE_RE.findall(r.stderr or ""):
        if kind == "start":
            start = float(value)
        elif start is not None:
            spans.append((start, float(value)))
            start = None
    return spans


def rms_db(path):
    r = _run(["ffmpeg", "-hide_banner", "-i", path, "-af", "astats=metadata=1:reset=0",
              "-f", "null", "-"])
    found = RMS_RE.findall(r.stderr or "")
    return float(found[-1]) if found else None


def check_sections(sections, cfg):
    """sections: [{'id', 'file', 'duration'}]. بيرجع {ok, errors, checks}."""
    g = cfg.get("gates") or {}
    max_sil = float(g.get("max_silence_seconds", 1.5))
    medium = float(g.get("medium_silence_seconds", 0.6))
    max_medium = int(g.get("max_medium_silences", 2))
    min_rms = float(g.get("min_rms_db", -45))

    errors, checks = [], {}
    for section in sections:
        sid, path = section["id"], section["file"]
        spans = silences(path)
        longest = max([end - start for start, end in spans], default=0.0)
        mediums = [s for s in spans if (s[1] - s[0]) >= medium]
        rms = rms_db(path)
        checks[sid] = {"longest_silence": round(longest, 2), "medium_silences": len(mediums),
                       "rms_db": rms}
        if longest > max_sil:
            errors.append("القسم %s فيه سكوت %.1f ثانية (الحد %.1f) — الصوت مقطوع."
                          % (sid, longest, max_sil))
        # السكتات الطبيعية بين الجمل بتزيد مع طول القسم: بنسمح بواحدة كل ٨ ثواني تقريبًا
        allowed = max(max_medium, int(round(float(section.get("duration") or 0) / 8.0)))
        if len(mediums) > allowed:
            errors.append("القسم %s فيه %d سكتة أطول من %.1f ثانية (الحد %d)."
                          % (sid, len(mediums), medium, allowed))
        if rms is not None and rms < min_rms:
            errors.append("القسم %s مستواه واطي جدًا (%.1f dB)." % (sid, rms))
    return {"ok": not errors, "errors": errors, "checks": checks}
