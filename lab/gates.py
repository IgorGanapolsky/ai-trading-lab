"""Fail-closed gates that every new order must pass before it reaches a broker.

The idea: an AI agent may *propose* trades, but plain deterministic code decides
whether any new risk is allowed. Each gate returns a reason, so a refusal is
auditable. Closing existing risk is never blocked by these gates.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class KillSwitch:
    """Which strategy family may open new risk, and whether live money is allowed."""

    active_family: str
    killed_families: frozenset[str] = frozenset()
    paper_only: bool = True
    live_blocked: bool = True


@dataclass(frozen=True)
class EdgeEvidence:
    """Paired, broker-reconciled closed trades for ONE strategy family."""

    closed_trades: int
    expectancy: float
    profit_factor: float


@dataclass(frozen=True)
class EdgeThreshold:
    min_closed_trades: int = 30
    min_expectancy: float = 0.0  # strictly greater than
    min_profit_factor: float = 1.05  # strictly greater than


@dataclass(frozen=True)
class OrderIntent:
    family: str
    environment: str  # "paper" or "live"
    opens_risk: bool  # False for closing orders
    defined_risk: bool
    max_loss: float
    account_equity: float


@dataclass
class Decision:
    allowed: bool
    reasons: list[str] = field(default_factory=list)


def has_edge(e: EdgeEvidence, t: EdgeThreshold = EdgeThreshold()) -> bool:
    return (
        e.closed_trades >= t.min_closed_trades
        and e.expectancy > t.min_expectancy
        and e.profit_factor > t.min_profit_factor
    )


def check(
    order: OrderIntent,
    switch: KillSwitch,
    evidence: EdgeEvidence,
    inventory_clean: bool,
    broker_state_fresh: bool,
    max_loss_pct_of_equity: float = 0.01,
) -> Decision:
    """Return whether the order may be sent, and every reason it may not."""
    if not order.opens_risk:
        return Decision(True, ["closing order: gates do not block exits"])

    reasons: list[str] = []
    if order.family in switch.killed_families or order.family != switch.active_family:
        reasons.append(f"family '{order.family}' is not the active family")
    if order.environment == "live" and (switch.paper_only or switch.live_blocked):
        reasons.append("live trading is blocked by the kill switch")
    if order.environment == "live" and not has_edge(evidence):
        reasons.append("no proven edge yet (needs n>=30, expectancy>0, PF>1.05)")
    if not order.defined_risk:
        reasons.append("undefined-risk orders are never allowed")
    if order.max_loss > max_loss_pct_of_equity * order.account_equity:
        reasons.append("max loss exceeds the per-trade risk budget")
    if not inventory_clean:
        reasons.append("open inventory does not match the journal")
    if not broker_state_fresh:
        reasons.append("broker snapshot is stale")
    return Decision(not reasons, reasons)
