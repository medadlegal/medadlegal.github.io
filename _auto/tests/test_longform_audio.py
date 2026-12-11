"""الصوت المتصل: قسم واحد لكل طلب TTS، مفيش تقطيع بيت بيت، وبوابة استمرارية."""
import json
import os
import subprocess

import pytest

from longform import audiogate, narration, spelling

AUTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cfg(**kw):
    cfg = {"gemini": {"daily_request_limit": 20},
           "voice": {"model": "gemini-3.8-flash-tts", "name": "Charon",
                     "section_gap_seconds": 0.4, "max_requests_per_run": 10},
           "gates": {"max_silence_seconds": 1.5, "medium_silence_seconds": 0.6,
                     "max_medium_silences": 2, "min_rms_db": -45}}
    cfg.update(kw)
    return cfg


SCRIPT = {"sections": [
    {"id": "hook", "kind": "hook", "beats": [{"sentence": "كلمة كلمة كلمة"}, {"sentence": "كلمة كلمة"}]},
    {"id": "point-1", "kind": "point", "beats": [{"sentence": "كلمة كلمة كلمة كلمة"}]},
]}

DURATIONS = {"hook": 10.0, "point-1": 5.0}


def _speak(text, path, model, voice):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "wb").write(b"RIFF")


def test_one_tts_request_per_section_and_no_cutting(tmp_path):
    out = narration.narrate(SCRIPT, _cfg(), str(tmp_path), speak=_speak,
                            probe=lambda p: DURATIONS[os.path.basename(p).replace(".wav", "")])
    assert out["requests"] == 2
    assert len(out["sections"]) == 2
    # صوت كل بيت هو ملف القسم نفسه — مفيش ملفات مقطوعة
    for beat in out["beats"]:
        assert beat["file"] == out["sections"][0]["file"] or beat["file"] == out["sections"][1]["file"]
    # بيوت القسم الواحد مجموعها = مدة القسم بالظبط
    hook = [b for b in out["beats"] if b["section"] == "hook"]
    assert abs(sum(b["duration"] for b in hook) - 10.0) < 0.01
    point = [b for b in out["beats"] if b["section"] == "point-1"]
    assert abs(sum(b["duration"] for b in point) - 5.0) < 0.01


def test_entries_are_one_per_section_with_a_gap(tmp_path):
    out = narration.narrate(SCRIPT, _cfg(), str(tmp_path), speak=_speak,
                            probe=lambda p: DURATIONS[os.path.basename(p).replace(".wav", "")])
    assert [e["at"] for e in out["entries"]] == [0, 2]
    assert out["entries"][0]["tail"] == 0.4
    assert out["entries"][-1]["tail"] == 0.0
    assert abs(out["total"] - 15.4) < 0.01


def _wav(path, spec):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", spec,
                    "-ar", "24000", "-ac", "1", path], check=True)


def test_clean_section_passes(tmp_path):
    p = str(tmp_path / "clean.wav")
    _wav(p, "sine=frequency=220:duration=6")
    res = audiogate.check_sections([{"id": "hook", "file": p, "duration": 6.0}], _cfg())
    assert res["ok"], res["errors"]


def test_long_silence_inside_a_section_is_rejected(tmp_path):
    p = str(tmp_path / "cut.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error",
                    "-f", "lavfi", "-i", "sine=frequency=220:duration=2",
                    "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono:d=3",
                    "-f", "lavfi", "-i", "sine=frequency=220:duration=2",
                    "-filter_complex", "[0:a][1:a][2:a]concat=n=3:v=0:a=1",
                    "-ar", "24000", "-ac", "1", p], check=True)
    res = audiogate.check_sections([{"id": "hook", "file": p, "duration": 7.0}], _cfg())
    assert not res["ok"]
    assert any("سكوت" in e for e in res["errors"])


def test_spelling_fix_and_check():
    script = {"sections": [{"heading": "الإيجار القديم", "beats": [
        {"sentence": "الأماكن المؤجرة لغرض السكني", "card": {"title": "غير سكني", "lines": []}}]}],
        "thumb": {"title": "سكني"}}
    fixed = spelling.fix_script(script)
    assert spelling.check(fixed)[0] == []
    assert "سكنى" in fixed["sections"][0]["beats"][0]["sentence"]
    assert spelling.check(script)[0]


def test_short_is_independent_and_90_to_120_seconds():
    cfg = json.load(open(os.path.join(AUTO, "longform", "video_config.json"), encoding="utf-8"))
    assert cfg["short"]["min_seconds"] == 90 and cfg["short"]["max_seconds"] == 120
    assert cfg["short"].get("independent") is True
    assert cfg["short_script"]["max_words"] <= 340


# ===== القطع على مستوى العيّنة: المزوّد بيرجّع WAV فيه C2PA، والبوابة لازم تمسكه =====

def _wav_with_metadata(path, seconds=1.0, rate=24000):
    """WAV زي اللي المزوّد بيرجّعه: fmt + data + C2PA (ميتاداتا مش صوت)."""
    import math
    import struct
    n = int(seconds * rate)
    pcm = b"".join(struct.pack("<h", int(8000 * math.sin(2 * math.pi * 220 * i / rate)))
                   for i in range(n))
    meta = bytes(range(256)) * 4
    fmt = struct.pack("<HHIIHH", 1, 1, rate, rate * 2, 2, 16)
    body = b"WAVE" + b"fmt " + struct.pack("<I", len(fmt)) + fmt
    body += b"data" + struct.pack("<I", len(pcm)) + pcm
    body += b"C2PA" + struct.pack("<I", len(meta)) + meta
    open(path, "wb").write(b"RIFF" + struct.pack("<I", len(body)) + body)
    return pcm


def test_wav_payload_drops_metadata_and_keeps_only_audio(tmp_path):
    import llm
    p = str(tmp_path / "provider.wav")
    pcm = _wav_with_metadata(p)
    blob = open(p, "rb").read()
    payload, rate, channels, width = llm.wav_payload(blob)
    assert payload == pcm                      # الميتاداتا والهيدر مش داخلين في الصوت
    assert (rate, channels, width) == (24000, 1, 2)


def test_wav_payload_passes_raw_pcm_through():
    import llm
    raw = b"\x00\x01" * 100
    payload, rate, _, _ = llm.wav_payload(raw)
    assert payload == raw and rate == 24000


def test_sample_jump_gate_passes_clean_audio(tmp_path):
    p = str(tmp_path / "clean.wav")
    _wav(p, "sine=frequency=220:duration=2")
    errors, checks = audiogate.check_sample_jumps(p, _cfg())
    assert errors == [], (errors, checks)
    assert checks["discontinuities"] == 0


def _pcm_wav(path, samples, rate=48000):
    """WAV من عيّنات جاهزة، عشان القطع يبقى محسوب مش متروك لفلتر."""
    import struct
    pcm = b"".join(struct.pack("<h", max(-32768, min(32767, int(v)))) for v in samples)
    fmt = struct.pack("<HHIIHH", 1, 1, rate, rate * 2, 2, 16)
    body = b"WAVE" + b"fmt " + struct.pack("<I", len(fmt)) + fmt
    body += b"data" + struct.pack("<I", len(pcm)) + pcm
    open(path, "wb").write(b"RIFF" + struct.pack("<I", len(body)) + body)


def _flip_samples(rate=48000, seconds=2.0, amp=12000, fade=0):
    """نص موجة +amp ونصها -amp: من غير fade ده قطع كامل، ومع fade وصلة نضيفة."""
    n = int(rate * seconds)
    half = n // 2
    fade_n = int(rate * fade)
    out = []
    for i in range(n):
        v = amp if i < half else -amp
        if fade_n and half - fade_n <= i < half:
            v = amp * (half - i) / float(fade_n)
        elif fade_n and half <= i < half + fade_n:
            v = -amp * (i - half) / float(fade_n)
        out.append(v)
    return out


def test_sample_jump_gate_rejects_a_cut(tmp_path):
    p = str(tmp_path / "cut.wav")
    _pcm_wav(p, _flip_samples())
    errors, checks = audiogate.check_sample_jumps(p, _cfg())
    assert errors, checks
    assert checks["max_sample_jump"] >= 15000


def test_sample_jump_gate_counts_a_discontinuity(tmp_path):
    p = str(tmp_path / "bigcut.wav")
    _pcm_wav(p, _flip_samples(amp=16000))     # القفزة 32000 = فوق حد القطع
    errors, checks = audiogate.check_sample_jumps(p, _cfg())
    assert errors and checks["discontinuities"] >= 1


def test_join_gate_flags_a_hard_join_and_accepts_a_faded_one(tmp_path):
    hard = str(tmp_path / "hard.wav")
    soft = str(tmp_path / "soft.wav")
    _pcm_wav(hard, _flip_samples())
    _pcm_wav(soft, _flip_samples(fade=0.02))
    hard_err, hard_checks = audiogate.check_join_jumps(hard, [1.0], _cfg())
    soft_err, soft_checks = audiogate.check_join_jumps(soft, [1.0], _cfg())
    assert hard_err, hard_checks
    assert soft_err == [], soft_checks


def test_music_is_on_by_default_and_can_be_switched_off_per_video():
    """الموسيقى مفعّلة افتراضيًا (البيد المرجعي)، ومفتاح الإطفاء لكل فيديو من السكريبت."""
    from longform import render
    cfg = json.load(open(os.path.join(AUTO, "longform", "video_config.json"), encoding="utf-8"))
    assert cfg["audio"]["music"], "الموسيقى لازم تبقى مفعّلة افتراضيًا"
    assert render._music_for({"sections": []}) is render.MUSIC_DEFAULT
    assert render._audio_block(cfg)["music"] == cfg["audio"]["music"]
    off = render._music_for({"sections": [], "audio": {"music": None}})
    assert render._audio_block(cfg, off)["music"] is None
    other = render._music_for({"sections": [], "audio": {"music": "assets/other.m4a"}})
    assert render._audio_block(cfg, other)["music"] == "assets/other.m4a"
