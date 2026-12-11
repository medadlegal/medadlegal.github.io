"""فحص ملف الفيديو نفسه قبل أي نشر: أبعاد، مدة، صوت، كارت ختامي — بـffprobe/ffmpeg."""
import json
import os
import re

from . import layoutgate
import subprocess


def _run(args, timeout=180, binary=False):
    return subprocess.run(args, capture_output=True, text=not binary, timeout=timeout)


def probe(path):
    r = _run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", path])
    if r.returncode != 0:
        return None
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return None


def duration(path):
    data = probe(path) or {}
    try:
        return float(data["format"]["duration"])
    except Exception:
        return 0.0


def dims(path):
    data = probe(path) or {}
    for stream in data.get("streams") or []:
        if stream.get("codec_type") == "video":
            return int(stream.get("width") or 0), int(stream.get("height") or 0)
    return 0, 0


def has_audio(path):
    data = probe(path) or {}
    return any(s.get("codec_type") == "audio" for s in data.get("streams") or [])


def mean_volume(path):
    r = _run(["ffmpeg", "-hide_banner", "-i", path, "-af", "volumedetect", "-f", "null", "-"])
    m = re.search(r"mean_volume:\s*(-?[0-9.]+) dB", r.stderr or "")
    return float(m.group(1)) if m else None


def tail_max_volume(path, seconds=1.5):
    dur = duration(path)
    r = _run(["ffmpeg", "-hide_banner", "-ss", str(max(0.0, dur - seconds)), "-i", path,
              "-af", "volumedetect", "-f", "null", "-"])
    m = re.search(r"max_volume:\s*(-?[0-9.]+) dB", r.stderr or "")
    return float(m.group(1)) if m else None


def last_frame_rgb(path, box=240, offset=20):
    out = "/tmp/_longform_lastframe.png"
    r = _run(["ffmpeg", "-hide_banner", "-y", "-sseof", "-0.35", "-i", path, "-frames:v", "1", out])
    if r.returncode != 0 or not os.path.exists(out):
        return None
    r2 = _run(["ffmpeg", "-hide_banner", "-i", out, "-vf",
               "crop=%d:%d:%d:%d,scale=1:1" % (box, box, offset, offset),
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], binary=True)
    try:
        return tuple(r2.stdout[:3])
    except Exception:
        return None


def endcard_ssim(path, reference):
    if not reference or not os.path.exists(reference):
        return None
    last = "/tmp/_longform_lastframe_cmp.png"
    attempts = [["-sseof", "-0.35"], ["-sseof", "-1"], ["-sseof", "-2"]]
    dur = duration(path)
    if dur and dur > 1:
        attempts.append(["-ss", "%.2f" % (dur - 0.2)])
    ok = False
    for seek in attempts:
        if os.path.exists(last):
            os.remove(last)
        r = _run(["ffmpeg", "-hide_banner", "-y"] + seek + ["-i", path, "-frames:v", "1",
                                                           "-update", "1", last])
        if r.returncode == 0 and os.path.exists(last) and os.path.getsize(last) > 1000:
            ok = True
            break
    if not ok:
        return None
    r2 = _run(["ffmpeg", "-hide_banner", "-i", last, "-i", reference, "-lavfi", "ssim", "-f", "null", "-"])
    m = re.search(r"All:([0-9.]+)", r2.stderr or "")
    return float(m.group(1)) if m else None


def check_file(path, kind, cfg, expected_seconds=None, content=None):
    """kind: long أو short. بيرجع {ok, errors, checks}."""
    errors, checks = [], {}
    g = cfg["gates"]
    spec = cfg["long"] if kind == "long" else cfg["short"]
    want = (spec["width"], spec["height"])

    if not os.path.exists(path):
        return {"ok": False, "errors": ["ملف الفيديو مش موجود: %s" % path], "checks": {}}

    size_mb = round(os.path.getsize(path) / 1048576, 2)
    checks["size_mb"] = size_mb
    if size_mb < g["min_size_mb"]:
        errors.append("حجم الملف %.2f ميجا أصغر من %.1f." % (size_mb, g["min_size_mb"]))

    if probe(path) is None:
        return {"ok": False, "errors": ["ffprobe مش قادر يقرا الملف — الفيديو تالف."], "checks": checks}

    w, h = dims(path)
    checks["dims"] = "%dx%d" % (w, h)
    if (w, h) != want:
        errors.append("أبعاد %s مش %dx%d." % (checks["dims"], want[0], want[1]))

    dur = duration(path)
    checks["duration"] = round(dur, 2)
    if dur <= 0:
        errors.append("المدة مش مقروءة.")
    if not (spec["min_seconds"] <= dur <= spec["max_seconds"]):
        errors.append("المدة %.1f ثانية بره المدى %d-%d." % (dur, spec["min_seconds"], spec["max_seconds"]))
    if expected_seconds:
        checks["expected"] = round(expected_seconds, 2)
        if abs(dur - expected_seconds) > 2.0:
            errors.append("المدة %.1f مختلفة عن السكريبت %.1f بأكتر من ثانيتين." % (dur, expected_seconds))

    if not has_audio(path):
        errors.append("مفيش مسار صوت في الفيديو.")
    mv = mean_volume(path)
    checks["mean_volume_db"] = mv
    if mv is None:
        errors.append("مش قادر أقيس مستوى الصوت.")
    elif mv < g["min_mean_volume_db"]:
        errors.append("الصوت واطي جدًا (متوسط %.1f dB)." % mv)

    tv = tail_max_volume(path)
    checks["tail_max_db"] = tv
    if tv is not None and tv < g["tail_silence_db"]:
        # بدون موسيقى، آخر ١.٥ ثانية سكوت طبيعي تحت الكارت الختامي — تحذير مش خطأ
        if (cfg.get("audio") or {}).get("music"):
            errors.append("آخر ١.٥ ثانية صامتة تقريبًا (%.1f dB)." % tv)

    rgb = last_frame_rgb(path)
    checks["last_frame_rgb"] = rgb
    if rgb is None:
        errors.append("مش قادر أقرا آخر إطار.")
    else:
        diff = max(abs(a - b) for a, b in zip(rgb, g["end_card_rgb"]))
        checks["end_card_diff"] = diff
        if diff > g["rgb_tolerance"]:
            errors.append("آخر إطار مش كارت النهاية (لون %s، الفرق %d)." % (str(rgb), diff))

    ref_key = "endcard_reference_%s" % kind
    ref_rel = g.get(ref_key) or g["endcard_reference"]
    from . import audiogate
    nf_errors, nf_checks = audiogate.check_noise_floor(path, cfg)
    checks.update(nf_checks)
    errors.extend(nf_errors)
    sc_errors, sc_checks = audiogate.check_splice_clicks(path, cfg)
    checks.update(sc_checks)
    errors.extend(sc_errors)
    sj_errors, sj_checks = audiogate.check_sample_jumps(path, cfg)
    checks.update(sj_checks)
    errors.extend(sj_errors)
    if content is not None:
        bounds = audiogate.join_boundaries(content)
        jj_errors, jj_checks = audiogate.check_join_jumps(path, bounds, cfg)
        checks.update(jj_checks)
        errors.extend(jj_errors)

    layout_errors, layout_checks = layoutgate.check(path, want[0], want[1])
    checks.update(layout_checks)
    errors.extend(layout_errors)

    reference = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))), "_video", ref_rel)
    ssim = endcard_ssim(path, reference)
    checks["endcard_ssim"] = ssim
    if ssim is None:
        errors.append("مقارنة الكارت الختامي بالقالب فشلت.")
    elif ssim < g["min_endcard_ssim"]:
        errors.append("الكارت الختامي مش مطابق للقالب (SSIM %.3f)." % ssim)

    return {"ok": not errors, "errors": errors, "checks": checks}
