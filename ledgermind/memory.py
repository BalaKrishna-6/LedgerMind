"""Memory backends. HindsightMemory is the real one; LocalMemory exists for tests and offline UI work."""
import re
import time
import uuid

import requests


class MemoryError_(RuntimeError):
    """Raised when the memory service cannot be reached or rejects a request."""


class HindsightMemory:
    name = "hindsight"

    def __init__(self, base_url, api_key, bank_id, session=None):
        self.base_url = base_url.rstrip("/")
        self.base_bank = self.bank_id = bank_id
        self.http = session or requests.Session()
        if api_key:
            self.http.headers["Authorization"] = f"Bearer {api_key}"

    def _post(self, suffix, body, timeout=90):
        url = f"{self.base_url}/v1/default/banks/{self.bank_id}/{suffix}"
        for attempt in range(3):
            try:
                resp = self.http.post(url, json=body, timeout=timeout)
            except requests.RequestException as exc:
                error = str(exc)
            else:
                if resp.ok:
                    return resp.json()
                if resp.status_code == 404 and suffix != "memories" and "Bank" in resp.text:
                    return {}  # a new bank has nothing stored until the first retain
                error = f"HTTP {resp.status_code}: {resp.text[:200]}"
                if resp.status_code < 500 and resp.status_code != 429:
                    break
            if attempt < 2:
                time.sleep(2 ** attempt)
        raise MemoryError_(f"Hindsight {suffix} failed: {error}")

    def retain(self, content, context, timestamp=None):
        item = {"content": content, "context": context}
        if timestamp:
            item["timestamp"] = timestamp
        # Synchronous so the very next invoice can already recall this decision.
        self._post("memories", {"items": [item], "async": False})

    def recall(self, query, limit=12):
        data = self._post("memories/recall", {"query": query})
        return [r["text"] for r in data.get("results", [])][:limit]

    def reflect(self, query):
        return self._post("reflect", {"query": query}).get("text", "")

    def reset(self):
        """Start a fresh bank. Old banks stay in Hindsight and can be deleted from its UI."""
        self.bank_id = f"{self.base_bank}-{uuid.uuid4().hex[:6]}"


class LocalMemory:
    """In-process word-overlap store. NOT Hindsight: only for tests and offline UI checks."""

    name = "local-stand-in"

    def __init__(self):
        self.items = []
        self.bank_id = "local"

    def retain(self, content, context, timestamp=None):
        self.items.append(content)

    def recall(self, query, limit=12):
        words = set(re.findall(r"\w+", query.lower()))
        scored = [(len(words & set(re.findall(r"\w+", t.lower()))), t) for t in self.items]
        return [t for score, t in sorted(scored, key=lambda s: -s[0]) if score][:limit]

    def reflect(self, query):
        hits = self.recall(query, 6)
        return "\n".join(f"- {h}" for h in hits) or "No history yet."

    def reset(self):
        self.items = []
