"""وقائع أحكام المحكمة الدستورية: تتعرض كحكم مش كمادة، والاقتباس منها بمرجع الحكم."""
import copy
import json
import os

import gates
import pipeline

AUTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

RULING = {
    "id": "rent-scc-2024-24-20-operative", "area": "realestate",
    "law": "المحكمة الدستورية العليا — الدعوى رقم 24 لسنة 20 قضائية \"دستورية\"، حكم بجلسة 9 نوفمبر 2024",
    "law_no": "24", "law_year": "2024", "article": "منطوق الحكم",
    "topic": "عدم دستورية ثبات الأجرة السنوية", "status": "حكم قضائي (نهائي)",
    "text": "حكمت المحكمة: أولًا: بعدم دستورية الفقرة الأولى من المادتين (1 و2) من القانون 136 لسنة 1981.",
    "source": "موقع المحكمة الدستورية العليا", "source_url": "https://www.sccourt.gov.eg/",
    "source_date": "2024-11-09", "last_reviewed": "2026-12-11", "usable": True,
}

LAW_FACT = {
    "id": "rent-136-rent-cap-1", "area": "realestate", "law": "قانون رقم 136 لسنة 1981",
    "law_no": "136", "law_year": "1981", "article": "1", "topic": "سقف الأجرة",
    "text": "لا يجوز أن تزيد الأجرة السنوية للأماكن المرخصة في غير الإسكان الفاخر عن 7% من قيمة الأرض والمباني.",
    "source": "مكتبة القوانين", "source_url": "https://example.test/", "source_date": "1981-08-01",
    "last_reviewed": "2026-12-11",
}


def test_facts_block_renders_ruling_as_ruling():
    block = pipeline.facts_block([RULING, LAW_FACT])
    assert "الحكم: المحكمة الدستورية العليا" in block
    assert "الجزء: منطوق الحكم" in block
    assert "القانون: قانون رقم 136 لسنة 1981" in block
    assert "المادة: 1" in block


def test_is_ruling():
    assert pipeline.is_ruling(RULING) is True
    assert pipeline.is_ruling(LAW_FACT) is False


def test_approved_case_numbers_come_from_rulings():
    nums = gates.approved_case_numbers([RULING, LAW_FACT])
    assert "24" in nums and "20" in nums and "2024" in nums
    assert "136" not in nums


def _article(body_text):
    filler = "كلام موثق عن الموضوع. " * 400
    return {"title": "الإيجار القديم وحكم الدستورية", "body_html": "<p>%s %s</p>" % (body_text, filler),
            "faq": [], "used_facts": [RULING["id"]]}


def _case_errors(errors):
    return [e for e in errors if ("حكم" in e and ("حكم/طعن" in e or "برقم" in e))]


def test_citing_the_ruling_is_allowed():
    art = _article("المحكمة الدستورية العليا — حكم رقم 24 لسنة 20 قضائية دستورية قضى بعدم دستورية ثبات الأجرة.")
    res = gates.check_article(art, [RULING, LAW_FACT], {"min_words": 850, "max_words": 1900})
    assert _case_errors(res["errors"]) == []


def test_invented_ruling_number_is_blocked():
    art = _article("المحكمة الدستورية العليا — حكم رقم 99 لسنة 20 قضائية دستورية قضى بعدم دستورية ثبات الأجرة.")
    res = gates.check_article(art, [RULING, LAW_FACT], {"min_words": 850, "max_words": 1900})
    assert _case_errors(res["errors"])


def test_load_facts_drops_unusable(monkeypatch, tmp_path):
    data = {"facts": [dict(LAW_FACT), dict(RULING, id="bad", usable=False)]}
    p = tmp_path / "facts.json"
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(pipeline, "HERE", str(tmp_path))
    ids = [f["id"] for f in pipeline.load_facts()]
    assert ids == ["rent-136-rent-cap-1"]


def test_repo_library_drops_the_unverified_2018_ruling():
    facts = pipeline.load_facts()
    assert not any(f.get("usable") is False for f in facts)
    assert not any(f["id"] == "rent-scc-2018-11-23-operative" for f in facts)
