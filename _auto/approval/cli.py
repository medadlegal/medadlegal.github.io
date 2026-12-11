#!/usr/bin/env python3
"""أوامر المرحلة ٣.٥:

  python3 -m approval.cli propose   # ١–٣ + أعلى ١٠ + رسالة تليجرام
  python3 -m approval.cli decide    # يستقبل الرد ويقرر
  python3 -m approval.cli pick      # وضع auto: يختار أعلى موضوع عليه وقائع

كل أمر بيشتغل لوحده في job مستقل، والحالة بتتنقل في ملفات _auto/state/.
"""
import argparse
import datetime
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
AUTO = os.path.dirname(HERE)
if AUTO not in sys.path:
    sys.path.insert(0, AUTO)

import killswitch  # noqa: E402

from . import decide as decide_mod  # noqa: E402
from . import messages, plan  # noqa: E402
from .telegram import Telegram, TelegramError, wait_for_decision  # noqa: E402
from discovery.slug import make_slug  # noqa: E402
from discovery.store import Store  # noqa: E402


def load_cfg():
    with open(os.path.join(AUTO, "config.json"), encoding="utf-8") as f:
        return json.load(f)


def load_facts():
    with open(os.path.join(AUTO, "facts.json"), encoding="utf-8") as f:
        return json.load(f)["facts"]


def now_local(cfg):
    tz = (cfg.get("site") or {}).get("timezone") or "Africa/Cairo"
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo(tz)).replace(tzinfo=None)
    except Exception:
        return datetime.datetime.utcnow() + datetime.timedelta(hours=2)


def at_time(day, hhmm):
    h, m = [int(x) for x in str(hhmm).split(":")]
    return datetime.datetime.combine(day, datetime.time(hour=h, minute=m))


def _acfg(cfg):
    return cfg.get("approval") or {}


def cmd_propose(cfg, facts, today, dry_run=False, adapters=None, llm=None, store=None,
                tg=None):
    acfg = _acfg(cfg)
    tg = tg or Telegram(log=print)
    proposals, result = plan.build_proposals(cfg, facts, today, adapters=adapters, llm=llm,
                                             store=store)
    if not proposals:
        print("[propose] مفيش اقتراحات: %s" % (result.reason or "سبب غير معروف"))
        plan.save_proposals(today, [], result)
        return 3

    if acfg.get("mode") == "weekly_plan" and today.weekday() == 4:  # الجمعة
        start = today + datetime.timedelta(days=1)
        for i, p in enumerate(proposals):
            p["plan_date"] = (start + datetime.timedelta(days=i % 7)).isoformat()
    path = plan.save_proposals(today, proposals, result)
    print("[propose] %d اقتراح محفوظ في %s" % (len(proposals), path))
    saved = plan.store_proposals(today, proposals)
    print("[propose] اتحفظ %d صف في topic_proposals" % saved)

    if dry_run:
        print("[propose] dry-run: مفيش رسالة تليجرام.")
        print(messages.proposals_message(proposals[:3], today))
        return 0
    if acfg.get("mode") == "auto":
        print("[propose] الوضع auto: مفيش رسالة. الاختيار هيتم تلقائي في topic-decision.")
        return 0
    if acfg.get("mode") == "whatsapp_approval":
        shown = proposals[: int(acfg.get("proposals_shown", 3))]
        text = messages.whatsapp_message(shown, today)
        path = plan.save_message(today, text)
        print("[propose] الوضع whatsapp_approval: الرسالة جاهزة في %s" % path)
        print(text)
        return 0
    if acfg.get("mode") == "weekly_plan" and today.weekday() != 4:
        print("[propose] الوضع weekly_plan: الرسالة بتتبعت يوم الجمعة بس. الاقتراحات اتحفظت للاحتياطي.")
        return 0
    if not tg.configured:
        print("[propose] تليجرام مش متظبط (TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID) — "
              "الاقتراحات اتحفظت والخط هيكمّل تلقائي.")
        return 0

    shown = proposals[: int(acfg.get("proposals_shown", 3))]
    if acfg.get("mode") == "weekly_plan" and today.weekday() == 4:
        res = tg.send(messages.weekly_message(proposals, today + datetime.timedelta(days=1)))
        keyboard = None
    else:
        res = tg.send(messages.proposals_message(shown, today),
                      messages.keyboard(shown, today))
        keyboard = True
    deadline = at_time(today, acfg.get("decision_deadline", "06:30"))
    plan.save_approval(today, {
        "run_date": str(today),
        "chat_id": tg.chat_id,
        "message_id": (res or {}).get("message_id"),
        "keyboard": bool(keyboard),
        "proposals_shown": len(shown),
        "deadline": deadline.isoformat(timespec="seconds"),
        "status": "sent",
    })
    print("[propose] الرسالة اتبعتت (message_id محفوظ).")
    return 0


def _decide_auto(cfg, facts, today, proposals, reason):
    prop = decide_mod.auto_pick(proposals)
    if not prop:
        decision = {"run_date": str(today), "chosen_by": "auto", "topic": None,
                    "reason": "مفيش موضوع عليه وقائع موثقة — %s" % reason,
                    "needs_facts": []}
    else:
        store = Store()
        topic = {"slug": make_slug(prop["topic"]),
                 "area": prop.get("area"), "angle": prop.get("angle") or prop["topic"],
                 "title_ar": prop["topic"], "bucket": prop.get("bucket"),
                 "scores": prop.get("scores") or {}, "score": prop.get("score"),
                 "sources": prop.get("sources") or [],
                 "facts_ids": prop.get("facts_ids") or [],
                 "chosen_by": "auto", "run_date": str(today)}
        store.record_topic({"topic": prop["topic"], "slug": topic["slug"],
                            "area": prop.get("area"), "score": prop.get("score"),
                            "scores": prop.get("scores") or {},
                            "sources": prop.get("sources") or [],
                            "bucket": prop.get("bucket"), "status": "chosen",
                            "chosen_by": "auto"})
        decision = {"run_date": str(today), "chosen_by": "auto", "topic": topic,
                    "reason": reason, "needs_facts": []}
    path = plan.save_decision(today, decision)
    print("[decide] قرار تلقائي: %s" % (decision["topic"]["title_ar"] if decision["topic"] else decision["reason"]))
    print("[decide] محفوظ في %s" % path)
    return 0 if decision["topic"] else 3


def _decide_whatsapp(cfg, facts, today, once=False):
    """قرار جه من بره (الوكيل/المستشار) في ملف، أو اختيار تلقائي عند عدم الرد."""
    decision = plan.load_decision(today)
    if decision and decision.get("topic"):
        store = Store()
        store.record_topic({"topic": decision["topic"].get("title_ar"),
                            "slug": decision["topic"].get("slug"),
                            "area": decision["topic"].get("area"),
                            "score": decision["topic"].get("score"),
                            "scores": decision["topic"].get("scores") or {},
                            "sources": decision["topic"].get("sources") or [],
                            "bucket": decision["topic"].get("bucket"),
                            "status": "chosen",
                            "chosen_by": decision.get("chosen_by") or "user"})
        print("[decide] قرار محفوظ: %s (%s)" % (decision["topic"].get("title_ar"),
                                                 decision.get("chosen_by")))
        return 0
    if decision and decision.get("skipped"):
        print("[decide] المستشار اختار تخطي النهاردة.")
        return 3
    if once:
        print("[decide] مفيش قرار لسه.")
        return 3
    acfg = _acfg(cfg)
    if acfg.get("auto_pick_on_timeout", True):
        print("[decide] مفيش قرار لحد الميعاد — اختيار تلقائي.")
        return cmd_pick(cfg, facts, today)
    decision = {"run_date": str(today), "chosen_by": "auto", "topic": None,
                "reason": "مفيش قرار والاختيار التلقائي متوقف (auto_pick_on_timeout = false)",
                "needs_facts": []}
    plan.save_decision(today, decision)
    print("[decide] مفيش قرار ومفيش اختيار تلقائي — مفيش نشر النهاردة.")
    return 3


def cmd_show(cfg, today, ranks=None):
    """يطبع رسالة الاقتراحات جاهزة للواتساب (١–٣ أو ٤–٦)."""
    data = plan.load_proposals(today)
    if not data or not data.get("proposals"):
        print("[show] مفيش اقتراحات محفوظة لليوم.")
        return 2
    proposals = data["proposals"]
    if ranks:
        wanted = set()
        for part in str(ranks).replace("،", ",").split(","):
            part = part.strip()
            if "-" in part:
                a, b = part.split("-", 1)
                wanted.update(range(int(a), int(b) + 1))
            elif part.isdigit():
                wanted.add(int(part))
        picked = [p for p in proposals if int(p.get("rank") or 0) in wanted]
        header = "🔁 اقتراحات تانية"
    else:
        n = int(_acfg(cfg).get("proposals_shown", 3))
        picked = proposals[:n]
        header = None
    if not picked:
        print("[show] مفيش اقتراحات بالأرقام دي.")
        return 2
    print(messages.whatsapp_message(picked, today, header=header))
    return 0


def cmd_answer(cfg, today, choice=None, skip=False):
    """يسجّل قرار المستشار في ملف القرار اللي الخط بيقراه."""
    data = plan.load_proposals(today)
    proposals = (data or {}).get("proposals") or []
    if skip:
        plan.save_decision(today, {"run_date": str(today), "chosen_by": "user",
                                   "topic": None, "skipped": True,
                                   "reason": "المستشار اختار تخطي النهاردة",
                                   "needs_facts": []})
        print("[answer] اتسجل: تخطي النهاردة.")
        return 0
    prop = next((p for p in proposals if int(p.get("rank") or 0) == int(choice)), None)
    if not prop:
        print("[answer] مفيش اقتراح بالرقم %s." % choice)
        return 2
    if prop.get("facts_status") != "ok":
        print("[answer] الاقتراح %s مالوش وقائع موثقة: %s" % (choice, prop.get("facts_reason")))
        Store().record_needs_facts({"topic": prop["topic"], "area": prop.get("area"),
                                    "score": prop.get("score"),
                                    "reason": prop.get("facts_reason"),
                                    "sources": prop.get("sources") or []})
        return 3
    topic = {"slug": make_slug(prop["topic"]), "area": prop.get("area"),
             "angle": prop.get("angle") or prop["topic"], "title_ar": prop["topic"],
             "bucket": prop.get("bucket"), "scores": prop.get("scores") or {},
             "score": prop.get("score"), "sources": prop.get("sources") or [],
             "facts_ids": prop.get("facts_ids") or [], "chosen_by": "user",
             "run_date": str(today)}
    plan.save_decision(today, {"run_date": str(today), "chosen_by": "user",
                               "topic": topic, "reason": "", "needs_facts": []})
    print("[answer] اتسجل: %s" % prop["topic"])
    return 0


def cmd_decide(cfg, facts, today, poll_seconds=15, sleep=time.sleep, clock=None, tg=None,
               wait=True, once=False):
    acfg = _acfg(cfg)
    if acfg.get("mode") == "auto":
        print("[decide] الوضع auto: اختيار تلقائي من غير تليجرام.")
        return cmd_pick(cfg, facts, today)
    if acfg.get("mode") == "whatsapp_approval":
        return _decide_whatsapp(cfg, facts, today, once=once)
    data = plan.load_proposals(today)
    if not data or not data.get("proposals"):
        print("[decide] مفيش اقتراحات محفوظة لليوم — لازم الأمر propose يشتغل الأول.")
        return 2
    proposals = data["proposals"]
    approval = plan.load_approval(today) or {}
    tg = tg or Telegram(log=print)

    # الوضع الأسبوعي: موضوع معتمد من خطة الجمعة بياخد اليوم من غير انتظار
    weekly = plan.find_weekly_topic(today)
    if weekly:
        store = Store()
        store.record_topic({"topic": weekly.get("title_ar"), "slug": weekly.get("slug"),
                            "area": weekly.get("area"), "score": weekly.get("score"),
                            "scores": weekly.get("scores") or {},
                            "sources": weekly.get("sources") or [],
                            "bucket": weekly.get("bucket"), "status": "chosen",
                            "chosen_by": "me"})
        decision = {"run_date": str(today), "chosen_by": "me", "topic": weekly,
                    "reason": "معتمد في خطة الأسبوع", "needs_facts": []}
        path = plan.save_decision(today, decision)
        print("[decide] موضوع خطة الأسبوع: %s" % weekly.get("title_ar"))
        print("[decide] محفوظ في %s" % path)
        return 0

    if not tg.configured:
        print("[decide] تليجرام مش متظبط — بنختار تلقائي.")
        return _decide_auto(cfg, facts, today, proposals, "تليجرام مش متظبط")

    handler = decide_mod.Handler(tg, cfg, facts, proposals, today)
    if approval.get("message_id"):
        handler.message_ids.add(int(approval["message_id"]))
    if approval.get("offset"):
        handler.offset = int(approval["offset"])

    deadline = approval.get("deadline")
    stop_at = at_time(today, acfg.get("decision_deadline", "06:30"))
    if deadline:
        try:
            stop_at = datetime.datetime.fromisoformat(deadline)
        except ValueError:
            pass
    now = now_local(cfg)
    if stop_at <= now:
        print("[decide] الميعاد عدّى (%s) — بنقرا أي رد موجود وبعدها نختار." % stop_at.strftime("%H:%M"))

    decision = None
    if wait:
        # الميعاد بيتحسب بالفرق عن ساعة اليوم المحلية، فمش مهم توقيت الحاوية
        remaining = max(0.0, (stop_at - now_local(cfg)).total_seconds())
        stop_ts = (clock() if clock else time.time()) + remaining
        decision = wait_for_decision(tg, handler, stop_at=stop_ts,
                                     poll_seconds=poll_seconds, sleep=sleep,
                                     clock=clock or time.time)
    else:
        # قراءة واحدة بس (للاختبارات وللأمر اليدوي)
        try:
            for update in tg.get_updates(handler.offset):
                handler.offset = max(handler.offset, int(update.get("update_id") or 0) + 1)
                decision = handler.handle(update)
                if decision:
                    break
        except TelegramError as e:
            print("[decide] %s" % e)

    approval["offset"] = handler.offset
    approval["ignored_updates"] = handler.ignored
    if decision and decision.get("weekly"):
        approval["status"] = "weekly_approved"
        plan.save_approval(today, approval)
        path = plan.save_decision(today, decision)
        print("[decide] اتحجز %d موضوع للأسبوع. محفوظ في %s" % (len(decision["weekly"]), path))
        return 0

    if not decision:
        if acfg.get("auto_pick_on_timeout", True):
            approval["status"] = "timeout_auto"
            plan.save_approval(today, approval)
            return _decide_auto(cfg, facts, today, proposals, "مفيش رد في الميعاد")
        approval["status"] = "timeout_skip"
        plan.save_approval(today, approval)
        decision = {"run_date": str(today), "chosen_by": "auto", "topic": None,
                    "reason": "مفيش رد والاختيار التلقائي متوقف (auto_pick_on_timeout = false)",
                    "needs_facts": []}
        plan.save_decision(today, decision)
        print("[decide] مفيش رد ومفيش اختيار تلقائي — مفيش نشر النهاردة.")
        return 3

    if decision.get("topic"):
        store = Store()
        store.record_topic({"topic": decision["topic"]["title_ar"],
                            "slug": decision["topic"]["slug"],
                            "area": decision["topic"].get("area"),
                            "score": decision["topic"].get("score"),
                            "scores": decision["topic"].get("scores") or {},
                            "sources": decision["topic"].get("sources") or [],
                            "bucket": decision["topic"].get("bucket"),
                            "status": "chosen", "chosen_by": decision.get("chosen_by")})
    approval["status"] = "decided"
    plan.save_approval(today, approval)
    path = plan.save_decision(today, decision)
    print("[decide] القرار: %s (%s)" % (
        decision["topic"]["title_ar"] if decision.get("topic") else decision.get("reason"),
        decision.get("chosen_by")))
    print("[decide] محفوظ في %s" % path)
    return 0 if decision.get("topic") else 3


def cmd_verify(cfg, tg=None):
    """فحص الإعداد من غير ما يطبع التوكن: getMe + رسالة اختبار."""
    tg = tg or Telegram(log=print)
    if not tg.token:
        print("[verify] TELEGRAM_BOT_TOKEN مش متظبط في البيئة.")
        return 2
    try:
        me = tg._call("getMe", {}) or {}
    except TelegramError as e:
        print("[verify] التوكن مش شغال: %s" % e)
        return 2
    print("[verify] التوكن شغال: البوت @%s" % (me.get("username") or "?"))
    if not tg.chat_id:
        print("[verify] TELEGRAM_CHAT_ID مش متظبط — البوت شغال بس مش هيبعت لحد.")
        return 3
    try:
        res = tg.send("✅ اختبار: بوت مِداد شغال. الرسالة دي وصلت من خط الإنتاج.")
    except TelegramError as e:
        print("[verify] الإرسال فشل (راجع chat_id): %s" % e)
        return 2
    print("[verify] رسالة اختبار وصلت (message_id %s)." % ((res or {}).get("message_id")))
    return 0


def cmd_chatid(cfg):
    """أمر تشغيل لمرة واحدة: يطبع chat_id اللي بعت /start للبوت.

    بيتشغّل محليًا بس. متشغّلوش من GitHub Actions في مستودع عام: اللوج بيتنشر.
    """
    tg = Telegram(log=print)
    if not tg.token:
        print("[chatid] TELEGRAM_BOT_TOKEN مش متظبط في البيئة.")
        return 2
    try:
        updates = tg.get_updates(0)
    except TelegramError as e:
        print("[chatid] %s" % e)
        return 2
    found = {}
    for u in updates:
        msg = u.get("message") or {}
        chat = msg.get("chat") or {}
        if chat.get("id"):
            found[str(chat["id"])] = chat.get("first_name") or chat.get("username") or ""
    if not found:
        print("[chatid] مفيش رسائل. ابعت /start للبوت من حسابك وبعدين شغّل الأمر تاني.")
        return 3
    for cid, name in found.items():
        print("chat_id = %s   (%s)" % (cid, name))
    print("حطّه في GitHub Secrets باسم TELEGRAM_CHAT_ID.")
    return 0


def cmd_pick(cfg, facts, today):
    data = plan.load_proposals(today)
    proposals = (data or {}).get("proposals") or []
    if not proposals:
        print("[pick] مفيش اقتراحات محفوظة — بنبنيها دلوقتي.")
        proposals, result = plan.build_proposals(cfg, facts, today)
        if not proposals:
            print("[pick] مفيش مرشحين: %s" % (result.reason or ""))
            return 3
        plan.save_proposals(today, proposals, result)
    return _decide_auto(cfg, facts, today, proposals, "وضع auto")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("command",
                    choices=["propose", "decide", "pick", "chatid", "verify", "show", "answer"])
    ap.add_argument("--ranks", help="أرقام الاقتراحات للأمر show (مثال 1-3 أو 4-6)")
    ap.add_argument("--choice", type=int, help="رقم الاقتراح المختار للأمر answer")
    ap.add_argument("--skip", action="store_true", help="تخطي النهاردة (أمر answer)")
    ap.add_argument("--today", help="YYYY-MM-DD (افتراضي: النهاردة)")
    ap.add_argument("--dry-run", action="store_true", help="من غير رسالة تليجرام")
    ap.add_argument("--once", action="store_true", help="قراءة واحدة بس من تليجرام")
    ap.add_argument("--poll-seconds", type=int, default=15)
    args = ap.parse_args(argv)

    killswitch.guard(args.command)
    cfg = load_cfg()
    facts = load_facts()
    today = datetime.date.fromisoformat(args.today) if args.today else now_local(cfg).date()

    if args.command == "chatid":
        return cmd_chatid(cfg)
    if args.command == "verify":
        return cmd_verify(cfg)
    if args.command == "show":
        return cmd_show(cfg, today, ranks=args.ranks)
    if args.command == "answer":
        return cmd_answer(cfg, today, choice=args.choice, skip=args.skip)
    if args.command == "propose":
        return cmd_propose(cfg, facts, today, dry_run=args.dry_run)
    if args.command == "decide":
        return cmd_decide(cfg, facts, today, poll_seconds=args.poll_seconds,
                          wait=not args.once, once=args.once)
    return cmd_pick(cfg, facts, today)


if __name__ == "__main__":
    sys.exit(main())
