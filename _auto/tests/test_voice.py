"""الصوت الرسمي: الموديل والصوت لازم ييجوا من الإعدادات، مش من مفتاح مش موجود."""
import json
import os

import llm
import video

AUTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_config_has_tts_model_and_voice_name():
    cfg = json.load(open(os.path.join(AUTO, "config.json"), encoding="utf-8"))
    assert cfg["models"]["tts"] == "gemini-3.8-flash-tts"
    assert cfg["voice"]["name"] == "Charon"
    assert cfg["voice"]["speed"] == 1
    proc = cfg["voice"]["processing"]
    assert proc["atempo"] == 0.85 and proc["lowpass_hz"] == 10000 and proc["peak_target"] == 0.75


def test_narrate_passes_configured_model_and_voice(tmp_path, monkeypatch):
    calls = []

    def fake_speak(text, path, model, voice):
        calls.append((text, model, voice))
        return path

    monkeypatch.setattr(llm, "speak", fake_speak)
    cfg = {"models": {"tts": "gemini-3.8-flash-tts"}, "voice": {"name": "Charon"}}
    script = {"beats": [{"sentence": "[[الأول]] سطر"}, {"sentence": ""}]}
    entries = video.narrate(script, cfg, "slug", str(tmp_path))
    assert calls == [("الأول سطر", "gemini-3.8-flash-tts", "Charon")]
    assert len(entries) == 1 and entries[0]["at"] == 0
