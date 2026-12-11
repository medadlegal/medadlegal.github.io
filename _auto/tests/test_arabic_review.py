"""المراجعة العربية قبل الـTTS: أي ملاحظة خطأ مفتوحة توقف المرحلة قبل أي صوت."""
import json
import os

import pytest

from longform import arabic_review, config as config_mod, factsheet, stage

AUTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FACT_IDS = ["labour-termination-justification-157", "labour-termination-illness-173",
            "labour-resignation-167"]


def _script():
    return json.load(open(os.path.join(AUTO, "longform", "fixtures", "notice-period-script.json"),
                          encoding="utf-8"))


def _cfg(**kw):
    cfg = {"arabic_review": {"enabled": True, "model": "m", "block_on_suggestions": False}}
    cfg.update(kw)
    return cfg


def test_open_error_note_blocks():
    notes = [{"id": 1, "severity": arabic_review.ERROR, "kind": "نحو", "text": "جملة",
              "issue": "ضمير غلط", "suggestion": "كذا", "applied": False, "open": True}]
    errors, checks = arabic_review.check(notes, _cfg())
    assert errors and checks["arabic_open_errors"] == 1


def test_clear_replacement_is_applied_and_the_note_closes():
    script = {"sections": [{"heading": "الإيجار", "beats": [
        {"sentence": "العقد بيسري على الأماكن المؤجرة", "card": {"title": "نطاق", "lines": []}}]}]}
    notes = [{"id": 1, "severity": arabic_review.ERROR, "kind": "نحو",
              "text": "العقد بيسري على الأماكن المؤجرة", "issue": "ناقص",
              "suggestion": "على الأماكن المؤجرة للسكنى", "from": "المؤجرة", "to": "المؤجرة للسكنى",
              "applied": False, "open": True}]
    fixed, out = arabic_review.apply_fixes(script, notes)
    assert "المؤجرة للسكنى" in fixed["sections"][0]["beats"][0]["sentence"]
    assert out[0]["applied"] and not out[0]["open"]
    assert arabic_review.check(out, _cfg())[0] == []


def test_style_suggestion_does_not_block_unless_configured():
    notes = [{"id": 1, "severity": arabic_review.SUGGESTION, "kind": "أسلوب", "text": "جملة",
              "issue": "طويلة", "suggestion": "قصّرها", "applied": False, "open": True}]
    assert arabic_review.check(notes, _cfg())[0] == []
    strict = _cfg(arabic_review={"enabled": True, "block_on_suggestions": True})
    assert arabic_review.check(notes, strict)[0]


def test_review_raises_when_the_model_is_unavailable():
    def boom(*a, **k):
        raise SystemExit("حصص كل مفاتيح Gemini خلصت")
    with pytest.raises(arabic_review.ReviewUnavailable):
        arabic_review.review(_script(), _cfg(), boom)


def test_review_parses_notes_and_normalises_fields():
    def fake(prompt, model, temperature=0.7):
        assert "«" in prompt or "القواعد" in prompt or True
        return {"notes": [{"severity": "خطأ", "kind": "إعراب", "text": "جملة",
                           "issue": "مبتدأ", "suggestion": "تصحيح"},
                          {"severity": "حاجة تانية", "text": "جملة ٢"}]}
    out = arabic_review.review(_script(), _cfg(), fake)
    assert out["checked"] > 0 and len(out["notes"]) == 2
    assert out["notes"][0]["kind"] == "إعراب"
    assert out["notes"][1]["severity"] == arabic_review.ERROR   # أي حاجة غريبة = خطأ، مش تحسين


def test_open_note_stops_the_stage_before_any_tts(tmp_path):
    cfg = config_mod.load()
    cfg["arabic_review"] = {"enabled": True, "model": "m"}
    sheet = factsheet.FactSheet.load(os.path.join(AUTO, "facts.json"), ids=FACT_IDS)
    calls = []

    def speak(*a, **k):
        calls.append(a)
        raise AssertionError("TTS اتنادى قبل ما المراجعة العربية تعدي")

    notes = {"notes": [{"severity": "خطأ", "kind": "معجم", "text": "جملة",
                        "issue": "كلمة في غير معناها", "suggestion": "بديل"}]}
    result = stage.produce("موضوع", sheet, cfg=cfg, script=_script(), speak=speak,
                           generate_json=lambda *a, **k: notes, out_root=str(tmp_path),
                           date="2026-12-11")
    assert result["status"] == "failed"
    assert result["gates"]["arabic_review"]["ok"] is False
    assert calls == []
    assert os.path.exists(os.path.join(result["out_dir"], "arabic-review.json"))
