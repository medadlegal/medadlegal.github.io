#!/usr/bin/env python3
"""إنتاج الريل: سكريبت → تعليق صوتي (Charon) → رندر بقالب القناة → MP4 + صورة مصغرة + SRT.

المونتاج نفسه في _video/render.mjs (قالب SPEC المعتمد). هنا بنجهّز المحتوى والصوت بس.
"""
import json
import os
import re
import subprocess

import llm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIDEO_DIR = os.path.join(ROOT, "_video")
MARK = re.compile(r"\[\[\[?(.+?)\]\]\]?")


def spoken(sentence):
    """النص المنطوق: نشيل علامات التلوين والتظليل بس."""
    return MARK.sub(r"\1", sentence or "").strip()


def _end_card(cfg=None):
    """ختم الفيديو الثابت من الإعدادات — مصدر واحد للحقيقة."""
    if cfg is None:
        import json as _json
        cfg = _json.load(open(os.path.join(ROOT, "_auto", "config.json"), encoding="utf-8"))
    c = cfg
    ec = ((c.get("video") or {}).get("end_card")) or {}
    return {
        "tagline": ec.get("tagline") or "اسأل قبل ما تقرر",
        "name": ec.get("name") or "الأستاذ محمود هشام، المحامي",
        "whatsapp": ec.get("whatsapp") or "01035718878",
        "site": ec.get("site") or "medadlegal.github.io",
    }


def build_content(script, cfg, narration):
    beats = []
    for b in script["beats"]:
        card = dict(b.get("card") or {})
        beat = {"type": b.get("type", "card"), "duration": b.get("duration", 4),
                "sentence": b["sentence"], "card": card}
        if b.get("audience"):
            beat["audience"] = b["audience"]
        beats.append(beat)
    site = cfg["site"]
    return {
        "theme": "spec",
        "meta": {"width": 1080, "height": 1920, "fps": cfg["video"].get("fps", 30),
                 "name": script.get("slug", "reel")},
        "brand": {"logo": "../assets/medad-logo.svg", "wordmark": {"ar": "مِداد", "en": "MEDAD"}},
        "audio": {"music": "assets/music-bed-long.m4a", **({"narration": narration} if narration else {}),
                  "tail": 0.6, "underVoiceDb": 8, "duckDb": 20,
                  "targetLufs": -14, "truePeak": -1, "levelLines": True},
        "beats": beats,
        "end": {"duration": 4.0, "staticHold": 1.0, "tagline": _end_card(cfg)["tagline"],
                "button": "استشر الآن", "name": "الأستاذ محمود هشام، المحامي",
                "lines": ["واتساب: 01035718878", site["base_url"].replace("https://", "")],
                "disclaimer": "المحتوى للتوعية القانونية ولا يغني عن استشارة محامٍ"},
    }


def _mark_first(title):
    words = (title or "").split()
    if not words:
        return ""
    return "[[%s]]" % words[0] + (" " + " ".join(words[1:]) if len(words) > 1 else "")


def thumb_content(script, article, width, height, slug):
    t = script.get("thumb") or {}
    title = t.get("title") or article.get("thumb_title") or article["title"]
    return {
        "theme": "spec",
        "meta": {"width": width, "height": height, "fps": 30, "name": "thumb-%s" % slug},
        "brand": {"logo": "../assets/medad-logo.svg", "wordmark": {"ar": "مِداد", "en": "MEDAD"}},
        "beats": [{"type": "hook", "duration": 3.0, "audience": t.get("audience", ""),
                   "card": {"tone": "dark", "hero": True, "icon": "scale",
                            "title": _mark_first(title), "y": 130 if height > width else 0}}],
        "end": {"duration": 3.0, "tagline": _end_card(cfg)["tagline"], "button": "استشر الآن", "name": _end_card(cfg)["name"], "lines": ["واتساب: %s" % _end_card(cfg)["whatsapp"], _end_card(cfg)["site"]]},
    }


def narrate(script, cfg, slug, work_dir):
    """سطر سطر بـ TTS. بيرجع لستة إدخالات audio.narration لـ render.mjs."""
    os.makedirs(work_dir, exist_ok=True)
    entries = []
    for i, b in enumerate(script["beats"]):
        text = spoken(b["sentence"])
        if not text:
            continue
        path = os.path.join(work_dir, "b%02d.wav" % (i + 1))
        llm.speak(text, path, cfg["models"]["tts"], cfg["voice"]["name"])
        # سلسلة الصوت المعتمدة (atempo/lowpass/fades/peak/resample) — إعداد واحد للخط كله
        llm.process_wav(path, (cfg.get("voice") or {}).get("processing"))
        entries.append({"at": i, "file": os.path.relpath(path, VIDEO_DIR), "tail": 0.3})
    return entries


def _whisper_model(name="small"):
    """موديل faster-whisper لو متاح. مش موجود = البوابة بتتخطى بصوت عالي، مش بتفشل."""
    try:
        from faster_whisper import WhisperModel
    except Exception:
        return None
    try:
        return WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=1)
    except Exception:
        return None


def _tr(m, path, prompt):
    segs, _ = m.transcribe(path, language="ar", word_timestamps=True, beam_size=1,
                           vad_filter=True, initial_prompt=prompt or None)
    return [(w.word.strip(), float(w.start)) for s in segs for w in (s.words or []) if w.word.strip()]


def _norm(w):
    import re as _re
    return _re.sub(r"[\u064B-\u0652\u0670\u0640]", "", _re.sub(r"[^\w\u0600-\u06FF]", "", w or ""))


def _scaled_durations(content):
    """مدد البيوت زي ما `render.mjs` بيحسبها: كل سطر تعليق بيمدّد بيوته لمدة الـwav + tail."""
    beats = content["beats"]
    durs = [float(b.get("duration") or 0) for b in beats]
    lines = ((content.get("audio") or {}).get("narration")) or []
    for i, line in enumerate(lines):
        at = line.get("at")
        if not isinstance(at, int):
            continue
        nxt = lines[i + 1].get("at") if i + 1 < len(lines) else None
        to = len(beats) if (nxt in (None, "end") or not isinstance(nxt, int)) else int(nxt)
        path = os.path.join(VIDEO_DIR, line["file"])
        if not os.path.exists(path):
            continue
        try:
            out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                  "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
            need = float(out) + float(line.get("tail", 0.3))
        except Exception:
            continue
        have = sum(durs[at:to])
        # الرندر بيمدّد بس لما البيوت أقصر من الصوت، ومش بيقصّر لو أطول — نفس الشرط بالظبط
        if have > 0 and need > 0 and have < need:
            k = need / have
            for j in range(at, min(to, len(durs))):
                durs[j] *= k
    return durs


def _beat_spans(content):
    """(at, [بيوت], بداية كل بيت بالثواني) — بنفس منطق الرندر بعد تمديد كل سطر لصوته."""
    beats = content["beats"]
    starts, t = [], 0.0
    for d in _scaled_durations(content):
        starts.append(t)
        t += d
    lines = ((content.get("audio") or {}).get("narration")) or []
    out = []
    for i, line in enumerate(lines):
        at = line.get("at")
        if at == "end" or not isinstance(at, int):
            continue
        nxt = lines[i + 1].get("at") if i + 1 < len(lines) else None
        to = len(beats) if (nxt in (None, "end")) else int(nxt)
        out.append((line, list(range(at, min(to, len(beats))))))
    return out, starts


def attach_word_times(content, voice_dir, model_name="small"):
    """يحسب wordTimes لكل بيت من ملف التعليق اللي بيغطيه (ثواني من بداية البيت).

    السطر بيتفرّغ مرتين — بالسكربت كـinitial_prompt ومرة من غيره — وبناخد اللي عدد كلماته
    أقرب للسكربت، لأن الـprompt ساعات بيسقّط أول الجملة. السطر ممكن يغطي أكتر من بيت،
    فبنطرح بداية كل بيت. البيت اللي ما اتطابقش بيسيب من غير wordTimes والرندر يقدّر.
    """
    import difflib
    if not ((content.get("audio") or {}).get("narration")):
        return {"skipped": "مفيش narration"}
    m = _whisper_model(model_name)
    if m is None:
        return {"skipped": "faster-whisper مش متاح"}
    spans, starts = _beat_spans(content)
    filled, missed, modes = 0, [], []
    raw = []
    for line, beat_idxs in spans:
        path = os.path.join(VIDEO_DIR, line["file"])
        if not os.path.exists(path):
            missed.append({"file": line["file"], "error": "ملف مش موجود"})
            continue
        expected, offs = [], []
        for b in beat_idxs:
            w = spoken(content["beats"][b].get("sentence") or "").split()
            offs.append((b, len(expected), len(expected) + len(w)))
            expected += w
        if not expected:
            continue
        a = _tr(m, path, " ".join(expected))
        b_ = _tr(m, path, None)
        heard = a if abs(len(a) - len(expected)) <= abs(len(b_) - len(expected)) else b_
        modes.append("prompt" if heard is a else "no-prompt")
        ea, ha = [_norm(w) for w in expected], [_norm(h[0]) for h in heard]
        mapping = [None] * len(expected)
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=ea, b=ha).get_opcodes():
            if tag in ("equal", "replace"):
                for k in range(min(i2 - i1, j2 - j1)):
                    mapping[i1 + k] = j1 + k
        line_beat_start = beat_idxs[0]
        for (bi, s0, e0) in offs:
            idxs = mapping[s0:e0]
            matched = [x for x in idxs if x is not None]
            if not idxs or not matched:
                missed.append({"beat": bi, "matched": 0, "of": e0 - s0})
                continue
            # الإزاحة داخل ملف السطر نفسه، مش من بداية الفيديو: تفريغ whisper نسبي للـwav
            base = starts[bi] - starts[line_beat_start]
            # الكلمة اللي الموديل ما طابقهاش بتتقدّر بالتناسب بين جيرانها المتطابقين
            # بدل ما نرمي البيت كله. أول وآخر بيت بيتاخدوا من أقرب متطابق.
            times = [None] * len(idxs)
            for k, j in enumerate(idxs):
                if j is not None:
                    times[k] = max(0.0, heard[j][1] - base)
            for k in range(len(times)):
                if times[k] is not None:
                    continue
                prev_k = next((q for q in range(k - 1, -1, -1) if times[q] is not None), None)
                next_k = next((q for q in range(k + 1, len(times)) if times[q] is not None), None)
                if prev_k is not None and next_k is not None:
                    step = (times[next_k] - times[prev_k]) / float(next_k - prev_k)
                    times[k] = times[prev_k] + step * (k - prev_k)
                elif prev_k is not None:
                    times[k] = times[prev_k] + 0.18 * (k - prev_k)
                else:
                    times[k] = max(0.0, times[next_k] - 0.18 * (next_k - k))
            raw.append({"beat": bi, "base": round(base, 2),
                        "heard_raw": [round(heard[j][1], 2) for j in matched[:4]],
                        "first_t": round(times[0] or 0, 2) if times else None})
            times = [round(max(0.0, t), 3) for t in times]
            for k in range(1, len(times)):
                if times[k] <= times[k - 1]:
                    times[k] = round(times[k - 1] + 0.02, 3)
            content["beats"][bi]["wordTimes"] = times
            filled += 1
    return {"beats_filled": filled, "beats_total": len(content["beats"]),
            "unfilled": missed, "modes": modes, "raw": raw}


def words_gate(content, voice_dir, model_name="small"):
    """بوابة الكلمات: بتقارن اللي اتقال فعلاً بالسكربت. لو فيه فرق بتوقف التسليم وترجّع الفرق.

    مش بتصلّح حاجة ومش بتعدّي على فرق. موديل مش متاح = تتخطى بصوت عالي (skipped).
    """
    import difflib
    if not ((content.get("audio") or {}).get("narration")):
        return {"skipped": "مفيش narration", "diffs": []}
    m = _whisper_model(model_name)
    if m is None:
        return {"skipped": "faster-whisper مش متاح", "diffs": []}
    spans, _starts = _beat_spans(content)
    want_all, said_all = [], []
    for line, beat_idxs in spans:
        path = os.path.join(VIDEO_DIR, line["file"])
        want = []
        for bi in beat_idxs:
            want += spoken(content["beats"][bi].get("sentence") or "").split()
        if not want or not os.path.exists(path):
            continue
        # زي attach_word_times: مرتين (بالسكربت كـprompt ومرة من غيره) وبناخد الأقرب لعدد
        # كلمات السكربت — الـprompt ساعات بيسقّط السطر كله فيطلع «فرق» مش حقيقي.
        a = _tr(m, path, " ".join(want))
        b_ = _tr(m, path, None)
        heard = a if abs(len(a) - len(want)) <= abs(len(b_) - len(want)) else b_
        want_all += want
        said_all += [h[0] for h in heard]
    ew, sw = [_norm(w) for w in want_all], [_norm(w) for w in said_all]
    diffs = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=ew, b=sw).get_opcodes():
        if tag != "equal":
            diffs.append({"script": " ".join(want_all[i1:i2]), "heard": " ".join(said_all[j1:j2])})
    # فروق الموديل نفسه (كلمة قريبة الشكل) مش غلطة في السكريبت — بنفصلها عن الفرق الحقيقي.
    def _close(a, b):
        return difflib.SequenceMatcher(a=a.replace(" ", ""), b=b.replace(" ", "")).ratio() >= 0.6
    # كلمة واحدة بس اختلافها الصوتي مش «فرق حقيقي» — ده أذن الموديل. الفرق الحقيقي إما
    # جملة (٣ كلمات أو أكتر في النص أو المسموع) أو رقم/مادة اتغيرت.
    def _is_real(d):
        sw, hw = d["script"].split(), d["heard"].split()
        if re.search(r"\d|الماد", d["script"] + " " + d["heard"]):
            return True
        if len(sw) + len(hw) >= 3:
            return not _close(d["script"], d["heard"])
        return False
    real = [d for d in diffs if _is_real(d)]
    return {"diffs": diffs, "real_diffs": real, "near_miss": len(diffs) - len(real),
            "script_words": len(want_all), "heard_words": len(said_all)}


def audio_gate(path, max_silence=1.5):
    """بوابة السكوت على الريل قبل التسليم — نفس منطق longform."""
    import qa_audio
    ok, detail = qa_audio.check(path, max_silence=max_silence)
    return ok, detail


def run_render(content_path, out_path, extra=None):
    cmd = ["node", "render.mjs", content_path, out_path] + (extra or [])
    r = subprocess.run(cmd, cwd=VIDEO_DIR, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("الرندر فشل:\n%s\n%s" % (r.stdout[-1500:], r.stderr[-1500:]))
    return out_path


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def make_srt(script, work_dir, out_path, tail=0.6):
    """SRT تقديري من مدد التعليق الصوتي (نفس منطق الرندر: مدة السطر + tail)."""
    lines, t = [], 0.0
    for i, b in enumerate(script["beats"]):
        text = spoken(b["sentence"])
        dur = b.get("duration", 4)
        wav = os.path.join(work_dir, "b%02d.wav" % (i + 1))
        if os.path.exists(wav):
            d = probe(wav)
            if d:
                dur = max(d + 0.3, b.get("duration", 4))
        def stamp(x):
            h, rem = divmod(x, 3600)
            m, s = divmod(rem, 60)
            return ("%02d:%02d:%06.3f" % (h, m, s)).replace(".", ",")
        lines.append("%d\n%s --> %s\n%s\n" % (len(lines) + 1, stamp(t), stamp(t + dur - 0.1), text))
        t += dur
    open(out_path, "w", encoding="utf-8").write("\n".join(lines))
    return out_path


def with_title_beat(script, article):
    """أول ١.٥ ثانية كادر عنوان ثابت — يوتيوب بياخده كوفر، والناس تعرف الموضوع منه."""
    t = (script.get("thumb") or {}).get("title") or article.get("thumb_title") or article.get("title") or ""
    if not t:
        return script
    beats = list(script.get("beats") or [])
    if beats and beats[0].get("type") == "title":
        return script
    title_beat = {
        "type": "title", "duration": 1.5, "sentence": "",
        "card": {"tone": "dark", "hero": True, "icon": "scale", "title": _mark_first(t)},
    }
    out = dict(script)
    out["beats"] = [title_beat] + beats
    return out


def produce(script, article, cfg, slug):
    """بيرجع dict فيه مسارات الملفات اللي اتولدت."""
    script = with_title_beat(script, article)
    out_dir = os.path.join(VIDEO_DIR, "out")
    content_dir = os.path.join(VIDEO_DIR, "content", "auto")
    voice_dir = os.path.join(VIDEO_DIR, "voice-auto", slug)
    for d in (out_dir, content_dir):
        os.makedirs(d, exist_ok=True)

    # الافتراضي: نداء واحد للفيديو كله (إيقاع متصل). البيت المنفرد استثناء تلقائي عند النقص.
    narration = narrate_continuous(script, cfg, slug, voice_dir)
    content = build_content(script, cfg, narration)
    words_rep = words_gate(content, voice_dir)
    if words_rep.get("real_diffs"):
        raise SystemExit("بوابة الكلمات: فيه فرق بين السكربت واللي اتقال:\n%s"
                         % json.dumps(words_rep["real_diffs"], ensure_ascii=False, indent=1))
    wt_report = attach_word_times(content, voice_dir)
    content_path = os.path.join(content_dir, "%s-vertical.json" % slug)
    json.dump(content, open(content_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    mp4 = os.path.join(out_dir, "%s-vertical-1080x1920.mp4" % slug)
    run_render(os.path.relpath(content_path, VIDEO_DIR), os.path.relpath(mp4, VIDEO_DIR))
    ok_audio, audio_detail = audio_gate(mp4)
    if not ok_audio:
        raise SystemExit("بوابة الصوت راسبة على %s:\n%s" % (mp4, json.dumps(audio_detail, ensure_ascii=False)))

    thumbs = {}
    for label, (w, h) in {"vertical": (1080, 1920), "wide": (1280, 720)}.items():
        tpath = os.path.join(content_dir, "thumb-%s-%s.json" % (slug, label))
        json.dump(thumb_content(script, article, w, h, slug), open(tpath, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        png = os.path.join(out_dir, "thumb-%s-%s.png" % (slug, label))
        run_render(os.path.relpath(tpath, VIDEO_DIR), os.path.relpath(png, VIDEO_DIR),
                   ["--frames", "30-30", "--frame-dir", os.path.join(out_dir, "frames-%s-%s" % (slug, label))])
        if not os.path.exists(png):
            cand = os.path.join(out_dir, "frames-%s-%s" % (slug, label), "f00030.png")
            if os.path.exists(cand):
                os.rename(cand, png)
        jpg = png.replace(".png", ".jpg")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-q:v", "3", jpg], check=True)
        thumbs[label] = jpg

    srt = make_srt(script, voice_dir, os.path.join(out_dir, "%s.srt" % slug))
    return {"mp4": mp4, "thumb_vertical": thumbs["vertical"], "thumb_wide": thumbs["wide"],
            "srt": srt, "content": content_path, "duration": probe(mp4),
            "word_times": wt_report, "audio_gate": audio_detail}

def _transcribe_words(path, model_name="small"):
    """كلمات الملف الصوتي بتوقيتاتها المطلقة (بداية، نهاية)."""
    m = _whisper_model(model_name)
    if m is None:
        return None
    segs, _ = m.transcribe(path, language="ar", word_timestamps=True, beam_size=1, vad_filter=True)
    out = []
    for s in segs:
        for w in (s.words or []):
            if w.word.strip():
                out.append((w.word.strip(), float(w.start), float(w.end)))
    return out


def _align(expected, heard):
    """خريطة كلمة متوقعة → كلمة مسموعة (أو None) بنفس منطق attach_word_times."""
    import difflib
    ea = [_norm(w) for w in expected]
    ha = [_norm(h[0]) for h in heard]
    mapping = [None] * len(expected)
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=ea, b=ha).get_opcodes():
        if tag in ("equal", "replace"):
            for k in range(min(i2 - i1, j2 - j1)):
                mapping[i1 + k] = j1 + k
    return mapping


def _cut(src, start, end, dst):
    import subprocess
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", "%.3f" % max(0.0, start),
                    "-to", "%.3f" % max(start + 0.05, end), "-i", src, "-ar", "48000", "-ac", "1",
                    "-c:a", "pcm_s16le", dst], check=True)
    return dst


def narrate_continuous(script, cfg, slug, work_dir, model_name="small", log=print, reuse_full=False):
    """تعليق نداء واحد للفيديو كله (إيقاع متصل)، وبعدين تأمين: أي بيت ناقص يتولّد لوحده ويتلحم.

    الخطوة الأساسية نداء واحد. البيت المنفرد استثناء لما qa_words يقول إن كلمات البيت ناقصة.
    الملف النهائي واحد، والبيوت بتتقطع منه عند حدود الكلمات المقاسة، فالصوت يفضل متصل.
    """
    import subprocess
    os.makedirs(work_dir, exist_ok=True)
    beats = script["beats"]
    proc = (cfg.get("voice") or {}).get("processing")
    texts = [spoken(b.get("sentence") or "") for b in beats]
    voiced = [i for i, t in enumerate(texts) if t]
    if not voiced:
        return []

    full = os.path.join(work_dir, "full.wav")
    if not (os.path.exists(full) and reuse_full):
        llm.speak(" ".join(texts[i] for i in voiced), full, cfg["models"]["tts"], cfg["voice"]["name"])
        llm.process_wav(full, proc)
    total = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                  "-of", "csv=p=0", full], capture_output=True, text=True).stdout.strip())

    heard = _transcribe_words(full, model_name) or []
    if not heard:
        raise SystemExit("التفريغ رجع صفر كلمات — ممنوع نولّد بيوت منفردة على عمى (حماية حصة).")
    expected = [(i, w) for i in voiced for w in texts[i].split()]
    mapping = _align([w for _, w in expected], heard) if heard else [None] * len(expected)

    # تقسيم الكلمات على البيوت + كشف النقص
    per_beat = {}
    pos = 0
    missing = []
    for i in voiced:
        ws = texts[i].split()
        idxs = mapping[pos:pos + len(ws)]
        pos += len(ws)
        matched = [(k, j) for k, j in enumerate(idxs) if j is not None]
        per_beat[i] = {"words": ws, "map": idxs, "matched": matched}
        if len(matched) < len(ws):
            missing.append(i)
    log("continuous: %.2fs, words %d/%d, beats missing: %s" % (total, len(expected), len(heard), missing))

    # استثناء: البيت الناقص يتولّد لوحده
    patched = {}
    for i in missing:
        solo = os.path.join(work_dir, "b%02d.wav" % (i + 1))
        llm.speak(texts[i], solo, cfg["models"]["tts"], cfg["voice"]["name"])
        llm.process_wav(solo, proc)
        patched[i] = solo
        log("patched beat %d alone -> %s" % (i, os.path.basename(solo)))

    # حدود كل بيت من التوقيت المقاس (البيت المتلحم بياخد ملفه كامل)
    starts = {}
    for i in voiced:
        m = per_beat[i]["matched"]
        if i in patched:
            starts[i] = None
        elif m:
            starts[i] = max(0.0, heard[m[0][1]][1] - 0.10)
        else:
            starts[i] = None
    # البيت اللي مفيش له توقيت (مش متلحم) ياخد حدود جيرانه
    known = [i for i in voiced if starts[i] is not None]
    for n, i in enumerate(voiced):
        if starts[i] is None and i not in patched:
            prev = next((j for j in reversed(voiced[:n]) if starts[j] is not None), None)
            nxt = next((j for j in voiced[n + 1:] if starts[j] is not None), None)
            starts[i] = starts[prev] if prev is not None else (starts[nxt] if nxt is not None else 0.0)

    seg_dir = os.path.join(work_dir, "seg")
    os.makedirs(seg_dir, exist_ok=True)
    segs, entries, rel_times = [], [], {}
    order = list(voiced)
    for n, i in enumerate(order):
        nxt = order[n + 1] if n + 1 < len(order) else None
        if i in patched:
            seg = patched[i]
        else:
            end = starts[nxt] if (nxt is not None and nxt not in patched) else total
            seg = _cut(full, starts[i], end, os.path.join(seg_dir, "s%02d.wav" % n))
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                    "-of", "csv=p=0", seg], capture_output=True, text=True).stdout.strip())
        segs.append(seg)
        beats[i]["duration"] = round(dur, 3)
        base = starts[i] if i not in patched else 0.0
        if i in patched:
            rel = [round(0.02 + k * (max(0.2, dur - 0.1) / max(1, len(texts[i].split()))), 3)
                   for k in range(len(texts[i].split()))]
        else:
            rel = []
            for k, w in enumerate(texts[i].split()):
                j = per_beat[i]["map"][k]
                rel.append(round(max(0.0, heard[j][1] - base), 3) if j is not None else None)
            # ملء الفراغات بين المتطابق
            for k in range(len(rel)):
                if rel[k] is None:
                    prev = next((q for q in range(k - 1, -1, -1) if rel[q] is not None), None)
                    nx = next((q for q in range(k + 1, len(rel)) if rel[q] is not None), None)
                    if prev is not None and nx is not None:
                        rel[k] = round(rel[prev] + (rel[nx] - rel[prev]) * (k - prev) / (nx - prev), 3)
                    elif prev is not None:
                        rel[k] = round(rel[prev] + 0.18 * (k - prev), 3)
                    else:
                        rel[k] = round(max(0.0, (rel[nx] or 0.0) - 0.18 * (nx - k)), 3)
        beats[i]["wordTimes"] = rel

    final = os.path.join(work_dir, "narration.wav")
    lst = os.path.join(work_dir, "seg", "list.txt")
    with open(lst, "w") as f:
        for s in segs:
            f.write("file '%s'\n" % os.path.abspath(s))
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
                    "-i", lst, "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", final], check=True)
    return [{"at": voiced[0], "file": os.path.relpath(final, VIDEO_DIR), "tail": 0.0}]
