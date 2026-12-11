"""تسجيل المصادر: إضافة مصدر جديد = ملف جديد + سطر هنا."""
from .autocomplete import AutocompleteAdapter
from .gsc import GscAdapter
from .rss import RssAdapter
from .seasonal import SeasonalAdapter
from .trends import TrendsAdapter
from .youtube import YouTubeAdapter

ADAPTERS = [GscAdapter, AutocompleteAdapter, YouTubeAdapter, RssAdapter,
            SeasonalAdapter, TrendsAdapter]


def build(config, http, today):
    """بيبني نسخة من كل مصدر بإعداداته. المصادر المعطّلة بتفضل في القايمة."""
    out = []
    for cls in ADAPTERS:
        cfg = dict((config.get("sources") or {}).get(cls.name) or {})
        cfg.setdefault("enabled", cls.name != "trends")
        if cls.name == "autocomplete":
            cfg.setdefault("seeds", config.get("seeds") or [])
        cfg["_today"] = today
        out.append(cls(cfg, http))
    return out
