"""إعداد الاختبارات: المسارات، والنسخ الوهمية للشبكة والموديل والسجل."""
import json
import os
import sys

import pytest

TESTS = os.path.dirname(os.path.abspath(__file__))
AUTO = os.path.dirname(TESTS)
if AUTO not in sys.path:
    sys.path.insert(0, AUTO)


@pytest.fixture
def cfg():
    with open(os.path.join(AUTO, "config.json"), encoding="utf-8") as f:
        data = json.load(f)
    data["discovery"] = dict(data.get("discovery") or {})
    data["discovery"]["enabled"] = True
    return data


@pytest.fixture
def facts():
    with open(os.path.join(AUTO, "facts.json"), encoding="utf-8") as f:
        return json.load(f)["facts"]


@pytest.fixture
def store(tmp_path):
    from discovery.store import Store
    return Store(url="", key="", fallback_dir=str(tmp_path / "state"), log=lambda *_: None)


class FakeHttp:
    """طبقة شبكة مزيفة: كل URL ليه رد مسجل."""

    def __init__(self, responses=None, errors=None):
        self.responses = responses or {}
        self.errors = errors or {}
        self.calls = []

    def _pick(self, url):
        for key, value in self.responses.items():
            if key in url:
                return value
        raise RuntimeError("مفيش رد مسجل لـ %s" % url)

    def get_json(self, url, timeout=None, headers=None, retries=1):
        self.calls.append(("get_json", url))
        for key, err in self.errors.items():
            if key in url:
                raise err
        return self._pick(url)

    def get_text(self, url, timeout=None, headers=None, retries=1):
        self.calls.append(("get_text", url))
        for key, err in self.errors.items():
            if key in url:
                raise err
        return self._pick(url)

    def post_json(self, url, body, headers=None, timeout=None, retries=1):
        self.calls.append(("post_json", url, body))
        for key, err in self.errors.items():
            if key in url:
                raise err
        return self._pick(url)

    def patch_json(self, url, body, headers=None, timeout=None, retries=1):
        self.calls.append(("patch_json", url, body))
        return {}

    def post_form(self, url, body, timeout=None):
        self.calls.append(("post_form", url))
        return self._pick(url)

    @staticmethod
    def quote(text):
        import urllib.parse
        return urllib.parse.quote(str(text), safe="")


class FakeLlm:
    """موديل مزيف: بيرجّع درجات جاهزة أو JSON فاسد بعدد مرات محدد."""

    def __init__(self, scores=None, bad_times=0, payload=None, by_title=None):
        self.scores = scores or {}
        self.bad_times = bad_times
        self.payload = payload
        self.by_title = by_title
        self.calls = 0
        self.prompts = []

    def generate_json(self, prompt, model, temperature=0.2, tries=2):
        self.calls += 1
        self.prompts.append(prompt)
        if self.calls <= self.bad_times:
            return {"scores": "مش أرقام"}
        if self.payload is not None:
            return self.payload
        if self.by_title:
            import re
            rows = []
            for line in prompt.splitlines():
                m = re.match(r"^(\d+)\) (.+?) \|", line)
                if not m:
                    continue
                i, title = int(m.group(1)), m.group(2)
                sc = {"demand": 1, "gap": 1, "freshness": 1, "lead_value": 1}
                for key, value in self.by_title.items():
                    if key in title:
                        sc = value
                        break
                rows.append(dict({"i": i}, **sc))
            return {"scores": rows}
        rows = []
        for i in range(1, 200):
            if i in self.scores:
                rows.append(dict({"i": i}, **self.scores[i]))
        return {"scores": rows}


class FakeQuota:
    def __init__(self, remaining_value=50):
        self.value = remaining_value
        self.used_count = 0

    def remaining(self):
        return self.value

    def used(self):
        return self.used_count

    def add(self, n=1):
        self.used_count += n
        return self.used_count


class FakeAdapter:
    """Adapter بسيط بيرجّع قايمة جاهزة، أو بيفشل عن قصد."""

    def __init__(self, name, items=None, fail=False, label=None):
        self.name = name
        self.label = label or name
        self.items = items or []
        self.fail = fail
        self.warnings = []

    def run(self):
        if self.fail:
            return [], "المصدر وقع (اختبار)"
        return list(self.items), ""

import os as _os
import tempfile as _tempfile

# كل الاختبارات بتشتغل على عدّاد حصة معزول ومليان — مش على عدّاد الماكينة الحقيقي
_os.environ.setdefault("MEDAD_QUOTA_STATE", _os.path.join(_tempfile.mkdtemp(prefix="quota-"), "q.json"))
