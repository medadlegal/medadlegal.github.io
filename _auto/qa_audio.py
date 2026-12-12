#!/usr/bin/env python3
"""بوابة صوت للريلز: أطول سكوت، السكتات المتوسطة، ومستوى الصوت — على الفيديو النهائي أو ملف صوت.

الاستخدام:
  python3 qa_audio.py out/reel.mp4 [--max-silence 1.5] [--medium 0.6] [--min-rms -45]

بيرجع كود 1 لو الفيديو فيه سكوت أطول من الحد (زي الفيديو اللي فيه 11 ثانية سكوت).
"""
import sys, re, json, subprocess

SIL = re.compile(r"silence_(start|end):\s*(-?[0-9.]+)")
RMS = re.compile(r"RMS level dB:\s*(-?[0-9.]+)")

def opt(name, default):
    return float(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default

def main():
    path = sys.argv[1]
    max_sil, medium, min_rms = opt("--max-silence", 1.5), opt("--medium", 0.6), opt("--min-rms", -45)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af",
                        "silencedetect=noise=-40dB:d=%.2f" % medium, "-f", "null", "-"],
                       capture_output=True, text=True)
    spans, start = [], None
    for kind, val in SIL.findall(r.stderr or ""):
        if kind == "start":
            start = float(val)
        elif start is not None:
            spans.append((round(start, 2), round(float(val), 2))); start = None
    if start is not None:   # سكوت لحد آخر الملف
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                    "-of", "default=nw=1:nk=1", path],
                                   capture_output=True, text=True).stdout.strip() or 0)
        spans.append((round(start, 2), round(dur, 2)))
    r2 = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "astats=metadata=1:reset=0",
                         "-f", "null", "-"], capture_output=True, text=True)
    found = RMS.findall(r2.stderr or "")
    rms = float(found[-1]) if found else None
    longest = max([b - a for a, b in spans], default=0.0)
    mediums = [s for s in spans if s[1] - s[0] >= medium]
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                "-of", "default=nw=1:nk=1", path],
                               capture_output=True, text=True).stdout.strip() or 0)
    # السكتات الطبيعية بين الجمل مسموحة بمعدل واحدة كل ٨ ثواني (نفس منطق بوابة longform)
    # السكتات المتوسطة معلومة مش خطأ افتراضيًا: تعليق مِداد بيتولد أسطر منفصلة
    # و`tail: 0.6` بينها سكتة مقصودة. لو عايز حد أقصى استخدم --max-medium-count.
    allowed = int(opt("--max-medium-count", 0))
    errors = []
    if allowed and len(mediums) > allowed:
        errors.append("سكتات متوسطة كتير: %d (المسموح %d)." % (len(mediums), allowed))
    if longest > max_sil:
        errors.append("فيه سكوت %.1f ثانية (الحد %.1f) — الصوت مقطوع." % (longest, max_sil))
    if rms is not None and rms < min_rms:
        errors.append("مستوى الصوت واطي (RMS %.1f dB، الحد %.1f)." % (rms, min_rms))
    print(json.dumps({"file": path, "longest_silence": round(longest, 2),
                      "silences": spans, "medium_silences": len(mediums), "medium_allowed": allowed, "duration": round(dur, 2), "rms_db": rms,
                      "ok": not errors, "errors": errors}, ensure_ascii=False, indent=1))
    return 0 if not errors else 1

def check(path, max_silence=1.5, medium=0.6, min_rms=-45.0, max_medium_count=0):
    """بوابة من بايثون: بترجع (ok, تفاصيل dict). نفس منطق الـCLI بالظبط."""
    import io, contextlib
    argv = sys.argv
    sys.argv = ["qa_audio", path, "--max-silence", str(max_silence),
                "--medium", str(medium), "--min-rms", str(min_rms)]
    if max_medium_count:
        sys.argv += ["--max-medium-count", str(max_medium_count)]
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            code = main()
    finally:
        sys.argv = argv
    import json as _json
    try:
        detail = _json.loads(buf.getvalue() or "{}")
    except Exception:
        detail = {"raw": buf.getvalue()}
    return code == 0, detail


if __name__ == "__main__":
    sys.exit(main())
