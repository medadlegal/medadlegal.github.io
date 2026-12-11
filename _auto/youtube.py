#!/usr/bin/env python3
"""رفع الفيديو على يوتيوب + الصورة المصغرة + التعليق.

كل المفاتيح من GitHub Secrets: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.
مفيش أي مفتاح في الكود.

ملاحظة: يوتيوب مش بيسمح بتثبيت التعليق عن طريق الـ API، فالتعليق بيتكتب تلقائي،
وتثبيته بيحتاج ضغطة واحدة من المستشار من تطبيق يوتيوب.
"""
import datetime
import json
import os
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
API = "https://www.googleapis.com/youtube/v3"
EXPECTED_CHANNEL = "UCY9nOSRgOoha4Ivx5iQkPWg"  # قناة مِداد للمحاماة | MEDAD


def _env(name):
    v = (os.environ.get(name) or "").strip()
    if not v:
        raise SystemExit("مفتاح %s مش موجود في GitHub Secrets." % name)
    return v


def access_token():
    body = urllib.parse.urlencode({
        "client_id": _env("YT_CLIENT_ID"),
        "client_secret": _env("YT_CLIENT_SECRET"),
        "refresh_token": _env("YT_REFRESH_TOKEN"),
        "grant_type": "refresh_token",
    }).encode()
    req = urllib.request.Request(TOKEN_URL, data=body,
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())["access_token"]
    except urllib.error.HTTPError as e:
        raise SystemExit("يوتيوب رفض تجديد التوكن: %s %s" %
                         (e.code, e.read().decode()[:400]))


def _get_json(url, token):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def verify_channel(token):
    """يتأكد إن التوكن بيخص قناة مِداد. أي قناة تانية = وقف فورًا."""
    data = _get_json(API + "/channels?part=snippet&mine=true", token)
    items = data.get("items") or []
    if not items:
        raise SystemExit("التوكن مش مربوط بأي قناة يوتيوب — وقفت الرفع.")
    cid = items[0].get("id")
    if cid != EXPECTED_CHANNEL:
        raise SystemExit("التوكن بيخص قناة غلط: %s (%s) — المتوقع %s. وقفت الرفع."
                         % (cid, (items[0].get("snippet") or {}).get("title"), EXPECTED_CHANNEL))
    return cid


def _uploads_playlist(token):
    data = _get_json(API + "/channels?part=contentDetails&mine=true", token)
    items = data.get("items") or []
    if not items:
        return None
    return (((items[0].get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads"))


def confirm_on_channel(video_id, token):
    """يتأكد إن الفيديو نزل على قناة مِداد فعلًا. لو على قناة تانية: يمسحه فورًا."""
    uploads = _uploads_playlist(token)
    if not uploads:
        raise SystemExit("مش لاقي uploads playlist للقناة — مش هقدر أتأكد من الفيديو.")
    data = _get_json(API + "/playlistItems?part=snippet&playlistId=%s&maxResults=50" % uploads, token)
    for item in data.get("items") or []:
        sn = item.get("snippet") or {}
        if (sn.get("resourceId") or {}).get("videoId") == video_id:
            cid = sn.get("channelId")
            if cid == EXPECTED_CHANNEL:
                return cid
            delete_video(video_id, token)
            raise SystemExit("الفيديو نزل على قناة غلط (%s) واتمسح فورًا." % cid)
    raise SystemExit("الفيديو %s مش ظاهر في قناة مِداد — وقفت ومش هكمل." % video_id)


def delete_video(video_id, token):
    req = urllib.request.Request(API + "/videos?id=" + video_id, method="DELETE",
                                 headers={"Authorization": "Bearer " + token})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.status


def next_publish_at(local_hhmm, tz="Africa/Cairo"):
    """أقرب معاد للنشر بالتوقيت المحلي (لو فات النهاردة، يبقى بكرة)."""
    now = datetime.datetime.now(ZoneInfo(tz))
    hh, mm = [int(x) for x in local_hhmm.split(":")]
    target = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if target <= now + datetime.timedelta(minutes=5):
        target += datetime.timedelta(days=1)
    return target.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), target


def upload(video_path, meta, cfg):
    token = access_token()
    verify_channel(token)
    vcfg = cfg.get("video", {})
    status = {
        "privacyStatus": vcfg.get("privacy", "private"),
        "selfDeclaredMadeForKids": False,
        "embeddable": True,
    }
    publish_at = None
    if status["privacyStatus"] == "private" and vcfg.get("publish_local_time"):
        publish_at, when = next_publish_at(vcfg["publish_local_time"])
        status["publishAt"] = publish_at
    else:
        when = None
    snippet = {
        "title": meta["title"][:100],
        "description": meta["description"][:4900],
        "tags": [t.strip("#") for t in (meta.get("tags") or [])][:30],
        "categoryId": str(vcfg.get("category_id", "27")),
        "defaultLanguage": vcfg.get("language", "ar"),
        "defaultAudioLanguage": vcfg.get("language", "ar"),
    }
    size = os.path.getsize(video_path)
    body = json.dumps({"snippet": snippet, "status": status}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        UPLOAD_URL + "?uploadType=resumable&part=snippet,status",
        data=body,
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(size),
            "X-Upload-Content-Type": "video/mp4",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        session = r.headers["Location"]
    with open(video_path, "rb") as f:
        put = urllib.request.Request(session, data=f, method="PUT",
                                     headers={"Content-Type": "video/mp4",
                                              "Content-Length": str(size)})
        try:
            with urllib.request.urlopen(put, timeout=1800) as r:
                video = json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            raise SystemExit("الرفع فشل: %s %s" % (e.code, e.read().decode()[:600]))
    confirm_on_channel(video["id"], token)
    return {"id": video["id"], "url": "https://www.youtube.com/watch?v=%s" % video["id"],
            "publish_at": publish_at, "publish_local": str(when) if when else None}


def set_thumbnail(video_id, image_path):
    token = access_token()
    with open(image_path, "rb") as f:
        data = f.read()
    req = urllib.request.Request(
        API + "/thumbnails/set?videoId=" + video_id, data=data, method="POST",
        headers={"Authorization": "Bearer " + token, "Content-Type": "image/jpeg",
                 "Content-Length": str(len(data))})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.status == 200
    except urllib.error.HTTPError as e:
        return "failed: %s %s" % (e.code, e.read().decode()[:300])


def post_comment(video_id, text):
    token = access_token()
    body = json.dumps({"snippet": {"videoId": video_id, "topLevelComment": {
        "snippet": {"textOriginal": text}}}}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(API + "/commentThreads?part=snippet", data=body,
                                 headers={"Authorization": "Bearer " + token,
                                          "Content-Type": "application/json; charset=UTF-8"},
                                 method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode())["id"]
    except urllib.error.HTTPError as e:
        return "failed: %s %s" % (e.code, e.read().decode()[:300])


import urllib.parse  # noqa: E402  (بعد الدوال عشان الترتيب ما يلخبطش)
