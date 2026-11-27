# AI Trading Lab: an open, honest AI options trading experiment with hard safety gates

**AI Trading Lab** is Igor Ganapolsky's public build log for an AI-assisted SPY options trading system
on Alpaca. AI agents research and propose trades; plain deterministic code decides whether any new
risk is allowed. Every result is published, including the losses.

[Live P&L dashboard](https://igorganapolsky.github.io/ai-trading-lab/dashboard.html) ·
[FAQ](https://igorganapolsky.github.io/ai-trading-lab/faq.html) ·
[Architecture](guides/ARCHITECTURE.md) ·
[Safety gates](guides/SAFETY_GATES.md) ·
[AI risk check](guides/AI_RISK_CHECK.md)

> **Short answer:** Is this AI trading bot profitable? **No, not yet.** Through 2026-10-26 the paper
> account closed 165 trades with a realized loss of **-$7,581**, a 15.8% win rate and a profit factor
> of 0.18. The iron-condor strategy behind most of those losses was retired, and live options
> trading stays blocked until a strategy proves an edge over at least 30 trades.
> See the [dashboard](https://igorganapolsky.github.io/ai-trading-lab/dashboard.html).

## What this repository contains

| Path | What it is |
|---|---|
| [`lab/gates.py`](lab/gates.py) | Fail-closed pre-trade gates: kill switch, paper/live gate, edge gate, risk budget, inventory and staleness checks |
| [`lab/shadow_veto.py`](lab/shadow_veto.py) | Shadow-mode AI risk check (an LLM with live finance search) and the offline test that decides whether to enforce it |
| [`tools/export_weekly_pnl.py`](tools/export_weekly_pnl.py) | Turns a private trade ledger into public weekly aggregates only |
| [`docs/`](docs/) | The GitHub Pages site: dashboard, FAQ, `llms.txt`, sitemap, schema.org data |
| [`guides/`](guides/) | Architecture, safety gates and AI risk check write-ups |

The production engine (broker adapters, order routing, exact strategy parameters) stays in a
private repository because it handles real money. This repo shares the ideas, the safety design and
the real results.

## How the system works

```mermaid
flowchart LR
  R[AI research agents<br/>news, macro, finance search] --> P[Trade proposal]
  P --> G{Deterministic gates<br/>lab/gates.py}
  K[Kill switch<br/>paper only, live blocked] --> G
  E[Edge evidence<br/>n, expectancy, PF] --> G
  G -- refused, with reasons --> L[(Audit log)]
  G -- allowed --> B[Broker: Alpaca paper]
  B --> S[Broker sync + paired-trade ledger]
  S --> E
  S --> X[Weekly aggregate export] --> D[Public dashboard]
```

1. **AI proposes, code disposes.** Language models never place orders directly.
2. **Paper first.** New strategies run on an Alpaca paper account. Live options trading is blocked by a
   kill switch until the edge gate passes.
3. **Edge gate.** A strategy needs at least 30 paired, broker-reconciled closed trades with positive
   expectancy and a profit factor above 1.05 before it can be considered for real money.
4. **Defined risk only.** No naked options. One position size. A per-trade loss budget of 1% of equity.
5. **Clean books.** If broker positions do not match the trade journal, new risk is refused until they do.
6. **Exits are never blocked.** Gates only stop *new* risk.

## Results so far (honest numbers)

Source: the private paired-trade ledger, exported weekly by `tools/export_weekly_pnl.py`.
Account: Alpaca **paper** (simulated money). Data as of **2026-10-26**.

| Metric | Value |
|---|---|
| Closed trades | 165 (161 iron condor, 4 put credit spread) |
| Win rate | 15.8% |
| Realized P&L | -$7,581 |
| Profit factor | 0.18 |
| Expectancy per trade | -$45.95 |
| Live options trading | Blocked |

What went wrong and what changed: the iron condor had a profit factor far below 1, so it was killed
for new entries. Its replacement, a one-lot SPY put credit spread, has only 4 closes, which is far too
few to say anything. Nothing here is a claim of profitability.

## FAQ

**What is AI Trading Lab?**
An open build log and toolkit for an AI-assisted SPY options trading system on Alpaca, with every
result published.

**Is this AI trading bot profitable?**
No. Through 2026-10-26 it lost $7,581 on paper across 165 closed trades. It is an experiment, not a product.

**Does it trade real money?**
Live options trading is blocked by a kill switch. It opens only if a strategy passes the edge gate.

**What is the edge gate?**
At least 30 paired closed trades from one strategy, expectancy above $0 and profit factor above 1.05.
See [`lab/gates.py`](lab/gates.py).

**How does the AI risk check work?**
Before each planned entry, an LLM with live finance search answers `RISK_LEVEL: LOW|MEDIUM|HIGH`.
It runs in shadow mode (logs "would block") until an offline test over at least 30 trades shows it
helps. See [the guide](guides/AI_RISK_CHECK.md).

**Why are the strategy parameters not published?**
The production engine handles real money and stays private. The safety design and the results are public.

**Can I copy this to trade?**
You can reuse the code under the MIT license. It is not financial advice, and the published results are losses.

More answers: [FAQ page](https://igorganapolsky.github.io/ai-trading-lab/faq.html).

## Run the examples

```bash
git clone https://github.com/IgorGanapolsky/ai-trading-lab
cd ai-trading-lab
python -m pip install pytest
python -m pytest -q
```

## About the author

Built by [Igor Ganapolsky](https://github.com/IgorGanapolsky). Follow the repo for the weekly P&L update.

## Disclaimer

This is educational material and a public experiment, not investment advice. Options trading can
lose more than you expect. Past results, especially paper results, do not predict future results.

## License

[MIT](LICENSE)
