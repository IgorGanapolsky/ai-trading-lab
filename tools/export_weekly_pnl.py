"""Build the public weekly P&L file from a private paired-trade ledger.

Only aggregates leave the private repo: week, number of closes, wins, losses,
realized P&L and the strategy family. No order ids, account ids, strikes,
expiries, deltas, credits, fills or timestamps finer than a week.

Usage:
    python tools/export_weekly_pnl.py PRIVATE_LEDGER.json docs/data/weekly_pnl.json
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ALLOWED_FAMILIES = {"iron_condor": "Iron condor (retired)", "spy_put_credit": "Put credit spread"}


def week_start(ts: str) -> date:
    d = datetime.fromisoformat(ts.replace("Z", "+00:00")).date()
    return d - timedelta(days=d.weekday())


def build(trades: list[dict], account_type: str, as_of: str) -> dict:
    weeks: dict[date, dict] = defaultdict(lambda: {"closes": 0, "wins": 0, "losses": 0, "realized_pnl": 0.0})
    gross_win = gross_loss = 0.0
    families: dict[str, int] = defaultdict(int)
    for t in trades:
        if t.get("status", "closed") != "closed" or t.get("exit_time") is None:
            continue
        pnl = float(t["realized_pnl"])
        w = weeks[week_start(t["exit_time"])]
        w["closes"] += 1
        w["realized_pnl"] += pnl
        if pnl > 0:
            w["wins"] += 1
            gross_win += pnl
        elif pnl < 0:
            w["losses"] += 1
            gross_loss += -pnl
        families[ALLOWED_FAMILIES.get(t.get("strategy_family") or t.get("strategy"), "Other")] += 1

    rows, cum = [], 0.0
    for wk in sorted(weeks):
        w = weeks[wk]
        cum += w["realized_pnl"]
        rows.append({"week_start": wk.isoformat(), **w, "realized_pnl": round(w["realized_pnl"], 2),
                     "cumulative_pnl": round(cum, 2)})
    n = sum(r["closes"] for r in rows)
    wins = sum(r["wins"] for r in rows)
    return {
        "schema": "ai-trading-lab/weekly-pnl/v1",
        "account_type": account_type,
        "as_of": as_of,
        "currency": "USD",
        "summary": {
            "closed_trades": n,
            "wins": wins,
            "losses": sum(r["losses"] for r in rows),
            "win_rate_pct": round(100 * wins / n, 2) if n else None,
            "realized_pnl": round(cum, 2),
            "profit_factor": round(gross_win / gross_loss, 2) if gross_loss else None,
            "expectancy_per_trade": round(cum / n, 2) if n else None,
            "by_strategy_family": dict(families),
        },
        "weeks": rows,
    }


def main(argv: list[str]) -> int:
    src, dst = Path(argv[1]), Path(argv[2])
    ledger = json.loads(src.read_text())
    as_of = (ledger.get("meta", {}).get("last_sync") or datetime.now(timezone.utc).isoformat())[:10]
    out = build(ledger["trades"], account_type="paper", as_of=as_of)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(out, indent=2) + "\n")
    print(f"wrote {dst}: {out['summary']['closed_trades']} closes, {len(out['weeks'])} weeks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
