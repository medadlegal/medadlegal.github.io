"""قرار الموضوع: ضغط زرار، «غيّرهم»، «تخطي»، نص حر، أو مفيش رد."""
from discovery import areas as areas_mod
from discovery import facts_gate
from discovery.blocklist import Blocklist
from discovery.slug import make_slug
from discovery.store import Store

from . import messages

AR_DIGITS = "٠١٢٣٤٥٦٧٨٩"


class Handler:
    """بيستقبل تحديث تليجرام واحد ويرجّع قرار أو None."""

    def __init__(self, tg, cfg, facts, proposals, run_date, store=None, log=print):
        self.tg = tg
        self.cfg = cfg
        self.facts = facts
        self.proposals = proposals
        self.run_date = str(run_date)
        self.offset = 0
        self.store = store or Store(log=log)
        self.log = log
        self.blocklist = Blocklist.load()
        self.ignored = 0
        self.message_ids = set()
        self.needs_rows = []
        self.acfg = cfg.get("approval") or {}

    # ---------- أدوات ----------
    def register_message(self, result):
        mid = (result or {}).get("message_id")
        if mid:
            self.message_ids.add(int(mid))
        return mid

    def _topic_of(self, prop, chosen_by):
        return {
            "slug": make_slug(prop["topic"]),
            "area": prop.get("area"),
            "angle": prop.get("angle") or prop["topic"],
            "title_ar": prop["topic"],
            "bucket": prop.get("bucket"),
            "scores": prop.get("scores") or {},
            "score": prop.get("score"),
            "sources": prop.get("sources") or [],
            "facts_ids": prop.get("facts_ids") or [],
            "chosen_by": chosen_by,
            "run_date": self.run_date,
        }

    def _decision(self, prop, chosen_by):
        return {"run_date": self.run_date, "chosen_by": chosen_by,
                "topic": self._topic_of(prop, chosen_by), "reason": "",
                "needs_facts": self.needs_rows}

    def _by_rank(self, rank):
        for p in self.proposals:
            if int(p.get("rank") or 0) == int(rank):
                return p
        return None

    def _answer(self, cid, text):
        if not cid:
            return
        try:
            self.tg.answer_callback(cid, text)
        except Exception:
            pass

    # ---------- الاستقبال ----------
    def handle(self, update):
        if not self.tg.from_allowed(update):
            self.ignored += 1
            self.log("[approval] تحديث من chat_id غريب — اتجاهل.")
            return None
        if update.get("callback_query"):
            return self._on_callback(update["callback_query"])
        if update.get("message"):
            return self._on_message(update["message"])
        return None

    def _on_callback(self, cq):
        data = (cq.get("data") or "").strip()
        cid = cq.get("id")
        msg_id = int(((cq.get("message") or {}).get("message_id")) or 0)
        parts = data.split(":")
        if len(parts) < 3:
            self._answer(cid, messages.help_text()[:190])
            return None
        # "d:<run_date>:<rank>" أو "x:<more|skip>:<run_date>"
        kind = parts[0]
        action = parts[1] if kind == "x" else ""
        run_date = parts[2] if kind == "x" else parts[1]
        if run_date != self.run_date:
            self._answer(cid, "الرسالة دي من يوم قديم، اتجاهلت.")
            return None
        if self.message_ids and msg_id not in self.message_ids:
            self._answer(cid, "الرسالة دي مش رسالة النهاردة، اتجاهلت.")
            return None
        if kind == "d":
            return self._choose(int(parts[2]), cid)
        if kind == "x" and action == "more":
            self._answer(cid, "تمام، جبتلك غيرهم.")
            return self._more()
        if kind == "x" and action == "skip":
            self._answer(cid, "تمام، النهاردة مفيش نشر.")
            return {"run_date": self.run_date, "chosen_by": "me", "topic": None,
                    "reason": "المستشار اختار تخطي النهاردة", "needs_facts": self.needs_rows}
        self._answer(cid, messages.help_text()[:190])
        return None

    def _choose(self, rank, cid=None):
        prop = self._by_rank(rank)
        if not prop:
            self._answer(cid, "مفيش اقتراح بالرقم ده.")
            return None
        if prop.get("facts_status") != "ok":
            why = prop.get("facts_reason") or "ناقص وقائع"
            row = {"topic": prop["topic"], "area": prop.get("area"),
                   "score": prop.get("score"), "reason": why,
                   "sources": prop.get("sources") or []}
            self.needs_rows.append(row)
            self.store.record_needs_facts(row)
            self._answer(cid, "الموضوع ده محتاج وقائع.")
            try:
                self.tg.send(messages.needs_facts_text(prop["topic"], why))
            except Exception:
                pass
            return None
        self._answer(cid, "تمام، اشتغلنا على «%s»." % prop["topic"])
        return self._decision(prop, "me")

    def _more(self):
        start = int(self.acfg.get("proposals_shown", 3))
        count = int(self.acfg.get("proposals_more", 6))
        extra = [p for p in self.proposals if int(p.get("rank") or 0) > start][:count]
        if not extra:
            self.tg.send("مفيش اقتراحات تانية النهاردة.")
            return None
        res = self.tg.send(messages.proposals_message(extra, self.run_date,
                                                      header="🔁 اقتراحات تانية"),
                           messages.keyboard(extra, self.run_date, more=False))
        self.register_message(res)
        return None

    def _on_message(self, msg):
        text = (msg.get("text") or "").strip()
        if not text:
            return None
        if text.startswith("/"):
            self.tg.send(messages.help_text())
            return None
        numbers = self._numbers(text)
        if numbers and self.acfg.get("mode") == "weekly_plan":
            return self._weekly_pick(numbers)
        return self._free_topic(text)

    def _numbers(self, text):
        out, buf = [], ""
        for ch in text.replace("،", ",").replace(" ", ","):
            if ch.isdigit():
                buf += ch
            elif ch in AR_DIGITS:
                buf += str(AR_DIGITS.index(ch))
            elif ch == "," and buf:
                out.append(int(buf))
                buf = ""
        if buf:
            out.append(int(buf))
        return out

    def _weekly_pick(self, numbers):
        picked = []
        for n in numbers:
            prop = self._by_rank(n)
            if prop and prop.get("facts_status") == "ok":
                picked.append(prop)
        if not picked:
            self.tg.send("مفيش أرقام صالحة عليها وقائع. ابعت أرقام تانية.")
            return None
        self.tg.send("تمام، اتحجز: %s" % "، ".join(p["topic"] for p in picked))
        return {"run_date": self.run_date, "chosen_by": "me", "topic": None,
                "weekly": [self._topic_of(p, "me") for p in picked],
                "reason": "", "needs_facts": self.needs_rows}

    def _free_topic(self, text):
        bad, why = self.blocklist.check(text)
        if bad:
            self.tg.send("الموضوع ده مستبعد (%s). ابعت موضوع تاني." % why)
            return None
        area = areas_mod.classify(text)[0]
        max_age = int((self.cfg.get("discovery") or {}).get("facts_max_age_months", 12))
        ok, matched, reason = facts_gate.find_facts(text, area, self.facts, max_age,
                                                    self.run_date)
        if not ok:
            row = {"topic": text, "area": area, "score": None, "reason": reason,
                   "sources": ["المستشار"]}
            self.needs_rows.append(row)
            self.store.record_needs_facts(row)
            self.tg.send(messages.needs_facts_text(text, reason))
            return None
        area = area or (matched[0].get("area") if matched else None)
        prop = {"topic": text, "area": area, "angle": text, "score": None, "scores": {},
                "bucket": "evergreen", "sources": ["المستشار"],
                "facts_ids": [f.get("id") for f in matched]}
        self.tg.send("تمام، اشتغلنا على «%s»." % text)
        return self._decision(prop, "me")


def auto_pick(proposals):
    """أعلى موضوع عليه وقائع موثقة — للاختيار التلقائي عند عدم الرد."""
    for p in sorted(proposals, key=lambda x: -(x.get("score") or 0)):
        if p.get("facts_status") == "ok":
            return p
    return None
