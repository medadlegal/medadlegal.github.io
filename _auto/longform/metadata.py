"""ميتاداتا النشر: عنوان ووصف وتاجات للطويل، وعنوان وهاشتاجات للـShort."""


def _clip(text, limit):
    text = " ".join(str(text or "").split())
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def build(script, sheet, cfg, as_of, long_url=None):
    m = cfg["metadata"]
    title = _clip(script.get("title") or script.get("slug"), m["title_max"])
    hook = ""
    for section in script.get("sections") or []:
        if section.get("kind") == "hook" and section.get("beats"):
            hook = section["beats"][0].get("sentence") or ""
            break
    points = [s.get("heading") for s in script.get("sections") or [] if s.get("kind") == "point"]
    laws = "، ".join(sorted(sheet.law_names()))
    sources = sorted({f.get("source_url") for f in sheet.facts if f.get("source_url")})

    long_desc = "\n".join([
        hook.strip(),
        "",
        "المحاور: " + " · ".join(p for p in points if p),
        "",
        "الوقائع بتاريخ %s." % as_of,
        "المصدر: %s — %s" % (laws, "، ".join(sources)),
        "",
        m["contact_line"],
        "",
        "المعلومات دي عامة وليست استشارة لحالة بعينها.",
    ])

    short_desc = "\n".join([
        _clip(hook, 120),
        "",
        m["short_full_video_line"] + (": %s" % long_url if long_url else ""),
        "الوقائع بتاريخ %s." % as_of,
        "",
        m["contact_line"],
        " ".join(m["short_hashtags"]),
    ])

    return {
        "long": {"title": title, "description": long_desc, "tags": list(m["long_tags"]),
                 "as_of": as_of},
        "short": {"title": _clip(hook, 60), "description": short_desc,
                  "hashtags": list(m["short_hashtags"]), "long_url": long_url},
    }
