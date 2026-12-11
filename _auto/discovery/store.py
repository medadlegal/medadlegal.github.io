"""السجل: topic_log و needs_facts في Supabase، ومحلي كبديل للتجارب.

الكتابة بمفتاح service من GitHub Secrets. لو المفتاح مش موجود أو الشبكة وقعت،
بنكتب في ملف محلي بدل ما نوقف الخط — والسجل بيقول إن ده حصل.
"""
import datetime
import json
import os

from . import net


class Store:
    def __init__(self, url=None, key=None, fallback_dir=None, http=None, log=print):
        self.url = (url or os.environ.get("SUPABASE_URL") or "").rstrip("/")
        self.key = (key or os.environ.get("SUPABASE_SERVICE_KEY") or "").strip()
        self.http = http or net
        self.log = log
        self.fallback_dir = fallback_dir or os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "state")
        self.errors = []

    @property
    def enabled(self):
        return bool(self.url and self.key)

    def _headers(self, extra=None):
        h = {"apikey": self.key, "Authorization": "Bearer %s" % self.key,
             "Content-Type": "application/json"}
        h.update(extra or {})
        return h

    def _local_path(self, table):
        return os.path.join(self.fallback_dir, "%s.json" % table)

    def _local_append(self, table, row):
        os.makedirs(self.fallback_dir, exist_ok=True)
        path = self._local_path(table)
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = []
        if not isinstance(data, list):
            data = []
        data.append(row)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)

    def _local_all(self, table):
        try:
            with open(self._local_path(table), encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def insert(self, table, row):
        """إدخال صف. بيرجع "supabase" أو "local"."""
        if self.enabled:
            try:
                self.http.post_json("%s/rest/v1/%s" % (self.url, table), row,
                                    headers=self._headers({"Prefer": "return=minimal"}),
                                    retries=0)
                return "supabase"
            except Exception as e:
                self.errors.append("%s: %s" % (table, e))
                self.log("[store] Supabase مش رادّ (%s) — بنكتب محلي." % e)
        self._local_append(table, row)
        return "local"

    def select(self, table, query="select=*"):
        if self.enabled:
            try:
                return self.http.get_json("%s/rest/v1/%s?%s" % (self.url, table, query),
                                          headers=self._headers(), retries=0) or []
            except Exception as e:
                self.errors.append("%s: %s" % (table, e))
        return self._local_all(table)

    def recent_topic_titles(self, days=30, today=None):
        """عناوين المواضيع اللي اتاختارت في آخر N يوم — لمنع التكرار."""
        today = today or datetime.date.today()
        if isinstance(today, str):
            today = datetime.date.fromisoformat(today)
        cutoff = (today - datetime.timedelta(days=days)).isoformat()
        rows = self.select("topic_log", "select=topic,chosen_at&order=chosen_at.desc&limit=200")
        out = set()
        for row in rows or []:
            if not isinstance(row, dict):
                continue
            when = str(row.get("chosen_at") or "")[:10]
            if when and when >= cutoff and row.get("topic"):
                out.add(row["topic"])
        return out

    def update_topic(self, slug, fields):
        """تحديث صف في topic_log بعد النشر (status, article_url, video_url)."""
        if not self.enabled:
            return False
        try:
            self.http.patch_json("%s/rest/v1/topic_log?slug=eq.%s" % (self.url, slug), fields,
                                 headers=self._headers({"Prefer": "return=minimal"}), retries=0)
            return True
        except Exception as e:
            self.errors.append("topic_log: %s" % e)
            return False

    def record_topic(self, entry):
        row = {
            "topic": entry.get("topic"),
            "slug": entry.get("slug"),
            "area": entry.get("area"),
            "score": entry.get("score"),
            "scores": entry.get("scores") or {},
            "sources": entry.get("sources") or [],
            "bucket": entry.get("bucket"),
            "chosen_at": entry.get("chosen_at") or datetime.datetime.now().isoformat(timespec="seconds"),
            "status": entry.get("status") or "chosen",
            "article_url": entry.get("article_url"),
            "video_url": entry.get("video_url"),
        }
        return self.insert("topic_log", row)

    def record_needs_facts(self, entry, existing=None):
        """needs_facts: صف واحد لكل موضوع، times_seen بيزيد."""
        topic = entry.get("topic") or ""
        rows = existing if existing is not None else self.select(
            "needs_facts", "select=id,topic,times_seen&limit=500")
        found = None
        for row in rows or []:
            if isinstance(row, dict) and row.get("topic") == topic:
                found = row
                break
        if found and found.get("id") is not None and self.enabled:
            try:
                self.http.patch_json(
                    "%s/rest/v1/needs_facts?id=eq.%s" % (self.url, found["id"]),
                    {"times_seen": int(found.get("times_seen") or 1) + 1,
                     "score": entry.get("score"), "reason": entry.get("reason")},
                    headers=self._headers({"Prefer": "return=minimal"}), retries=0)
                return "supabase"
            except Exception as e:
                self.errors.append("needs_facts: %s" % e)
        row = {
            "topic": topic,
            "area": entry.get("area"),
            "score": entry.get("score"),
            "reason": entry.get("reason"),
            "sources": entry.get("sources") or [],
            "first_seen": entry.get("first_seen") or datetime.date.today().isoformat(),
            "times_seen": 1,
        }
        return self.insert("needs_facts", row)
