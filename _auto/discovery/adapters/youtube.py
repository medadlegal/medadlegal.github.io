"""YouTube Data API: فيديوهات قانونية مصرية بتشوف كتير في آخر ٣٠ يوم.

الحصة المجانية 10,000 وحدة في اليوم، والبحث الواحد بـ 100 وحدة. الإعدادات
بتحدد عدد الاستعلامات (3 كحد أقصى = 300 وحدة)، فمفيش أي اقتراب من الحد.
"""
import datetime

from ..models import Candidate
from .base import Adapter

SEARCH = "https://www.googleapis.com/youtube/v3/search"


class YouTubeAdapter(Adapter):
    name = "youtube"
    label = "YouTube Data API"

    def available(self):
        import os
        if not (os.environ.get("YOUTUBE_API_KEY") or self.cfg.get("api_key") or "").strip():
            return False, "YOUTUBE_API_KEY مش متظبط"
        return True, ""

    def fetch_candidates(self):
        import os
        key = (os.environ.get("YOUTUBE_API_KEY") or self.cfg.get("api_key") or "").strip()
        days = int(self.cfg.get("days", 30))
        max_q = int(self.cfg.get("max_queries", 3))
        region = self.cfg.get("region", "EG")
        lang = self.cfg.get("lang", "ar")
        published_after = (datetime.date.today() - datetime.timedelta(days=days)).isoformat() + "T00:00:00Z"
        out = []
        for query in (self.cfg.get("queries") or [])[:max_q]:
            url = ("%s?part=snippet&type=video&order=viewCount&maxResults=%d&regionCode=%s"
                   "&relevanceLanguage=%s&publishedAfter=%s&q=%s&key=%s"
                   % (SEARCH, int(self.cfg.get("max_results", 20)), region, lang,
                      published_after, self.http.quote(query), self.http.quote(key)))
            data = self.http.get_json(url, retries=0)
            for i, item in enumerate((data or {}).get("items") or [], 1):
                sn = item.get("snippet") or {}
                title = (sn.get("title") or "").strip()
                if not title:
                    continue
                out.append(Candidate(
                    title_ar=title, source=self.name, rank=i,
                    url="https://www.youtube.com/watch?v=%s" % ((item.get("id") or {}).get("videoId") or ""),
                    published_at=(sn.get("publishedAt") or "")[:10],
                    signals={"query": query, "channel": sn.get("channelTitle") or ""}))
        return out
