"""وقائع مش نافذة (ملغاة/تاريخية/usable=false) بتتشال قبل السكريبت، وأرقامها مش مسموحة."""
import json
import os

import pytest

from longform import factsheet, gates, numbers

AUTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

OLD = {
    "id": "rent-old-ceiling", "area": "realestate", "topic": "سقف الزيادة القديم",
    "article": "7", "law": "قانون الإيجار القديم رقم 136 لسنة 1981",
    "text": "الزيادة السنوية 7 في المية على الأجرة القانونية.",
    "source": "الجريدة الرسمية", "source_url": "https://example.test/old",
    "source_date": "1981-07-31", "last_reviewed": "2026-12-11", "status": "ملغى",
}
NEW = {
    "id": "rent-new-rule", "area": "realestate", "topic": "قاعدة الإيجار الجديدة",
    "article": "5", "law": "قانون رقم 164 لسنة 2025",
    "text": "يعمل بأحكام هذا القانون اعتبارا من اليوم التالي لتاريخ نشره.",
    "source": "الجريدة الرسمية", "source_url": "https://example.test/new",
    "source_date": "2025-11-20", "last_reviewed": "2026-12-11", "status": "نافذ",
}


def write(tmp_path, facts):
    path = tmp_path / "facts.json"
    path.write_text(json.dumps({"facts": facts}, ensure_ascii=False), encoding="utf-8")
    return str(path)


def test_old_status_is_excluded(tmp_path):
    sheet = factsheet.FactSheet.load(write(tmp_path, [OLD, NEW]))
    assert sheet.ids == ["rent-new-rule"]
    assert ("rent-old-ceiling", "ملغى") in sheet.excluded


def test_usable_false_is_excluded(tmp_path):
    fact = dict(NEW, id="x", usable=False)
    sheet = factsheet.FactSheet.load(write(tmp_path, [fact, NEW]))
    assert sheet.ids == ["rent-new-rule"]


def test_asking_for_an_excluded_fact_by_id_fails(tmp_path):
    with pytest.raises(SystemExit):
        factsheet.FactSheet.load(write(tmp_path, [OLD, NEW]), ids=["rent-old-ceiling"])


def test_excluded_fact_numbers_are_not_allowed(tmp_path):
    sheet = factsheet.FactSheet.load(write(tmp_path, [OLD, NEW]))
    allowed = numbers.allowed_values(sheet.number_source_text())
    assert 164 in allowed and 2025 in allowed
    assert 136 not in allowed and 1981 not in allowed


def test_script_cannot_cite_an_excluded_fact(tmp_path):
    from longform import config as config_mod
    sheet = factsheet.FactSheet.load(write(tmp_path, [NEW]))
    script = json.load(open(os.path.join(AUTO, "longform", "fixtures", "notice-period-script.json"),
                            encoding="utf-8"))
    script["sections"][2]["fact_ids"] = ["rent-old-ceiling"]
    result = gates.run_script_gates(script, sheet, config_mod.load())
    assert not result["ok"]
    assert any("مش موجودة أو مش نافذة" in e for e in result["errors"])
