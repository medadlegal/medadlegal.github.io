"""المرحلة ٣.٥: الاختيار بالموافقة — كل حالة من الحالات المطلوبة."""
import json

import pytest

from approval import cli, decide, plan
from approval.telegram import Telegram, wait_for_decision

TODAY = "2026-12-12"


class FakeTg(Telegram):
    def __init__(self, chat_id="123", updates=None):
        super().__init__(token="tok-123456789", chat_id=chat_id, http=None,
                         log=lambda *_: None)
        self.sent = []
        self.answers = []
        self.updates = list(updates or [])
        self._mid = 900

    @property
    def configured(self):
        return True

    def send(self, text, keyboard=None):
        self._mid += 1
        self.sent.append({"text": text, "keyboard": keyboard, "message_id": self._mid})
        return {"message_id": self._mid}

    def answer_callback(self, cid, text=""):
        self.answers.append((cid, text))

    def get_updates(self, offset=0, limit=50, poll_timeout=0):
        return [u for u in self.updates if int(u.get("update_id") or 0) >= offset]


def proposal(rank, topic, facts_status="ok", score=None, area="family"):
    return {"run_date": TODAY, "rank": rank, "topic": topic, "area": area,
            "score": score if score is not None else (9.0 - rank),
            "scores": {"demand": 8, "gap": 8, "freshness": 4, "lead_value": 7},
            "bucket": "evergreen", "sources": ["gsc"],
            "reasons": {"why": "سؤال متكرر ومفيش له مقال"}, "facts_status": facts_status,
            "facts_reason": "" if facts_status == "ok" else "مفيش وقائع عن الموضوع",
            "facts_ids": ["family-exec-formula-68"] if facts_status == "ok" else [],
            "angle": "الزاوية المقترحة"}


PROPOSALS = [proposal(1, "الصيغة التنفيذية"), proposal(2, "الطلاق للضرر", "missing"),
             proposal(3, "مسكن الحضانة"), proposal(4, "نفقة العدة"),
             proposal(5, "متعة المطلقة")]


def callback(update_id, data, chat="123", message_id=501):
    return {"update_id": update_id,
            "callback_query": {"id": "cb%d" % update_id, "data": data,
                               "message": {"message_id": message_id,
                                           "chat": {"id": chat}}}}


def message(update_id, text, chat="123"):
    return {"update_id": update_id, "message": {"text": text, "chat": {"id": chat}}}


@pytest.fixture
def handler(cfg, facts, store):
    tg = FakeTg()
    h = decide.Handler(tg, cfg, facts, PROPOSALS, TODAY, store=store, log=lambda *_: None)
    h.message_ids.add(501)
    return h


# ---------- ١) الاختيار بالزرار ----------
def test_button_choice(handler):
    decision = handler.handle(callback(1, "d:%s:1" % TODAY))
    assert decision["topic"]["title_ar"] == "الصيغة التنفيذية"
    assert decision["chosen_by"] == "me"
    assert decision["topic"]["facts_ids"] == ["family-exec-formula-68"]


def test_button_on_missing_facts_is_refused(handler):
    decision = handler.handle(callback(1, "d:%s:2" % TODAY))
    assert decision is None
    assert handler.needs_rows and "وقائع" in handler.needs_rows[0]["reason"]
    assert "مينفعش" in handler.tg.sent[-1]["text"]


# ---------- ٢) غيّرهم ----------
def test_more_shows_other_proposals_without_new_llm_call(handler):
    assert handler.handle(callback(1, "x:more:%s" % TODAY)) is None
    last = handler.tg.sent[-1]
    assert "اقتراحات تانية" in last["text"]
    assert "نفقة العدة" in last["text"] and "الصيغة" not in last["text"]
    assert last["keyboard"], "لازم أزرار للاقتراحات الجديدة"
    assert len(handler.message_ids) == 2


# ---------- ٣) تخطي ----------
def test_skip(handler):
    decision = handler.handle(callback(1, "x:skip:%s" % TODAY))
    assert decision["topic"] is None
    assert "تخطي" in decision["reason"]


# ---------- ٤) نص حر ----------
def test_free_text_with_facts(handler):
    decision = handler.handle(message(1, "الصيغة التنفيذية"))
    assert decision["topic"]["title_ar"] == "الصيغة التنفيذية"
    assert decision["chosen_by"] == "me"
    assert decision["topic"]["area"] == "family"


def test_free_text_blocked_by_filter(handler):
    assert handler.handle(message(1, "زوجي بيمتنع عن النفقة")) is None
    assert "مستبعد" in handler.tg.sent[-1]["text"]


def test_free_text_without_facts_goes_to_needs_facts(handler):
    assert handler.handle(message(1, "عقوبة الشيك بدون رصيد")) is None
    assert handler.needs_rows[0]["topic"] == "عقوبة الشيك بدون رصيد"
    assert "محتاج" in handler.tg.sent[-1]["text"] or "مينفعش" in handler.tg.sent[-1]["text"]


def test_unknown_text_replies_with_help(handler):
    handler.handle(message(1, "/start"))
    assert "غيّرهم" in handler.tg.sent[-1]["text"]


# ---------- ٥) رسالة من chat_id غريب ----------
def test_foreign_chat_ignored(handler):
    assert handler.handle(callback(1, "d:%s:1" % TODAY, chat="999")) is None
    assert handler.ignored == 1
    assert handler.tg.sent == [] and handler.tg.answers == []


# ---------- ٦) ضغطة على رسالة يوم قديم ----------
def test_old_message_callback_ignored(handler):
    assert handler.handle(callback(1, "d:2026-12-11:1")) is None
    assert "قديم" in handler.tg.answers[-1][1]


def test_callback_from_other_message_ignored(handler):
    assert handler.handle(callback(1, "d:%s:1" % TODAY, message_id=777)) is None
    assert "النهاردة" in handler.tg.answers[-1][1]


# ---------- ٧) مفيش رد ----------
def test_wait_returns_none_then_auto_pick(cfg, facts, store, tmp_path, monkeypatch):
    cfg = json.loads(json.dumps(cfg))
    cfg["approval"]["mode"] = "daily_approval"
    monkeypatch.setenv("MEDAD_STATE_DIR", str(tmp_path))
    monkeypatch.setattr(cli, "Store", lambda *a, **k: store)
    plan.save_proposals(TODAY, PROPOSALS)
    code = cli.cmd_decide(cfg, facts, __import__("datetime").date(2026, 12, 12),
                          tg=FakeTg(), wait=False)
    decision = plan.load_decision(TODAY)
    assert decision["chosen_by"] == "auto"
    assert decision["topic"]["title_ar"] == "الصيغة التنفيذية"
    assert code == 0


def test_no_facts_ok_means_no_publish(cfg, facts, store, tmp_path, monkeypatch):
    cfg = json.loads(json.dumps(cfg))
    cfg["approval"]["mode"] = "daily_approval"
    monkeypatch.setenv("MEDAD_STATE_DIR", str(tmp_path))
    monkeypatch.setattr(cli, "Store", lambda *a, **k: store)
    only_missing = [proposal(1, "الطلاق للضرر", "missing")]
    plan.save_proposals(TODAY, only_missing)
    code = cli.cmd_decide(cfg, facts, __import__("datetime").date(2026, 12, 12),
                          tg=FakeTg(), wait=False)
    decision = plan.load_decision(TODAY)
    assert decision["topic"] is None
    assert "وقائع" in decision["reason"]
    assert code == 3


# ---------- الوضع الأسبوعي ----------
def test_weekly_numbers_pick_approved_days(cfg, facts, store):
    cfg = json.loads(json.dumps(cfg))
    cfg["approval"]["mode"] = "weekly_plan"
    h = decide.Handler(FakeTg(), cfg, facts, PROPOSALS, TODAY, store=store,
                       log=lambda *_: None)
    decision = h.handle(message(1, "١،٣"))
    assert [t["title_ar"] for t in decision["weekly"]] == ["الصيغة التنفيذية", "مسكن الحضانة"]


def test_wait_for_decision_times_out():
    tg = FakeTg()
    calls = {"n": 0}

    def clock():
        calls["n"] += 1
        return calls["n"] * 10

    out = wait_for_decision(tg, _Noop(), stop_at=25, poll_seconds=0,
                            sleep=lambda s: None, clock=clock, log=lambda *_: None)
    assert out is None


class _Noop:
    offset = 0

    def handle(self, update):
        return None


# ---------- أمر propose ----------
def test_cmd_propose_dry_run_writes_proposals(cfg, facts, store, tmp_path, monkeypatch):
    from conftest import FakeAdapter, FakeLlm
    from discovery.models import Candidate
    monkeypatch.setenv("MEDAD_STATE_DIR", str(tmp_path))
    monkeypatch.setattr(cli, "Store", lambda *a, **k: store)
    cfg = json.loads(json.dumps(cfg))
    ads = [FakeAdapter("gsc", [Candidate("الصيغة التنفيذية", "gsc", rank=1),
                               Candidate("نفقة العدة", "gsc", rank=2)])]
    llm = FakeLlm(by_title={"الصيغة": {"demand": 9, "gap": 9, "freshness": 4, "lead_value": 8}})
    code = cli.cmd_propose(cfg, facts, __import__("datetime").date(2026, 12, 12),
                           dry_run=True, adapters=ads, llm=llm, store=store, tg=FakeTg())
    saved = plan.load_proposals("2026-12-12")
    assert code == 0
    assert saved["proposals"][0]["topic"] == "الصيغة التنفيذية"
    assert saved["proposals"][0]["facts_status"] == "ok"


# ---------- الأوضاع: auto و weekly_plan ----------
def test_auto_mode_sends_nothing(cfg, facts, store, tmp_path, monkeypatch):
    from conftest import FakeAdapter, FakeLlm
    from discovery.models import Candidate
    monkeypatch.setenv("MEDAD_STATE_DIR", str(tmp_path))
    monkeypatch.setattr(cli, "Store", lambda *a, **k: store)
    cfg = json.loads(json.dumps(cfg))
    cfg["approval"]["mode"] = "auto"
    tg = FakeTg()
    cli.cmd_propose(cfg, facts, __import__("datetime").date(2026, 12, 12),
                    adapters=[FakeAdapter("gsc", [Candidate("الصيغة التنفيذية", "gsc", rank=1)])],
                    llm=FakeLlm(by_title={"الصيغة": {"demand": 9, "gap": 9, "freshness": 4,
                                                     "lead_value": 8}}),
                    store=store, tg=tg)
    assert tg.sent == []
    assert plan.load_proposals("2026-12-12")


def test_auto_mode_decide_ignores_telegram(cfg, facts, store, tmp_path, monkeypatch):
    import datetime
    cfg = json.loads(json.dumps(cfg))
    cfg["approval"]["mode"] = "auto"
    monkeypatch.setenv("MEDAD_STATE_DIR", str(tmp_path))
    monkeypatch.setattr(cli, "Store", lambda *a, **k: store)
    plan.save_proposals("2026-12-12", PROPOSALS)
    tg = FakeTg(updates=[callback(1, "d:2026-12-12:1")])
    code = cli.cmd_decide(cfg, facts, datetime.date(2026, 12, 12), tg=tg, wait=False)
    decision = plan.load_decision("2026-12-12")
    assert code == 0
    assert decision["chosen_by"] == "auto"
    assert tg.answers == [] and tg.sent == []


def test_weekly_mode_sends_only_on_friday(cfg, facts, store, tmp_path, monkeypatch):
    from conftest import FakeAdapter, FakeLlm
    from discovery.models import Candidate
    monkeypatch.setenv("MEDAD_STATE_DIR", str(tmp_path))
    monkeypatch.setattr(cli, "Store", lambda *a, **k: store)
    cfg = json.loads(json.dumps(cfg))
    cfg["approval"]["mode"] = "weekly_plan"
    ads = [FakeAdapter("gsc", [Candidate("الصيغة التنفيذية", "gsc", rank=1)])]
    tg = FakeTg()
    cli.cmd_propose(cfg, facts, __import__("datetime").date(2026, 12, 12),
                    adapters=ads, llm=FakeLlm(by_title={"الصيغة": {"demand": 9, "gap": 9,
                                                                  "freshness": 4, "lead_value": 8}}),
                    store=store, tg=tg)
    assert tg.sent == []


def test_weekly_approved_topic_is_used_on_its_day(cfg, facts, store, tmp_path, monkeypatch):
    import datetime
    cfg = json.loads(json.dumps(cfg))
    cfg["approval"]["mode"] = "weekly_plan"
    monkeypatch.setenv("MEDAD_STATE_DIR", str(tmp_path))
    monkeypatch.setattr(cli, "Store", lambda *a, **k: store)
    plan.save_decision("2026-12-11", {"run_date": "2026-12-11", "chosen_by": "me",
                                      "weekly": [{"plan_date": "2026-12-12",
                                                  "title_ar": "نفقة العدة",
                                                  "slug": "nfqh-alah", "area": "family"}]})
    plan.save_proposals("2026-12-12", PROPOSALS)
    code = cli.cmd_decide(cfg, facts, datetime.date(2026, 12, 12), tg=FakeTg(), wait=False)
    decision = plan.load_decision("2026-12-12")
    assert code == 0
    assert decision["topic"]["title_ar"] == "نفقة العدة"
    assert decision["chosen_by"] == "me"


# ---------- أمر chatid ----------
def test_chatid_lists_chats(cfg, monkeypatch):
    tg = FakeTg(updates=[{"update_id": 1, "message": {"text": "/start",
                                                      "chat": {"id": 123, "first_name": "محمود"}}}])
    monkeypatch.setattr(cli, "Telegram", lambda *a, **k: tg)
    assert cli.cmd_chatid(cfg) == 0


def test_chatid_without_token(cfg, monkeypatch):
    class NoToken:
        token = ""

        def __init__(self, *a, **k):
            pass

    monkeypatch.setattr(cli, "Telegram", NoToken)
    assert cli.cmd_chatid(cfg) == 2


# ---------- أمر verify ----------
def test_verify_ok_without_printing_token(cfg, capsys):
    class OkTg(FakeTg):
        def _call(self, method, payload, timeout=25):
            if method == "getMe":
                return {"username": "MedadLegalBot", "id": 12345}
            return {"message_id": 777}

    tg = OkTg()
    assert cli.cmd_verify(cfg, tg=tg) == 0
    out = capsys.readouterr().out
    assert "MedadLegalBot" in out
    assert tg.token not in out


def test_verify_without_chat_id(cfg):
    class NoChat(FakeTg):
        def _call(self, method, payload, timeout=25):
            return {"username": "MedadLegalBot"}

    assert cli.cmd_verify(cfg, tg=NoChat(chat_id="")) == 3


def test_verify_bad_token(cfg):
    from approval.telegram import TelegramError

    class Bad(FakeTg):
        def _call(self, method, payload, timeout=25):
            raise TelegramError("HTTP 401")

    assert cli.cmd_verify(cfg, tg=Bad()) == 2


# ---------- وضع whatsapp_approval ----------
@pytest.fixture
def wa(cfg, facts, store, tmp_path, monkeypatch):
    cfg = json.loads(json.dumps(cfg))
    cfg["approval"]["mode"] = "whatsapp_approval"
    monkeypatch.setenv("MEDAD_STATE_DIR", str(tmp_path))
    monkeypatch.setattr(cli, "Store", lambda *a, **k: store)
    plan.save_proposals("2026-12-12", PROPOSALS)
    return cfg


def test_whatsapp_propose_writes_message_no_telegram(wa, facts, store, tmp_path):
    from conftest import FakeAdapter, FakeLlm
    from discovery.models import Candidate
    tg = FakeTg()
    cli.cmd_propose(wa, facts, __import__("datetime").date(2026, 12, 12),
                    adapters=[FakeAdapter("gsc", [Candidate("الصيغة التنفيذية", "gsc", rank=1)])],
                    llm=FakeLlm(by_title={"الصيغة": {"demand": 9, "gap": 9, "freshness": 4,
                                                     "lead_value": 8}}),
                    store=store, tg=tg)
    assert tg.sent == []
    text = plan.load_message("2026-12-12")
    assert text and "الصيغة التنفيذية" in text and "✅" in text
    assert "ابعت رقم" in text


def test_whatsapp_show_first_three(wa, capsys):
    assert cli.cmd_show(wa, "2026-12-12") == 0
    out = capsys.readouterr().out
    assert "الصيغة التنفيذية" in out and "نفقة العدة" not in out


def test_whatsapp_show_more(wa, capsys):
    assert cli.cmd_show(wa, "2026-12-12", ranks="4-6") == 0
    out = capsys.readouterr().out
    assert "نفقة العدة" in out and "اقتراحات تانية" in out


def test_whatsapp_answer_records_choice(wa):
    assert cli.cmd_answer(wa, "2026-12-12", choice=1) == 0
    decision = plan.load_decision("2026-12-12")
    assert decision["chosen_by"] == "user"
    assert decision["topic"]["title_ar"] == "الصيغة التنفيذية"


def test_whatsapp_answer_refuses_missing_facts(wa):
    assert cli.cmd_answer(wa, "2026-12-12", choice=2) == 3
    assert plan.load_decision("2026-12-12") is None


def test_whatsapp_answer_skip(wa):
    assert cli.cmd_answer(wa, "2026-12-12", skip=True) == 0
    assert plan.load_decision("2026-12-12")["skipped"] is True


def test_whatsapp_decide_uses_the_file(wa, facts, store):
    cli.cmd_answer(wa, "2026-12-12", choice=1)
    assert cli.cmd_decide(wa, facts, "2026-12-12", once=True) == 0


def test_whatsapp_decide_waits_then_auto(wa, facts, store):
    assert cli.cmd_decide(wa, facts, "2026-12-12", once=True) == 3
    assert cli.cmd_decide(wa, facts, "2026-12-12", once=False) == 0
    decision = plan.load_decision("2026-12-12")
    assert decision["chosen_by"] == "auto"


# ---------- الأمان: التوكن ما يظهرش ----------
def test_token_never_in_messages_or_errors():
    tg = FakeTg()
    redacted = tg._redact("خطأ في https://api.telegram.org/bottok-123456789/sendMessage")
    assert "tok-123456789" not in redacted
    assert "***" in redacted
