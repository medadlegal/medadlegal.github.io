"""التقويم الموسمي: مواضيع ليها وقت في السنة، محفوظة في ملف JSON.

مثال: مصاريف الدراسة في أغسطس/سبتمبر، الضرائب في يناير، الإيجارات مع بداية
العام الدراسي. الموسم بيزود درجة freshness من غير أي طلب خارجي.
"""
import datetime
import json
import os

from ..models import Candidate
from .base import Adapter


def load_calendar(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data.get("topics") or []


def active(calendar, today):
    """بيرجع العناصر اللي النهاردة جوّه نافذتها الزمنية."""
    out = []
    for item in calendar:
        start = item.get("start")
        end = item.get("end")
        try:
            s = datetime.date.fromisoformat(start)
            e = datetime.date.fromisoformat(end)
        except (TypeError, ValueError):
            continue
        if s <= today <= e:
            out.append(item)
    return out


class SeasonalAdapter(Adapter):
    name = "seasonal"
    label = "التقويم الموسمي"

    def fetch_candidates(self):
        path = self.cfg.get("file") or "seasonal_calendar.json"
        if not os.path.isabs(path):
            path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), path)
        today = self.cfg.get("_today") or datetime.date.today()
        if isinstance(today, str):
            today = datetime.date.fromisoformat(today)
        out = []
        for rank, item in enumerate(active(load_calendar(path), today), 1):
            title = item.get("title") or ""
            if not title:
                continue
            out.append(Candidate(
                title_ar=title, source=self.name, rank=rank, area=item.get("area"),
                signals={"season": item.get("id"), "window": [item.get("start"), item.get("end")],
                         "angle": item.get("angle")}))
        return out
