# Safety gates: how the lab keeps AI from losing real money

**Summary:** Every order that opens new risk must pass every gate in [`lab/gates.py`](../lab/gates.py).
Each refusal carries a reason. Orders that close risk are never blocked.

| Gate | Refuses new risk when | Why |
|---|---|---|
| Kill switch | The strategy family is not the active one, or it was killed | Retired strategies cannot sneak back in |
| Paper/live gate | The order targets live money while `paper_only` or `live_blocked` is set | Real money waits for evidence |
| Edge gate | Fewer than 30 paired closes, expectancy <= 0, or profit factor <= 1.05 | Win rate alone can hide a losing strategy |
| Defined risk | The order has undefined risk (for example a naked option) | Losses must be capped before entry |
| Risk budget | Max loss is above 1% of account equity | One bad trade cannot sink the account |
| Clean inventory | Broker positions do not match the trade journal | Exits and stops break on a mismatched book |
| Fresh broker state | The broker snapshot is stale | Decisions on old data are guesses |

## Kill criteria for a strategy

A strategy is retired, not tuned, if after 30 validation trades its expectancy is <= 0 or its profit
factor is <= 1.0, if it hits 3 maximum-loss stops in a row, or if the account draws down more than
10% from the cohort start. The iron condor was retired this way in July 2026.
