# LedgerMind: an accounts payable agent that learns from every exception

Clean invoices are easy. The painful ones are exceptions: short deliveries, price rises, unplanned
freight. The right answer usually lives in a senior clerk's head. LedgerMind stores each decision in
[Hindsight](https://hindsight.vectorize.io/) and uses it on the next similar invoice.

## Run it
```bash
pip install -r requirements.txt
cp .env.example .env        # add your Hindsight and Groq keys
python -m ledgermind.app    # http://127.0.0.1:5000
```
No keys yet? `OFFLINE=1 python -m ledgermind.app` runs the UI with a simple stand-in
(word-overlap store and majority vote). It is **not** Hindsight; do not use it in the demo.

## How Hindsight is used
| Step | Call | What happens |
|---|---|---|
| Clerk decides | `retain` | Case, exception, decision, reason, and whether the agent was overruled |
| New exception | `recall` | Past cases for this vendor and exception type |
| Before calling a vendor | `reflect` | A briefing on recurring problems and thresholds |

Recalled memories go to the LLM (`openai/gpt-oss-120b` on Groq) as evidence. The UI shows the
answer with and without memory side by side.

## Design
- `checks.py`: PO / receipt / invoice matching in plain code, so the LLM does no arithmetic.
- **Fixed controls:** duplicates are rejected and bank account changes are held, whatever memory says.
- `reasoner.py`: JSON mode (no tool calling), validation, retries, and a safe "hold" fallback.
- `memory.py`: Hindsight REST API with retries and clear errors.

## Measure the learning
```bash
python scripts/evaluate.py
```
Replays 0, 5 and 10 past cases and counts how often the agent matches the trained clerk on 6 new
invoices. It writes to the configured bank under a fresh suffix. Quote only numbers from a real run.

## Tests
`pytest` runs offline with fake HTTP sessions.

## Limits
Data is synthetic. The set is small. There is no login or ERP connection, and the server is meant to
run locally. "Forget everything" switches to a new bank; delete old banks in the Hindsight UI.
