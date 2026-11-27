"""Shadow-mode AI risk check.

An LLM with live market search (for example Perplexity's finance search) is
asked before each planned entry: "Is there macro or event risk right now?"
It must answer with a machine-readable line: RISK_LEVEL: LOW|MEDIUM|HIGH.

In shadow mode the verdict is only logged ("would block"). It is enforced only
after an offline join shows it would have improved results. That stops a new
filter from silently changing a running experiment.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

_LEVEL = re.compile(r"RISK_LEVEL:\s*(LOW|MEDIUM|HIGH)\b", re.IGNORECASE)


def parse_risk_level(answer: str) -> str | None:
    """Return LOW/MEDIUM/HIGH from the model answer, or None if absent."""
    m = _LEVEL.search(answer or "")
    return m.group(1).upper() if m else None


def would_block(level: str | None) -> bool:
    return level == "HIGH"


def gate(level: str | None, enforce: bool) -> tuple[bool, str]:
    """Return (allowed, note). Shadow mode never blocks."""
    if not would_block(level):
        return True, "no veto"
    if enforce:
        return False, "blocked by AI risk check"
    return True, "shadow: would have blocked"


@dataclass(frozen=True)
class IntelRow:
    at: datetime
    level: str | None


@dataclass(frozen=True)
class ClosedTrade:
    entered_at: datetime
    pnl: float


def _stats(pnls: list[float]) -> dict:
    wins = sum(p for p in pnls if p > 0)
    losses = -sum(p for p in pnls if p < 0)
    return {
        "n": len(pnls),
        "expectancy": round(sum(pnls) / len(pnls), 2) if pnls else None,
        "profit_factor": round(wins / losses, 2) if losses else None,
    }


def evaluate(trades: list[ClosedTrade], intel: list[IntelRow], min_matched: int = 30,
             min_vetoed: int = 5) -> dict:
    """Join each trade to the latest intel before its entry; compare with/without veto."""
    intel = sorted(intel, key=lambda r: r.at)
    matched: list[tuple[ClosedTrade, str | None]] = []
    for t in trades:
        prior = [r for r in intel if r.at <= t.entered_at]
        if prior:
            matched.append((t, prior[-1].level))
    baseline = [t.pnl for t, _ in matched]
    kept = [t.pnl for t, lvl in matched if not would_block(lvl)]
    vetoed = len(baseline) - len(kept)
    base, filt = _stats(baseline), _stats(kept)
    if len(matched) < min_matched or vetoed < min_vetoed:
        verdict = "INSUFFICIENT_DATA"
    elif (filt["expectancy"] or 0) > (base["expectancy"] or 0):
        verdict = "FILTER_HELPS"
    else:
        verdict = "FILTER_DOES_NOT_HELP"
    return {"baseline": base, "with_veto": filt, "vetoed": vetoed, "verdict": verdict}
