import json

import requests

from ledgermind.agent import Agent
from ledgermind.app import build_agent, create_app, load
from ledgermind.checks import find_exceptions
from ledgermind.memory import HindsightMemory, MemoryError_
from ledgermind.reasoner import GroqReasoner, parse


class Resp:
    def __init__(self, data, status=200):
        self.data, self.status_code, self.ok, self.text = data, status, status < 400, str(data)

    def json(self):
        return self.data

    def raise_for_status(self):
        if not self.ok:
            raise requests.HTTPError(str(self.status_code))


class Session:
    def __init__(self, *replies):
        self.replies, self.calls, self.headers = list(replies), [], {}

    def post(self, url, json=None, **kw):
        self.calls.append((url, json))
        return self.replies.pop(0)


def client():
    return create_app(build_agent(offline=True)).test_client()


def test_clean_invoice_has_no_exceptions():
    inv = dict(load("inbox")[0]["invoice"], unit_price=42)
    assert find_exceptions(inv) == []


def test_memory_changes_the_recommendation():
    c = client()
    req = {"invoice_no": "DS-371"}
    assert c.post("/api/review", json=req).get_json()["action"] == "hold"
    c.post("/api/seed")
    assert c.post("/api/review", json=req).get_json()["action"] == "short_pay"
    assert c.post("/api/review", json=dict(req, use_memory=False)).get_json()["memories"] == []


def test_bank_change_is_held_even_if_history_says_approve():
    agent = build_agent(offline=True)
    inv = load("inbox")[-1]["invoice"]
    agent.memory.retain(f"Vendor {inv['vendor']} exceptions=bank_change Clerk decision=approve", "x")
    rec = agent.review(inv)
    assert rec["action"] == "hold" and rec["guardrail"]


def test_duplicate_is_rejected_and_cannot_be_decided_twice():
    c = client()
    body = {"invoice_no": "SP-152", "action": "approve", "note": ""}
    assert c.post("/api/decide", json=body).status_code == 200
    assert c.post("/api/decide", json=body).status_code == 400
    assert c.post("/api/review", json=body).get_json()["action"] == "reject"


def test_bad_input():
    c = client()
    assert c.post("/api/review", json={"invoice_no": "nope"}).status_code == 400
    assert c.post("/api/decide", json={"invoice_no": "SP-152", "action": "pay_twice"}).status_code == 400


def test_hindsight_request_shapes():
    s = Session(Resp({}), Resp({"results": [{"text": "a"}]}), Resp({"text": "brief"}))
    m = HindsightMemory("https://h.example/", "k", "b", session=s)
    m.retain("fact", "ctx")
    assert m.recall("q") == ["a"]
    assert m.reflect("q") == "brief"
    assert [u.split("/banks/")[1] for u, _ in s.calls] == ["b/memories", "b/memories/recall", "b/reflect"]
    assert s.calls[0][1] == {"items": [{"content": "fact", "context": "ctx"}], "async": False}
    assert s.headers["Authorization"] == "Bearer k"


def test_hindsight_auth_failure_is_reported():
    m = HindsightMemory("https://h.example", "bad", "b", session=Session(Resp({}, 401)))
    try:
        m.recall("q")
    except MemoryError_ as exc:
        assert "401" in str(exc)
    else:
        raise AssertionError("expected MemoryError_")


def test_groq_retries_bad_output(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    good = json.dumps({"action": "hold", "confidence": 2, "reason": "r"})
    reply = lambda t: Resp({"choices": [{"message": {"content": t}}]})
    r = GroqReasoner("k", "m", session=Session(reply("oops"), reply(good)))
    out = r.recommend({}, [], [])
    assert out["action"] == "hold" and out["confidence"] == 1.0
    down = GroqReasoner("k", "m", session=Session(*[Resp({}, 500)] * 3))
    assert down.recommend({}, [], [])["action"] == "hold"


def test_parse_rejects_unknown_action():
    try:
        parse('{"action": "wire_money"}')
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_reset_forgets():
    agent = build_agent(offline=True)
    agent.memory.retain("x", "y")
    agent.reset()
    assert agent.memory.recall("x") == []


def test_state_survives_restart(tmp_path):
    path = tmp_path / "state.json"
    inv = load("inbox")[0]["invoice"]
    first = Agent(build_agent(offline=True).memory, build_agent(offline=True).reasoner, path)
    first.decide(inv, "approve", "")
    again = Agent(first.memory, first.reasoner, path)
    assert again.review(inv)["action"] == "reject"
