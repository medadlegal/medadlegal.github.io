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


RMS_FRAME_RE = re.compile(r"lavfi\.astats\.Overall\.RMS_level=(-?[0-9.]+|-inf)")


def noise_floor(path, percentile=10):
    """أرضية الضوضاء: المستوى في أهدأ ١٠٪ من الفريمات.

    بيرجع (dB, عدد الفريمات). -inf بيتحسب كـ -120.
    """
    r = _run(["ffmpeg", "-hide_banner", "-i", path, "-af",
              "astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level:file=-",
              "-f", "null", "-"])
    values = []
    for m in RMS_FRAME_RE.finditer(r.stdout or ""):
        v = m.group(1)
        values.append(-120.0 if v == "-inf" else float(v))
    if not values:
        return None, 0
    values.sort()
    idx = max(0, int(len(values) * percentile / 100.0) - 1)
    return round(values[idx], 1), len(values)


def check_noise_floor(path, cfg):
    """بوابة: أرضية الضوضاء في أهدأ ١٠٪ لازم تبقى -55dB أو أهدى."""
    limit = float((cfg.get("gates") or {}).get("min_noise_floor_db", -55))
    floor, frames = noise_floor(path)
    if floor is None:
        return ["مش قادر أقيس أرضية الضوضاء."], {}
    checks = {"noise_floor_db": floor, "noise_floor_frames": frames, "noise_floor_limit": limit}
    if floor > limit:
        return ["أرضية الضوضاء %.1f dB أعلى من الحد %.1f — فيه دوشة في السكتات." % (floor, limit)], checks
    return [], checks


def clicks(path, threshold=0.35, sample_rate=48000):
    """كاشف كليك: قفزات عينة-لعينة أكبر من الحد. بيرجع (عدد الكليكات، أكبر قفزة)."""
    import array
    import subprocess as _sp
    r = _sp.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sample_rate),
                 "-f", "s16le", "-"], capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return None, None
    pcm = array.array("h")
    pcm.frombytes(r.stdout[: len(r.stdout) // 2 * 2])
    limit = int(threshold * 32767)
    count, biggest, prev = 0, 0, None
    for v in pcm:
        if prev is not None:
            d = abs(v - prev)
            if d > biggest:
                biggest = d
            if d > limit:
                count += 1
        prev = v
    return count, round(biggest / 32767.0, 3)


def check_clicks(path, cfg):
    """بوابة: صفر كليكات في الصوت."""
    g = cfg.get("gates") or {}
    threshold = float(g.get("click_threshold", 0.35))
    allowed = int(g.get("max_clicks", 0))
    count, biggest = clicks(path, threshold)
    if count is None:
        return ["مش قادر أقرا الصوت لكشف الكليكات."], {}
    checks = {"clicks": count, "max_sample_jump": biggest, "click_threshold": threshold}
    if count > allowed:
        return ["فيه %d كليك في الصوت (أكبر قفزة %.2f) — لازم صفر." % (count, biggest)], checks
    return [], checks


def check_joins(path, boundaries, cfg, window=0.04):
    """بوابة الكليك عند نقاط الوصل بس: قفزة عينة-لعينة كبيرة قرب بداية/نهاية مقطع = كليك.

    الكلام الطبيعي فيه قفزات كتير، فمش بنعد كل قفزة في الفيديو؛ بنبص على اللحظات
    اللي بتتلزق فيها ملفات الصوت ورا بعضها.
    """
    import array
    import subprocess as _sp
    g = cfg.get("gates") or {}
    threshold = float(g.get("click_threshold", 0.25))
    sr = 48000
    r = _sp.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return ["مش قادر أقرا صوت الفيديو لكشف الكليكات."], {}
    pcm = array.array("h")
    pcm.frombytes(r.stdout[: len(r.stdout) // 2 * 2])
    limit = int(threshold * 32767)
    span = int(window * sr)
    found = []
    for b in boundaries:
        center = int(float(b) * sr)
        lo, hi = max(1, center - span), min(len(pcm) - 1, center + span)
        biggest = 0
        for i in range(lo, hi):
            d = abs(pcm[i] - pcm[i - 1])
            if d > biggest:
                biggest = d
        if biggest > limit:
            found.append({"at": round(float(b), 3), "jump": round(biggest / 32767.0, 3)})
    checks = {"join_points": len(boundaries), "join_clicks": len(found),
              "worst_join_jump": max([f["jump"] for f in found], default=0.0)}
    if found:
        return ["فيه %d كليك عند نقاط الوصل (أوحش قفزة %.2f عند %.2f ثانية)."
                % (len(found), checks["worst_join_jump"], found[0]["at"])], checks
    return [], checks


def join_boundaries(content):
    """لحظات بداية ونهاية كل مقطع صوت في الفيديو، من محتوى الرندر نفسه."""
    out, t = [], 0.0
    entries = (content.get("audio") or {}).get("narration") or []
    beats = content.get("beats") or []
    by_at = {e["at"]: e for e in entries}
    for i, beat in enumerate(beats):
        if i in by_at:
            out.append(round(t, 3))
        t += float(beat.get("duration") or 0)
        if i in by_at:
            out.append(round(t, 3))
        t += float(by_at[i].get("tail") or 0) if i in by_at else 0.0
    return out


def check_splice_clicks(path, cfg, silence_window=0.05, silent_level=0.02):
    """كليك الوصل = قفزة عينة-لعينة كبيرة بعد سكوت قصير. الكلام العادي مش كده.

    بيدور على أي قفزة أكبر من الحد وبتبقى الخمسين مللي اللي قبلها ساكتة تقريبًا —
    دي بالظبط لحظة ما ملف صوت بيتلزق في التالي.
    """
    import array
    import subprocess as _sp
    g = cfg.get("gates") or {}
    threshold = float(g.get("click_threshold", 0.25))
    sr = 48000
    r = _sp.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return ["مش قادر أقرا صوت الفيديو لكشف الكليكات."], {}
    pcm = array.array("h")
    pcm.frombytes(r.stdout[: len(r.stdout) // 2 * 2])
    limit = int(threshold * 32767)
    win = int(silence_window * sr)
    quiet = int(silent_level * 32767)
    hits = []
    prev = pcm[0] if pcm else 0
    for i in range(1, len(pcm)):
        cur = pcm[i]
        d = cur - prev
        if d > limit or -d > limit:
            lo = max(0, i - win)
            window = pcm[lo:i]
            if window and max(abs(v) for v in window) <= quiet:
                hits.append({"at": round(i / sr, 3), "jump": round(abs(d) / 32767.0, 3)})
        prev = cur
    checks = {"splice_clicks": len(hits),
              "worst_splice_jump": max([h["jump"] for h in hits], default=0.0)}
    if hits:
        return ["فيه %d كليك عند نقاط الوصل (أوحش قفزة %.2f عند %.2f ثانية)."
                % (len(hits), checks["worst_splice_jump"], hits[0]["at"])], checks
    return [], checks


def _s16(path, sr=48000):
    """عيّنات s16 أحادية القناة بمعدل sr، أو None لو الملف مقروءش."""
    import array
    import subprocess as _sp
    r = _sp.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return None
    pcm = array.array("h")
    pcm.frombytes(r.stdout[: len(r.stdout) // 2 * 2])
    return pcm


def check_sample_jumps(path, cfg, sr=48000):
    """بوابة القطع على مستوى العيّنة: أقصى فرق بين عيّنتين متتاليتين + عدّاد الفروق الشاذة.

    ده الفحص اللي بيقيس اللي المستشار بيسمعه. الفحص القديم (كليك بعد سكوت) كان
    أعمى عن الضوضاء اللي بتيجي جوه الكلام، زي ميتاداتا C2PA اللي كانت بتتقرا كصوت.
    """
    g = cfg.get("gates") or {}
    max_allowed = int(g.get("max_sample_jump", 15000))
    disc = int(g.get("discontinuity_threshold", 27000))
    allowed = int(g.get("max_discontinuities", 0))
    pcm = _s16(path, sr)
    if pcm is None:
        return ["مش قادر أقرا الصوت لفحص القطع."], {}
    biggest, at, over = 0, 0.0, 0
    for i in range(1, len(pcm)):
        d = abs(pcm[i] - pcm[i - 1])
        if d > biggest:
            biggest, at = d, i / float(sr)
        if d > disc:
            over += 1
    checks = {"max_sample_jump": biggest, "max_sample_jump_at": round(at, 3),
              "max_sample_jump_limit": max_allowed, "discontinuities": over,
              "discontinuity_threshold": disc}
    if over > allowed:
        return ["فيه %d قطع في الصوت (فرق أكبر من %d، أوحشها %d عند %.2f ثانية)."
                % (over, disc, biggest, at)], checks
    if biggest > max_allowed:
        return ["أقصى فرق بين عيّنتين %d عند %.2f ثانية (الحد %d)."
                % (biggest, at, max_allowed)], checks
    return [], checks


def check_join_jumps(path, boundaries, cfg, sr=48000, join_window=0.025, local_window=0.3):
    """بوابة نقاط الوصل: فرق شاذ عند الوصلة مقارنة بمتوسط الفرق في نفس المنطقة.

    مش بنعدّ كليكات، بنقارن: لو الفرق عند الوصلة أكبر من متوسط الفرق حواليها
    بـjoin_jump_ratio مرة، يبقى الوصلة بايظة.
    """
    g = cfg.get("gates") or {}
    limit = float(g.get("join_jump_ratio", 8.0))
    min_jump = int(g.get("join_jump_min", 1500))
    pcm = _s16(path, sr)
    if pcm is None:
        return ["مش قادر أقرا الصوت لفحص نقاط الوصل."], {}
    jw = max(2, int(join_window * sr))
    lw = max(jw + 1, int(local_window * sr))
    rows, errors = [], []
    for b in boundaries:
        i = int(float(b) * sr)
        lo, hi = max(1, i - jw), min(len(pcm), i + jw)
        if hi - lo < 2:
            continue
        join_max = max(abs(pcm[k] - pcm[k - 1]) for k in range(lo, hi))
        alo, ahi = max(1, i - lw), min(len(pcm), i + lw)
        local = sorted(abs(pcm[k] - pcm[k - 1]) for k in range(alo, ahi)
                       if k < lo or k >= hi)
        med = local[len(local) // 2] if local else 0
        ratio = round(join_max / float(med or 1), 1)
        rows.append({"at": round(float(b), 3), "join_max": join_max,
                     "local_median": med, "ratio": ratio})
        if ratio > limit and join_max > min_jump:
            errors.append("الوصلة عند %.2f ثانية فيها فرق شاذ (%d مقابل متوسط %d، النسبة %.1f)."
                          % (float(b), join_max, med, ratio))
    return errors, {"joins": rows, "join_jump_ratio_limit": limit}
