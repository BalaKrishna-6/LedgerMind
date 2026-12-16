"""Measures the learning curve: how often the agent matches the trained clerk after 0, 5 and 10 cases.

    python scripts/evaluate.py            # real Hindsight + Groq (needs .env)
    python scripts/evaluate.py --offline  # plumbing check only, not a result to quote
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ledgermind.app import build_agent, load  # noqa: E402
from ledgermind.config import load_env  # noqa: E402


def run(agent, checkpoints=(0, 5, 10)):
    history, inbox = load("history"), load("inbox")
    agent.reset()
    learned, rows = 0, []
    for n in checkpoints:
        for c in history[learned:n]:
            agent.decide(c["invoice"], c["action"], c["note"])
        learned = n
        hits = [agent.review(c["invoice"])["action"] == c["action"] for c in inbox]
        rows.append((n, sum(hits), len(hits)))
    return rows


if __name__ == "__main__":
    load_env()
    offline = "--offline" in sys.argv
    if offline:
        print("OFFLINE stand-in: checks the plumbing only. Do not quote these numbers.")
    for n, ok, total in run(build_agent(offline or os.getenv("OFFLINE") == "1")):
        print(f"after {n:>2} past cases: {ok}/{total} decisions match the clerk")
