"""أرقام السكريبت: كل رقم لازم يكون موجود في الوقائع، سواء رقمي أو مكتوب بالحروف."""
import json
import os

import pytest

from longform import gates, numbers

AUTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXTURE = os.path.join(AUTO, "longform", "fixtures", "notice-period-script.json")


@pytest.mark.parametrize("text,expected", [
    ("المادة خمسة عشر يومًا", [15]),
    ("مدة الإخطار ثلاثة أشهر", [3]),
    ("شهرين إخطار", [2]),
    ("المادة 157 من قانون العمل", [157]),
    ("خمسين في المية من الحالات", [50]),
    ("مية وخمسة وعشرين جنيه", [125]),
    ("حداشر يوم", [11]),
])
def test_extracts_numbers_with_units(text, expected):
    assert [t["value"] for t in numbers.extract(text, "t")] == expected


@pytest.mark.parametrize("text", ["واحد من الناس لازم يعرف", "أحد المحامين قال كده", "كل حاجة تمام"])
def test_ignores_numbers_without_units(text):
    assert numbers.extract(text, "t") == []


def test_date_words_read_the_date_out_loud():
    words = numbers.date_words("2026-12-11")
    assert words == "أحد عشر ديسمبر ألفان وستة وعشرون"
    assert [t["value"] for t in numbers.extract("المعلومات صح لحد تاريخ " + words, "t")] == [11, 2026]


def test_allowed_values_come_from_the_fact_sheet_text():
    allowed = numbers.allowed_values("قانون رقم 14 لسنة 2025 — المادة 173 — قبل مضيّ خمسة عشر يوما")
    assert {14, 2025, 173, 15} <= allowed


def test_fixture_script_only_uses_numbers_from_the_fact_sheet():
    """اختبار حراسة: سكريبت المثال مبنى على وقائع 157 و173 و167 بس."""
    sys_sheet = os.path.join(AUTO, "facts.json")
    facts = json.load(open(sys_sheet, encoding="utf-8"))["facts"]
    wanted = {"labour-termination-justification-157", "labour-termination-illness-173",
              "labour-resignation-167"}
    text = "\n".join(str(f.get(k) or "") for f in facts if f["id"] in wanted
                     for k in ("article", "law", "text", "source_date", "last_reviewed"))
    allowed = numbers.allowed_values(text)
    script = json.load(open(FIXTURE, encoding="utf-8"))
    used = set()
    for section in script["sections"]:
        for beat in section["beats"]:
            blob = " ".join([beat["sentence"], gates.screen_text(beat)])
            used |= {t["value"] for t in numbers.extract(blob, section["id"])}
    assert used <= allowed, "أرقام في السكريبت مش في الوقائع: %s" % sorted(used - allowed)
