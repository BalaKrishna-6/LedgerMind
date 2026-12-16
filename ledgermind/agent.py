"""The loop: match -> recall -> recommend -> clerk decides -> retain."""
import json

from .checks import ACTIONS, find_exceptions, guardrail


class Agent:
    def __init__(self, memory, reasoner, state_path=None):
        self.memory, self.reasoner = memory, reasoner
        self.seen = set()
        self.state_path = state_path
        if state_path and state_path.exists():
            # Survive restarts: same bank, and duplicates are still caught.
            state = json.loads(state_path.read_text(encoding="utf-8"))
            self.seen = set(state["seen"])
            self.memory.bank_id = state["bank_id"]

    def _save(self):
        if self.state_path:
            state = {"bank_id": self.memory.bank_id, "seen": sorted(self.seen)}
            self.state_path.write_text(json.dumps(state), encoding="utf-8")

    def review(self, invoice, use_memory=True):
        exceptions = find_exceptions(invoice, self.seen)
        if not exceptions:
            return {"action": "approve", "confidence": 1.0, "reason": "Three-way match is clean.",
                    "evidence": [], "exceptions": [], "memories": [], "guardrail": False}
        memories = []
        if use_memory:
            types = ", ".join(e["type"] for e in exceptions)
            memories = self.memory.recall(f"How did we resolve {types} for vendor {invoice['vendor']}?")
        rec = self.reasoner.recommend(invoice, exceptions, memories)
        control = guardrail(exceptions)
        if control:
            rec.update(action=control[0], reason=control[1], confidence=1.0)
        rec.update(exceptions=exceptions, memories=memories, guardrail=bool(control))
        return rec

    def decide(self, invoice, action, note, recommended=None):
        if action not in ACTIONS:
            raise ValueError(f"action must be one of {ACTIONS}")
        exceptions = find_exceptions(invoice, self.seen)
        types = ",".join(e["type"] for e in exceptions) or "none"
        details = "; ".join(e["detail"] for e in exceptions)
        verdict = ""
        if recommended:
            verdict = " The clerk agreed with the agent." if recommended == action else \
                f" The clerk overrode the agent, which suggested {recommended}."
        content = (f"AP exception case. Vendor {invoice['vendor']}, invoice {invoice['invoice_no']} "
                   f"dated {invoice['date']}, exceptions={types} ({details}). "
                   f"Clerk decision={action}. Clerk note: {note.strip().rstrip('.') or 'none'}.{verdict}")
        self.memory.retain(content, "accounts payable exception resolution",
                           f"{invoice['date']}T10:00:00Z")
        self.seen.add(invoice["invoice_no"])
        self._save()
        return content

    def briefing(self, vendor):
        return self.memory.reflect(
            f"Brief an AP clerk on vendor {vendor}: recurring invoice problems, how they were "
            "resolved, any conditions or thresholds, and what to check next time.")

    def reset(self):
        self.memory.reset()
        self.seen.clear()
        self._save()
