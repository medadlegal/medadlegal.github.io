#!/usr/bin/env python3
"""فحص الفيديو النهائي قبل الرفع — فحص حقيقي على الملف نفسه (ffprobe/ffmpeg)."""
import json
import os
import re
import subprocess


def _run(args, timeout=120, binary=False):
    return subprocess.run(args, capture_output=True, text=not binary, timeout=timeout)


def probe(path):
    r = _run(["ffprobe", "-v", "error", "-print_format", "json",
              "-show_format", "-show_streams", path])
    if r.returncode != 0:
        return None
    return json.loads(r.stdout)


def duration(path):
    d = probe(path) or {}
    try:
        return float(d["format"]["duration"])
    except Exception:
        return 0.0


def dims(path):
    d = probe(path) or {}
    for s in d.get("streams") or []:
        if s.get("codec_type") == "video":
            return int(s.get("width") or 0), int(s.get("height") or 0)
    return 0, 0


def mean_volume(path):
    r = _run(["ffmpeg", "-hide_banner", "-i", path, "-af", "volumedetect",
              "-f", "null", "-"])
    m = re.search(r"mean_volume:\s*(-?[0-9.]+) dB", r.stderr or "")
    return float(m.group(1)) if m else None


def tail_volume(path, seconds=1.5):
    dur = duration(path)
    start = max(0.0, dur - seconds)
    r = _run(["ffmpeg", "-hide_banner", "-ss", str(start), "-i", path, "-af", "volumedetect",
              "-f", "null", "-"])
    m = re.search(r"max_volume:\s*(-?[0-9.]+) dB", r.stderr or "")
    return float(m.group(1)) if m else None


def last_frame_rgb(path):
    """متوسط لون آخر إطار — بيتأكد إن الكارت الختامي (كريمي) هو اللي ظاهر."""
    out = "/tmp/_lastframe.png"
    r = _run(["ffmpeg", "-hide_banner", "-y", "-sseof", "-0.3", "-i", path,
              "-frames:v", "1", out])
    if r.returncode != 0 or not os.path.exists(out):
        return None
    r2 = _run(["ffmpeg", "-hide_banner", "-i", out, "-vf", "crop=240:240:20:20,scale=1:1",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], binary=True)
    try:
        return tuple(r2.stdout[:3])
    except Exception:
        return None


def check_video_file(path, expected_seconds=None, max_seconds=62, end_card_rgb=(251, 246, 236),
                     rgb_tolerance=55, endcard_reference=None, min_ssim=0.90):
    """بيرجع dict فيه ok/errors/checks. أي فشل = ممنوع رفع."""
    errors, checks = [], {}
    if not os.path.exists(path):
        return {"ok": False, "errors": ["ملف الفيديو مش موجود: %s" % path], "checks": {}}

    size = os.path.getsize(path)
    checks["size_mb"] = round(size / 1048576, 2)
    if size < 500_000:
        errors.append("حجم الملف صغير بشكل غير طبيعي (%.2f ميجا)." % checks["size_mb"])

    w, h = dims(path)
    checks["dims"] = "%dx%d" % (w, h)
    if (w, h) != (1080, 1920):
        errors.append("أبعاد الفيديو %dx%d مش 1080x1920." % (w, h))

    dur = duration(path)
    checks["duration"] = round(dur, 2)
    if dur <= 0:
        errors.append("مدة الفيديو مش مقروءة من الميتاداتا.")
    if expected_seconds:
        checks["expected"] = round(expected_seconds, 2)
        if abs(dur - expected_seconds) > 2.0:
            errors.append("المدة %.1f ثانية مختلفة عن السكريبت المعتمد %.1f بأكتر من ثانيتين."
                          % (dur, expected_seconds))
    if max_seconds and dur > max_seconds:
        errors.append("المدة %.1f ثانية أطول من حد الشورت (%d)." % (dur, max_seconds))

    mv = mean_volume(path)
    checks["mean_volume_db"] = mv
    if mv is None:
        errors.append("مش قادر أقيس مستوى الصوت.")
    elif mv < -40:
        errors.append("الصوت واطي جدًا (متوسط %.1f dB)." % mv)

    tv = tail_volume(path, 1.5)
    checks["tail_max_db"] = tv
    if tv is not None and tv < -45:
        errors.append("آخر ١.٥ ثانية صامتة تقريبًا (أقصى %.1f dB)." % tv)

    rgb = last_frame_rgb(path)
    checks["last_frame_rgb"] = rgb
    if rgb is None:
        errors.append("مش قادر أقرأ آخر إطار في الفيديو.")
    else:
        diff = max(abs(a - b) for a, b in zip(rgb, end_card_rgb))
        checks["end_card_diff"] = diff
        if diff > rgb_tolerance:
            errors.append("آخر إطار مش كارت النهاية (لون %s، الفرق %d)." % (str(rgb), diff))

    if endcard_reference:
        ssim = endcard_ssim(path, endcard_reference)
        checks["endcard_ssim"] = ssim
        if ssim is None:
            errors.append("مقارنة الكارت الختامي بالقالب فشلت (الصورة المرجعية مش موجودة أو ffmpeg رفض).")
        elif ssim < min_ssim:
            errors.append("آخر إطار مش مطابق لقالب الكارت الختامي (SSIM %.3f أقل من %.2f)." % (ssim, min_ssim))

    return {"ok": not errors, "errors": errors, "checks": checks}

def endcard_ssim(path, reference):
    """يقارن آخر إطار في الفيديو بصورة الكارت الختامي المتوقعة (SSIM)."""
    if not os.path.exists(reference):
        return None
    last = "/tmp/_lastframe_cmp.png"
    r = _run(["ffmpeg", "-hide_banner", "-y", "-sseof", "-0.3", "-i", path,
              "-frames:v", "1", "-update", "1", last])
    if r.returncode != 0 or not os.path.exists(last):
        return None
    r2 = _run(["ffmpeg", "-hide_banner", "-i", last, "-i", reference, "-lavfi", "ssim",
               "-f", "null", "-"])
    m = re.search(r"All:([0-9.]+)", r2.stderr or "")
    return float(m.group(1)) if m else None
