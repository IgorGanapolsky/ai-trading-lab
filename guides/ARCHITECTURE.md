# Architecture of an AI-assisted options trading lab

**Summary:** AI agents gather research and propose trades. A deterministic gate layer decides whether
new risk is allowed. A broker sync builds a paired-trade ledger, and that ledger is the only source for
performance numbers.

## Layers

| Layer | Job | Can it place an order? |
|---|---|---|
| Research agents (LLMs) | Read news, macro calendars and live finance search; write a structured note | No |
| Strategy planner | Turns market data into one candidate trade with exits defined up front | No, it only proposes |
| Gate layer (`lab/gates.py`) | Kill switch, paper/live gate, edge gate, risk budget, inventory and freshness checks | It allows or refuses |
| Broker adapter | Sends allowed orders to Alpaca (paper by default) | Yes, only after the gates |
| Broker sync | Pulls positions, orders and fills; pairs entries with exits | No |
| Ledger + export | Paired closed trades; weekly aggregates for the public dashboard | No |

## Design rules

- **One source of truth per question.** Broker state comes from the broker. Performance comes from
  paired closed trades only. Unmatched orders are never counted as trades.
- **Fail closed.** Missing data, stale snapshots or a mismatched book block new risk.
- **No parameter drift mid-experiment.** A strategy's rules are fixed for its whole 30-trade cohort. New
  filters run in shadow mode first (see [AI risk check](AI_RISK_CHECK.md)).
- **Scheduled, not 24/7 improvisation.** Entries run on fixed schedules; exits are managed by one owner
  process.
- **Secrets never in code.** Credentials come from the environment at run time.
