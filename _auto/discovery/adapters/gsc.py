"""Google Search Console: استعلامات ظهرت كتير واتنقرت قليل في آخر ٢٨ يوم.

دي أقوى إشارة على «الناس بتدور على ده ومش لاقية عندنا رد». محتاجة وصول للموقع:
إما service account مضاف كـ user على الـ property، أو refresh token بصلاحية
webmasters.readonly. لو مفيش وصول، المصدر بيتخطى ويسجل السبب.
"""
import datetime
import json
import os

from ..models import Candidate
from .base import Adapter

API = "https://searchconsole.googleapis.com/webmasters/v3/sites/%s/searchAnalytics/query"
TOKEN_URL = "https://oauth2.googleapis.com/token"
SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"


def _service_account_token(info, http):
    """توكن من service account: توقيع JWT بـ RS256 (محتاج google-auth)."""
    try:
        from google.auth.transport.requests import Request
        from google.oauth2 import service_account
    except ImportError as e:
        raise RuntimeError("google-auth مش متثبت — شغّل pip install -r _auto/requirements.txt") from e
    creds = service_account.Credentials.from_service_account_info(info, scopes=[SCOPE])
    creds.refresh(Request())
    return creds.token


def _refresh_token_token(client_id, client_secret, refresh_token, http):
    body = ("client_id=%s&client_secret=%s&refresh_token=%s&grant_type=refresh_token"
            % (http.quote(client_id), http.quote(client_secret), http.quote(refresh_token)))
    raw = http.post_form(TOKEN_URL, body)
    token = (raw or {}).get("access_token")
    if not token:
        raise RuntimeError("جوجل مرجّعتش توكن — راجع refresh token والصلاحية webmasters.readonly")
    return token


class GscAdapter(Adapter):
    name = "gsc"
    label = "Google Search Console"

    @property
    def site(self):
        return (self.cfg.get("site") or os.environ.get("GSC_SITE") or "").strip()

    def available(self):
        if not self.site:
            return False, "GSC_SITE مش متظبط (رابط الموقع في Search Console)"
        if not self._credentials():
            return False, "مفيش وصول لـ Search Console (GSC_SERVICE_ACCOUNT_JSON أو GSC_REFRESH_TOKEN)"
        return True, ""

    def _credentials(self):
        sa = (os.environ.get("GSC_SERVICE_ACCOUNT_JSON") or "").strip()
        if sa:
            return ("service_account", sa)
        rt = (os.environ.get("GSC_REFRESH_TOKEN") or "").strip()
        cid = (os.environ.get("GOOGLE_CLIENT_ID") or os.environ.get("YT_CLIENT_ID") or "").strip()
        sec = (os.environ.get("GOOGLE_CLIENT_SECRET") or os.environ.get("YT_CLIENT_SECRET") or "").strip()
        if rt and cid and sec:
            return ("refresh_token", (cid, sec, rt))
        return None

    def token(self):
        kind, payload = self._credentials()
        if kind == "service_account":
            info = json.loads(payload)
            return _service_account_token(info, self.http)
        cid, sec, rt = payload
        return _refresh_token_token(cid, sec, rt, self.http)

    def fetch_candidates(self):
        days = int(self.cfg.get("days", 28))
        rows = int(self.cfg.get("row_limit", 50))
        min_imp = float(self.cfg.get("min_impressions", 30))
        max_ctr = float(self.cfg.get("max_ctr", 0.03))
        end = self.cfg.get("_today") or datetime.date.today()
        if isinstance(end, str):
            end = datetime.date.fromisoformat(end)
        start = end - datetime.timedelta(days=days)
        body = {
            "startDate": start.isoformat(),
            "endDate": end.isoformat(),
            "dimensions": ["query"],
            "rowLimit": rows,
            "type": "web",
        }
        url = API % self.http.quote(self.site)
        data = self.http.post_json(url, body, headers={"Authorization": "Bearer %s" % self.token()})
        out = []
        for i, row in enumerate((data or {}).get("rows") or [], 1):
            keys = row.get("keys") or []
            query = (keys[0] if keys else "").strip()
            imp = float(row.get("impressions") or 0)
            ctr = float(row.get("ctr") or 0)
            pos = float(row.get("position") or 0)
            # فرصة = ظهور عالي ونقر قليل: عندنا صفحة بتظهر ومحدش بيدوس
            if imp < min_imp or ctr > max_ctr:
                continue
            out.append(Candidate(
                title_ar=query, source=self.name, rank=i,
                signals={"impressions": int(imp), "ctr": round(ctr, 4),
                         "position": round(pos, 1), "days": days}))
        return out
