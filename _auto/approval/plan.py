"""بناء الاقتراحات: أعلى ١٠ مواضيع + حالة الوقائع + زاوية مقترحة، وحفظهم."""
import json
import os

from discovery import facts_gate
from discovery.discover import collect_and_rank
from discovery.store import Store


def _paths():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    state = os.environ.get("MEDAD_STATE_DIR") or os.path.join(here, "state")
    return here, state


def proposals_path(run_date):
    _, state = _paths()
    return os.path.join(state, "proposals-%s.json" % run_date)


def build_proposals(cfg, facts, today, *, llm=None, adapters=None, store=None,
                    limit=None, log=print):
    """بيرجع (proposals, discovery_result). الاقتراح رقمه rank من ١."""
    dcfg = cfg.get("discovery") or {}
    limit = int(limit or (cfg.get("approval") or {}).get("proposals_saved", 10))
    topics, result = collect_and_rank(cfg, facts, today=today, llm=llm, adapters=adapters,
                                      store=store, log=log)
    max_age = int(dcfg.get("facts_max_age_months", 12))
    proposals = []
    for rank, t in enumerate(topics[:limit], 1):
        ok, matched, why = facts_gate.find_facts(t.title_ar, t.area, facts, max_age, today)
        proposals.append({
            "run_date": str(today),
            "rank": rank,
            "topic": t.title_ar,
            "area": t.area,
            "score": t.final_score,
            "scores": t.scores,
            "bucket": t.bucket,
            "sources": t.sources,
            "reasons": {"why": (t.signals or {}).get("why") or "", "sources": t.sources},
            "facts_status": "ok" if ok else "missing",
            "facts_reason": why,
            "facts_ids": [f.get("id") for f in matched],
            "angle": (t.signals or {}).get("angle") or t.title_ar,
        })
    return proposals, result


def save_proposals(run_date, proposals, result=None):
    _, state = _paths()
    os.makedirs(state, exist_ok=True)
    path = proposals_path(run_date)
    payload = {"run_date": str(run_date), "proposals": proposals}
    if result is not None:
        payload["sources"] = result.sources
        payload["reason"] = result.reason
        payload["gemini_requests"] = result.gemini_requests
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    return path


def load_proposals(run_date):
    path = proposals_path(run_date)
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _state_path(name, run_date):
    _, state = _paths()
    os.makedirs(state, exist_ok=True)
    return os.path.join(state, "%s-%s.json" % (name, run_date))


def save_approval(run_date, data):
    path = _state_path("approval", run_date)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    return path


def load_approval(run_date):
    path = _state_path("approval", run_date)
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_message(run_date, text, kind="proposals"):
    _, state = _paths()
    os.makedirs(state, exist_ok=True)
    path = os.path.join(state, "message-%s-%s.txt" % (kind, run_date))
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def load_message(run_date, kind="proposals"):
    _, state = _paths()
    path = os.path.join(state, "message-%s-%s.txt" % (kind, run_date))
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        return f.read()


def save_decision(run_date, decision):
    path = _state_path("decision", run_date)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(decision, f, ensure_ascii=False, indent=1)
    return path


def load_decision(run_date):
    path = _state_path("decision", run_date)
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def find_weekly_topic(today, lookback_days=8):
    """موضوع اتعتمد في خطة الأسبوع وواقع على النهاردة."""
    here, state = _paths()
    if not os.path.isdir(state):
        return None
    today = str(today)
    names = sorted(n for n in os.listdir(state) if n.startswith("decision-"))
    for name in reversed(names[-lookback_days:]):
        try:
            with open(os.path.join(state, name), encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            continue
        for topic in data.get("weekly") or []:
            if str(topic.get("plan_date") or "") == today:
                return topic
    return None


def store_proposals(run_date, proposals, store=None):
    """نسخة في Supabase للوحة التحكم. لو مش متظبط، بنكمّل عادي."""
    store = store or Store()
    saved = 0
    for p in proposals:
        row = {"run_date": str(run_date), "rank": p["rank"], "topic": p["topic"],
               "score": p["score"], "reasons": p["reasons"],
               "facts_status": p["facts_status"], "status": "proposed"}
        if store.insert("topic_proposals", row) == "supabase":
            saved += 1
    return saved
