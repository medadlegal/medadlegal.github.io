#!/usr/bin/env python3
"""عدّاد طلبات Gemini اليومي المجمّع على كل المفاتيح، مع تصفير مع ريسِت الحصة."""
import datetime
import json
import os

STATE = os.environ.get("MEDAD_QUOTA_STATE", "/tmp/medad-quota.json")
PER_KEY = 20  # حصة Free tier لكل مفتاح في اليوم


def quota_day():
    """يوم الحصة بتوقيت المحيط الهادي (UTC-8) — نفس وقت ريسِت جوجل."""
    now = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=8)
    return now.date().isoformat()


def _load():
    try:
        d = json.load(open(STATE, encoding="utf-8"))
    except Exception:
        d = {}
    if d.get("day") != quota_day():
        d = {"day": quota_day(), "used": 0}
    return d


def used():
    return int(_load().get("used") or 0)


def add(n=1):
    d = _load()
    d["used"] = int(d.get("used") or 0) + n
    try:
        json.dump(d, open(STATE, "w", encoding="utf-8"))
    except Exception:
        pass
    return d["used"]


def keys_count():
    n = 0
    for name in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3"):
        if (os.environ.get(name) or "").strip():
            n += 1
    return max(n, 1)


def remaining():
    return max(0, keys_count() * PER_KEY - used())


def summary():
    return "طلبات اليوم: %d مستخدمة، %d متبقية (من %d)." % (used(), remaining(), keys_count() * PER_KEY)
