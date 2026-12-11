"""كل Adapter على ردود مسجلة (mock) — من غير أي شبكة حقيقية."""
import json

from conftest import FakeHttp
from discovery.adapters.autocomplete import AutocompleteAdapter
from discovery.adapters.gsc import GscAdapter
from discovery.adapters.rss import RssAdapter, parse_feed
from discovery.adapters.seasonal import SeasonalAdapter, active
from discovery.adapters.trends import TrendsAdapter
from discovery.adapters.youtube import YouTubeAdapter

GOOGLE_SUGGEST = json.dumps(["عقوبة الشيك", [
    "عقوبة الشيك بدون رصيد", "هل يجوز صيام رجب", "عقوبة الشيك في القانون المصري"], [], {}])

YT_SEARCH = {"items": [
    {"id": {"videoId": "aaa"}, "snippet": {"title": "عقوبة الشيك بدون رصيد في مصر",
                                           "publishedAt": "2026-12-01T10:00:00Z",
                                           "channelTitle": "قناة قانون"}},
    {"id": {"videoId": "bbb"}, "snippet": {"title": "أكلات مصرية",
                                           "publishedAt": "2026-12-02T10:00:00Z",
                                           "channelTitle": "مطبخ"}},
]}

RSS_XML = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>نقابة المحامين</title>
<item><title>تعديل قانون المحاماة أمام مجلس النواب</title>
<link>https://example.test/a</link><pubDate>Thu, 10 Dec 2026 08:00:00 +0200</pubDate></item>
<item><title>مباراة الأهلي والزمالك تنتهي بالتعادل</title>
<link>https://example.test/b</link><pubDate>Thu, 10 Dec 2026 09:00:00 +0200</pubDate></item>
</channel></rss>"""

GSC_ROWS = {"rows": [
    {"keys": ["عقوبة الشيك بدون رصيد"], "impressions": 900, "ctr": 0.004, "position": 14.2},
    {"keys": ["مداد للمحاماة"], "impressions": 400, "ctr": 0.2, "position": 1.1},
    {"keys": ["كلمة قليلة"], "impressions": 3, "ctr": 0.0, "position": 40.0},
]}


def test_autocomplete_filters_non_legal_and_dedupes():
    http = FakeHttp({"suggestqueries.google.com": GOOGLE_SUGGEST})
    adapter = AutocompleteAdapter({"seeds": ["عقوبة الشيك"], "pause_seconds": 0}, http)
    items = adapter.fetch_candidates()
    titles = [i.title_ar for i in items]
    assert "عقوبة الشيك بدون رصيد" in titles
    assert "هل يجوز صيام رجب" not in titles
    assert len(titles) == len(set(titles))


def test_autocomplete_survives_broken_endpoint():
    http = FakeHttp({}, errors={"suggestqueries": RuntimeError("اتغير شكله")})
    adapter = AutocompleteAdapter({"seeds": ["عقوبة"], "pause_seconds": 0}, http)
    assert adapter.fetch_candidates() == []
    assert adapter.warnings


def test_youtube_uses_quota_budget_and_skips_noise():
    http = FakeHttp({"youtube/v3/search": YT_SEARCH})
    adapter = YouTubeAdapter({"queries": ["أ", "ب", "ج", "د"], "max_queries": 2}, http)
    items = adapter.fetch_candidates()
    assert len([c for c in http.calls if "youtube/v3/search" in c[1]]) == 2
    assert items[0].url.endswith("aaa")


def test_youtube_unavailable_without_key(monkeypatch):
    monkeypatch.delenv("YOUTUBE_API_KEY", raising=False)
    adapter = YouTubeAdapter({"queries": ["أ"]}, FakeHttp({}))
    ok, why = adapter.available()
    assert ok is False and "YOUTUBE_API_KEY" in why


def test_rss_marks_new_law_and_drops_sports():
    http = FakeHttp({"example.test": RSS_XML})
    adapter = RssAdapter({"feeds": [{"name": "نقابة", "url": "https://example.test/feed"}]}, http)
    items = adapter.fetch_candidates()
    assert len(items) == 1
    assert items[0].is_new_law is True
    assert "قانون" in items[0].title_ar


def test_rss_cleans_long_news_titles():
    from discovery.adapters.rss import clean_title
    assert clean_title("قانون جديد لمواجهة التهرب الضريبي.. كيف تستهدف الشركات") == \
        "قانون جديد لمواجهة التهرب الضريبي"
    assert clean_title("  تعديل قانون المحاماة  ") == "تعديل قانون المحاماة"


def test_parse_feed_minimal_without_feedparser(monkeypatch):
    import builtins
    real_import = builtins.__import__

    def fake_import(name, *a, **k):
        if name == "feedparser":
            raise ImportError("مش متاح")
        return real_import(name, *a, **k)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    rows = parse_feed(RSS_XML, "نقابة")
    assert len(rows) == 2
    assert rows[0][0].startswith("تعديل قانون")


def test_seasonal_window():
    adapter = SeasonalAdapter({"file": "seasonal_calendar.json", "_today": "2026-09-01"})
    items = adapter.fetch_candidates()
    assert items, "الموسم لازم يبقى شغال في سبتمبر"
    assert all(i.source == "seasonal" for i in items)


def test_seasonal_active_filters_by_date():
    import datetime
    cal = [{"id": "x", "title": "موضوع", "start": "2026-12-01", "end": "2026-12-10"}]
    assert active(cal, datetime.date(2026, 12, 5))
    assert not active(cal, datetime.date(2026, 12, 11))


def test_gsc_filters_opportunities(monkeypatch):
    monkeypatch.setenv("GSC_SITE", "https://medadlegal.github.io/")
    monkeypatch.setenv("GSC_REFRESH_TOKEN", "rt")
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "cid")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "sec")
    http = FakeHttp({"oauth2.googleapis.com": {"access_token": "tok"},
                     "searchAnalytics": GSC_ROWS})
    adapter = GscAdapter({"min_impressions": 30, "max_ctr": 0.03, "_today": "2026-12-11"}, http)
    items = adapter.fetch_candidates()
    assert [i.title_ar for i in items] == ["عقوبة الشيك بدون رصيد"]
    assert items[0].signals["impressions"] == 900


def test_gsc_unavailable_without_site(monkeypatch):
    monkeypatch.delenv("GSC_SITE", raising=False)
    ok, why = GscAdapter({}, FakeHttp({})).available()
    assert ok is False and "GSC_SITE" in why


def test_trends_disabled():
    adapter = TrendsAdapter({})
    assert adapter.enabled is False
    items, why = adapter.run()
    assert items == [] and "معطّل" in why
