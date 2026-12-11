"""اختبار تكامل: من ورقة وقائع لملفين فيديو حقيقيين (طويل + Short) عبر كل البوابات.

بيشتغل لما MEDAD_RENDER_TESTS=1 لأنه بيرندر فعليًا بـChrome وffmpeg (دقيقة تقريبًا).
الصوت بديل (نغمة) عشان مفيش مفتاح Gemini في الاختبارات.
"""
import json
import os

import pytest

from longform import config as config_mod, factsheet, narration, stage

pytestmark = pytest.mark.skipif(os.environ.get("MEDAD_RENDER_TESTS") != "1",
                                reason="رندر حقيقي — شغّله بـ MEDAD_RENDER_TESTS=1")

AUTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FACT_IDS = ["labour-termination-justification-157", "labour-termination-illness-173",
            "labour-resignation-167"]


def test_produce_long_then_short(tmp_path):
    cfg = config_mod.load()
    cfg["script"]["words_per_second"] = 40      # البديل الصوتي قصير عشان الاختبار يخلص بسرعة
    cfg["long"].update(min_seconds=8, max_seconds=45, fps=12)
    cfg["short"].update(min_seconds=3, max_seconds=20, hook_max_seconds=6, fps=12)
    cfg["gates"].update(min_size_mb=0.05, min_endcard_ssim=0.5)

    sheet = factsheet.FactSheet.load(os.path.join(AUTO, "facts.json"), ids=FACT_IDS)
    script = json.load(open(os.path.join(AUTO, "longform", "fixtures", "notice-period-script.json"),
                            encoding="utf-8"))

    result = stage.produce("مدة الإخطار قبل إنهاء العقد", sheet, cfg=cfg, script=script,
                           speak=narration.silent_speak, out_root=str(tmp_path), date="2026-12-11",
                           generate_json=lambda *a, **k: {"notes": []})

    assert result["status"] == "ok", result["errors"]
    for key in ("long", "short"):
        assert os.path.exists(result[key]["file"]), key
    for name in ("cover_long.jpg", "cover_short.jpg", "script.json", "manifest.json",
                 "metadata.json", "report.json", "long_16x9.srt", "short_9x16.srt"):
        assert os.path.exists(os.path.join(result["out_dir"], name)), name
    assert result["gates"]["long"]["ok"] and result["gates"]["short"]["ok"]
    assert result["short"]["duration"] <= cfg["short"]["max_seconds"]


def test_bad_number_stops_before_any_render(tmp_path):
    cfg = config_mod.load()
    sheet = factsheet.FactSheet.load(os.path.join(AUTO, "facts.json"), ids=FACT_IDS)
    script = json.load(open(os.path.join(AUTO, "longform", "fixtures", "notice-period-script.json"),
                            encoding="utf-8"))
    script["sections"][2]["beats"][0]["sentence"] = "المادة مية وتسعة وسبعين بتقول كده."

    result = stage.produce("موضوع", sheet, cfg=cfg, script=script,
                           speak=narration.silent_speak, out_root=str(tmp_path), date="2026-12-11",
                           generate_json=lambda *a, **k: {"notes": []})
    assert result["status"] == "failed"
    assert any("مش في الوقائع" in e for e in result["errors"])
    assert not any(p.endswith(".mp4") for p in os.listdir(result["out_dir"]))
