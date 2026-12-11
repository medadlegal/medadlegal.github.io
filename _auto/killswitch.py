"""مفتاح إيقاف الخط كله — متغير بيئة واحد، مفيش كود يتغير."""
import os

TRUE_VALUES = ("1", "true", "yes", "on", "y")


def active():
    return (os.environ.get("KILL_SWITCH") or "").strip().lower() in TRUE_VALUES


def guard(stage=""):
    """بيوقف التشغيل قبل أي كتابة لو المفتاح مفعّل."""
    if active():
        where = (" قبل %s" % stage) if stage else ""
        raise SystemExit("KILL_SWITCH مفعّل%s — الخط واقف ومفيش أي نشر." % where)
