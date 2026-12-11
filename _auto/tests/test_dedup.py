"""منع التكرار: كلمتين قويتين مشتركتين على الأقل، والتشابه العالي، وملف التخطي."""
import json

import dedup


def _article(title, slug="x", date="2026-12-05"):
    return {"title": title, "slug": slug, "kind": "article", "date": date}


def _video(title, kind="youtube", date="2026-12-07"):
    return {"title": title, "slug": "", "kind": kind, "date": date}


def test_one_shared_strong_word_is_not_enough(monkeypatch):
    """«العمل» أو «الحقوق» لوحدها بتتكرر في مواضيع مختلفة — مش تغطية."""
    monkeypatch.setattr(dedup, "_article_titles", lambda: [
        _article("اتقبض عليك؟ 4 حقوق تكفلها لك المادة 54", "arrest-rights-egypt")])
    monkeypatch.setattr(dedup, "_videos", lambda: [
        _video("تعويض الفصل التعسفي في قانون العمل الجديد"),
        _video("الفصل التعسفي في قانون العمل ١٤ لسنة ٢٠٢٥: التعويض")])
    dup, why = dedup.covered("عقد العمل محدد المدة: الحقوق لما ينتهي أو يتجدد")
    assert dup is False, why


def test_two_shared_strong_words_block(monkeypatch):
    monkeypatch.setattr(dedup, "_article_titles", lambda: [
        _article("عقد الإيجار التجاري ومدة الإيجار في القانون", "rent")])
    monkeypatch.setattr(dedup, "_videos", lambda: [])
    dup, why = dedup.covered("عقد الإيجار التجاري: مدة الإيجار وإخطار المؤجر")
    assert dup is True
    assert "كلمات" in why


def test_high_similarity_blocks(monkeypatch):
    monkeypatch.setattr(dedup, "_article_titles", lambda: [])
    monkeypatch.setattr(dedup, "_videos", lambda: [
        _video("الخلع مش تنازل عن ولادك: الحضانة والنفقة بعد الخلع", "tiktok", "2026-12-09")])
    dup, _ = dedup.covered("الخلع مش تنازل عن ولادك: الحضانة والنفقة بعد الخلع")
    assert dup is True


def test_old_items_outside_window_do_not_block(monkeypatch):
    monkeypatch.setattr(dedup, "_article_titles", lambda: [])
    monkeypatch.setattr(dedup, "_videos", lambda: [
        _video("عقد الإيجار التجاري ومدة الإيجار في القانون", "youtube", "2025-01-01")])
    dup, _ = dedup.covered("عقد الإيجار التجاري: مدة الإيجار وإخطار المؤجر")
    assert dup is False


def test_skip_reason_reads_editable_file(tmp_path):
    p = tmp_path / "skips.json"
    p.write_text(json.dumps({"skips": [
        {"slug": "alimony-enforcement-egypt", "reason": "متغطي بمقال منشور"},
        "khul-egypt",
    ]}, ensure_ascii=False), encoding="utf-8")
    assert dedup.skip_reason("alimony-enforcement-egypt", str(p)) == "متغطي بمقال منشور"
    assert dedup.skip_reason("khul-egypt", str(p)) == ""
    assert dedup.skip_reason("other-slug", str(p)) is None


def test_skip_file_missing_means_no_skips(tmp_path):
    assert dedup.skips(str(tmp_path / "nope.json")) == {}
    assert dedup.skip_reason("anything", str(tmp_path / "nope.json")) is None


def test_repo_skip_file_covers_alimony():
    """الملف اللي في الريبو لازم يفضل فيه استثناء النفقة بقرار المستشار."""
    assert dedup.skip_reason("alimony-enforcement-egypt") is not None
