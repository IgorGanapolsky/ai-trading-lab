# AI risk check in shadow mode (Perplexity finance search)

**Summary:** Before each planned entry, an LLM with live finance search is asked whether macro or
event risk makes a new position unwise right now. It must answer with `RISK_LEVEL: LOW|MEDIUM|HIGH`.
The verdict is logged but not enforced until an offline test proves it helps.

## Why shadow mode

Adding a new veto in the middle of a 30-trade experiment changes the experiment. Shadow mode keeps the
strategy fixed while still collecting the AI's verdict before every entry.

## How it works

1. A scheduled job queries the model (Perplexity's Agent API `finance_search` tool in the private
   build) a few minutes before each entry slot. It has no broker credentials.
2. The answer is parsed with `parse_risk_level` in [`lab/shadow_veto.py`](../lab/shadow_veto.py). An explicit
   verdict line replaces keyword guessing, which misread phrases like "no FOMC this week" as risk.
3. Only the level, time and cost are stored, not the answer text.
4. `gate(level, enforce=False)` returns "shadow: would have blocked" for HIGH. Enforcement needs an
   explicit switch.
5. `evaluate()` joins each closed trade to the latest verdict before its entry and compares expectancy
   and profit factor with and without the veto.

## When it gets enforced

Only when `evaluate()` returns `FILTER_HELPS`, which needs at least 30 matched closed trades and at
least 5 that the veto would have skipped. Until then the verdict is `INSUFFICIENT_DATA`, which is the
status today.
