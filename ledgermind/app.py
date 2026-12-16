"""Flask web app. Run: python -m ledgermind.app"""
import json
import os

from flask import Flask, jsonify, request, send_from_directory

from .agent import Agent
from .config import ROOT, load_env
from .memory import HindsightMemory, LocalMemory, MemoryError_
from .reasoner import GroqReasoner, RuleReasoner


def load(name):
    return json.loads((ROOT / "data" / f"{name}.json").read_text(encoding="utf-8"))


def build_agent(offline=False, state_path=None):
    if offline:
        return Agent(LocalMemory(), RuleReasoner())
    missing = [k for k in ("HINDSIGHT_API_KEY", "GROQ_API_KEY") if not os.getenv(k)]
    if missing:
        raise SystemExit(f"Set {', '.join(missing)} in .env, or set OFFLINE=1 to try the UI without keys.")
    return Agent(
        HindsightMemory(os.getenv("HINDSIGHT_BASE_URL", "https://api.hindsight.vectorize.io"),
                        os.environ["HINDSIGHT_API_KEY"], os.getenv("HINDSIGHT_BANK_ID", "ledgermind-demo")),
        GroqReasoner(os.environ["GROQ_API_KEY"], os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")),
        state_path)


def create_app(agent):
    app = Flask(__name__, static_folder=None)
    inbox = {c["invoice"]["invoice_no"]: c["invoice"] for c in load("inbox")}
    last = {}

    def body():
        return request.get_json(silent=True) or {}

    def invoice():
        found = inbox.get(body().get("invoice_no"))
        if not found:
            raise ValueError("unknown invoice_no")
        return found

    @app.errorhandler(ValueError)
    def bad(exc):
        return jsonify(error=str(exc)), 400

    @app.errorhandler(MemoryError_)
    def unavailable(exc):
        return jsonify(error=str(exc)), 502

    @app.get("/")
    def index():
        return send_from_directory(ROOT / "static", "index.html")

    @app.get("/api/state")
    def state():
        return jsonify(inbox=list(inbox.values()), done=sorted(agent.seen),
                       memory=agent.memory.name, reasoner=agent.reasoner.name,
                       bank=agent.memory.bank_id)

    @app.post("/api/review")
    def review():
        inv = invoice()
        rec = agent.review(inv, bool(body().get("use_memory", True)))
        if body().get("use_memory", True):
            last[inv["invoice_no"]] = rec["action"]
        return jsonify(rec)

    @app.post("/api/decide")
    def decide():
        inv = invoice()
        if inv["invoice_no"] in agent.seen:
            raise ValueError("this invoice already has a decision")
        stored = agent.decide(inv, body().get("action"), str(body().get("note", ""))[:500],
                              last.get(inv["invoice_no"]))
        return jsonify(stored=stored)

    @app.post("/api/seed")
    def seed():
        for c in load("history"):
            if c["invoice"]["invoice_no"] not in agent.seen:
                agent.decide(c["invoice"], c["action"], c["note"])
        return jsonify(ok=True)

    @app.post("/api/briefing")
    def briefing():
        return jsonify(text=agent.briefing(invoice()["vendor"]))

    @app.post("/api/reset")
    def reset():
        agent.reset()
        last.clear()
        return jsonify(ok=True)

    return app


if __name__ == "__main__":
    load_env()
    offline = os.getenv("OFFLINE") == "1"
    state = None if offline else ROOT / ".state.json"  # offline memory is not persistent
    create_app(build_agent(offline, state)).run(port=int(os.getenv("PORT", "5000")))
