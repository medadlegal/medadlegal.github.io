"""بوابات السكريبت: البنية، الأرقام، المواد، العبارات الممنوعة، التاريخ، جملة المسؤولية."""
import copy
import json
import os

import pytest

from longform import config as config_mod, factsheet, gates

AUTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FACT_IDS = ["labour-termination-justification-157", "labour-termination-illness-173",
            "labour-resignation-167"]


@pytest.fixture(scope="module")
def cfg():
    return config_mod.load()


@pytest.fixture(scope="module")
def sheet():
    return factsheet.FactSheet.load(os.path.join(AUTO, "facts.json"), ids=FACT_IDS)


@pytest.fixture
def script():
    with open(os.path.join(AUTO, "longform", "fixtures", "notice-period-script.json"), encoding="utf-8") as f:
        return json.load(f)


def run(script, sheet, cfg):
    result = gates.run_script_gates(script, sheet, cfg)
    result["errors"].extend(gates.check_blocklist(script, config_mod.blocklist(cfg))[0])
    result["ok"] = not result["errors"]
    return result


def test_fixture_passes_every_script_gate(script, sheet, cfg):
    result = run(script, sheet, cfg)
    assert result["ok"], result["errors"]


def test_invented_article_is_rejected(script, sheet, cfg):
    bad = copy.deepcopy(script)
    bad["sections"][2]["beats"][0]["sentence"] = "المادة مية وتسعة وسبعين بتقول كده."
    result = run(bad, sheet, cfg)
    assert not result["ok"]
    assert any("مش في الوقائع" in e for e in result["errors"])


def test_invented_duration_is_rejected(script, sheet, cfg):
    bad = copy.deepcopy(script)
    bad["sections"][5]["beats"][2]["sentence"] = "وجهة العمل عندها تلاتين يوم ترد فيها على الاستقالة."
    result = run(bad, sheet, cfg)
    assert not result["ok"]
    assert any("تلاتين" in e for e in result["errors"])


def test_blocked_phrase_is_rejected(script, sheet, cfg):
    bad = copy.deepcopy(script)
    bad["sections"][0]["beats"][0]["sentence"] = "هتكسب القضية من غير محامي."
    result = run(bad, sheet, cfg)
    assert not result["ok"]
    assert any("عبارة ممنوعة" in e for e in result["errors"])


def test_missing_disclaimer_is_rejected(script, sheet, cfg):
    bad = copy.deepcopy(script)
    bad["sections"][-1]["beats"][1]["sentence"] = "شكرًا على المتابعة."
    bad["sections"][-1]["beats"][1]["card"]["title"] = "شكرًا"
    result = run(bad, sheet, cfg)
    assert not result["ok"]
    assert any("جملة المسؤولية" in e for e in result["errors"])


def test_missing_as_of_line_is_rejected(script, sheet, cfg):
    bad = copy.deepcopy(script)
    bad["sections"][-1]["beats"][0]["sentence"] = "المعلومات دي صح وخلاص."
    bad["sections"][-1]["beats"][0]["card"]["title"] = "تنبيه"
    result = run(bad, sheet, cfg)
    assert not result["ok"]
    assert any("لحد تاريخ" in e for e in result["errors"])


def test_point_count_out_of_range_is_rejected(script, sheet, cfg):
    bad = copy.deepcopy(script)
    bad["sections"] = [s for s in bad["sections"] if s["id"] not in ("point-3", "point-4", "point-5")]
    result = run(bad, sheet, cfg)
    assert not result["ok"]
    assert any("عدد النقاط" in e for e in result["errors"])


def test_steps_count_out_of_range_is_rejected(script, sheet, cfg):
    bad = copy.deepcopy(script)
    steps = [s for s in bad["sections"] if s["kind"] == "steps"][0]
    steps["beats"] = steps["beats"][:1]
    result = run(bad, sheet, cfg)
    assert not result["ok"]
    assert any("الخطوات العملية" in e for e in result["errors"])


def test_section_not_linked_to_any_fact_is_rejected(script, sheet, cfg):
    bad = copy.deepcopy(script)
    bad["sections"][2]["fact_ids"] = []
    result = run(bad, sheet, cfg)
    assert not result["ok"]
    assert any("مش مربوط بأي واقعة" in e for e in result["errors"])


def test_fact_sheet_rejects_missing_fields(tmp_path):
    path = tmp_path / "facts.json"
    path.write_text(json.dumps({"facts": [{"id": "x", "topic": "t"}]}, ensure_ascii=False),
                    encoding="utf-8")
    with pytest.raises(SystemExit):
        factsheet.FactSheet.load(str(path))


def test_fact_sheet_rejects_unknown_id():
    with pytest.raises(SystemExit):
        factsheet.FactSheet.load(os.path.join(AUTO, "facts.json"), ids=["nope"])
