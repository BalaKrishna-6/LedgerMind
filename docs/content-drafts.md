# Content drafts
Check these against the official content guide, and make each team member's version their own.

## Article
**Teaching an accounts payable agent the rules nobody wrote down**

Every AP team has rules that live in someone's head. One vendor ships in two lots. Another's freight
is fine below a limit agreed over email. A new clerk, or a stateless chatbot, holds everything and
asks around.

We built LedgerMind to remember. It first matches invoice, purchase order and goods receipt in
ordinary code. When something is off, it recalls past cases from Hindsight and recommends approve,
short pay, hold or reject, showing the evidence. The clerk has the final say, and that decision and
reason are retained for next time.

Two design choices mattered. First, we store the reason and whether the clerk overruled the agent,
not just the outcome. Second, memory never overrides controls: duplicates and bank account changes
are blocked in code, because a history of approvals must not make fraud easier.

What happened when we ran it: [add your evaluate.py result and one thing that surprised you].

## Social post
Our agent learned that "9 units short" means short pay for one vendor and "wait for lot two" for
another. LedgerMind is an accounts payable exception agent with memory, built on @Hindsight by
Vectorize for a hackathon. Repo: [link] · Demo: [link]

## Video outline (60 to 90 seconds)
Problem (15s), the no-memory answer (15s), load history and compare (30s), fraud control (15s), what you learned (15s).
