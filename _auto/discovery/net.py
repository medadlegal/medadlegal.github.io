"""شبكة بسيطة بـ urllib: مهلة، إعادة محاولة واحدة، ورسالة خطأ عربية واضحة.

كل الـ Adapters بتستخدم الموديول ده، والاختبارات بتستبدله بكائن مزيف بنفس الواجهة.
"""
import json
import time
import urllib.error
import urllib.parse
import urllib.request

UA = "MedadDiscovery/1.0 (+https://medadlegal.github.io)"
TIMEOUT = 20


class HttpError(Exception):
    pass


def _open(url, data=None, headers=None, timeout=TIMEOUT):
    h = {"User-Agent": UA, "Accept-Language": "ar,en;q=0.8"}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise HttpError("HTTP %s من %s" % (e.code, urllib.parse.urlsplit(url).netloc))
    except urllib.error.URLError as e:
        raise HttpError("الشبكة مش واصلة لـ %s (%s)" % (urllib.parse.urlsplit(url).netloc, e.reason))


def get_text(url, timeout=TIMEOUT, headers=None, retries=1):
    last = None
    for attempt in range(retries + 1):
        try:
            return _open(url, None, headers, timeout).decode("utf-8", "replace")
        except HttpError as e:
            last = e
            if attempt < retries:
                time.sleep(2)
    raise last


def get_json(url, timeout=TIMEOUT, headers=None, retries=1):
    raw = get_text(url, timeout=timeout, headers=headers, retries=retries)
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise HttpError("الرد مش JSON من %s" % urllib.parse.urlsplit(url).netloc) from e


def post_json(url, body, headers=None, timeout=TIMEOUT, retries=1):
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    h = {"Content-Type": "application/json"}
    h.update(headers or {})
    last = None
    for attempt in range(retries + 1):
        try:
            raw = _open(url, data, h, timeout)
            if not raw.strip():
                return {}
            return json.loads(raw.decode("utf-8", "replace"))
        except HttpError as e:
            last = e
            if attempt < retries:
                time.sleep(2)
        except json.JSONDecodeError:
            return {}
    raise last


def patch_json(url, body, headers=None, timeout=TIMEOUT, retries=1):
    """PATCH بجسم JSON — لتحديث صف في Supabase."""
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    h = {"Content-Type": "application/json"}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=h, method="PATCH")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise HttpError("HTTP %s من %s" % (e.code, urllib.parse.urlsplit(url).netloc))
    except urllib.error.URLError as e:
        raise HttpError("الشبكة مش واصلة لـ %s (%s)" % (urllib.parse.urlsplit(url).netloc, e.reason))


def post_form(url, body, timeout=TIMEOUT):
    """POST بجسم form-urlencoded — لتجديد توكن OAuth."""
    data = body.encode("utf-8") if isinstance(body, str) else body
    raw = _open(url, data, {"Content-Type": "application/x-www-form-urlencoded"}, timeout)
    try:
        return json.loads(raw.decode("utf-8", "replace"))
    except json.JSONDecodeError as e:
        raise HttpError("رد غير مفهوم من %s" % urllib.parse.urlsplit(url).netloc) from e


def quote(q):
    return urllib.parse.quote(q, safe="")
