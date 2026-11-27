from datetime import datetime, timedelta

from lab.shadow_veto import ClosedTrade, IntelRow, evaluate, gate, parse_risk_level

T0 = datetime(2026, 1, 5, 14, 0)


def test_parse():
    assert parse_risk_level("blah\nRISK_LEVEL: high\n") == "HIGH"
    assert parse_risk_level("no FOMC this week") is None


def test_shadow_never_blocks():
    assert gate("HIGH", enforce=False) == (True, "shadow: would have blocked")
    assert gate("HIGH", enforce=True)[0] is False
    assert gate("LOW", enforce=True)[0] is True


def test_evaluate_needs_enough_data():
    trades = [ClosedTrade(T0 + timedelta(days=1), -100)]
    intel = [IntelRow(T0, "HIGH")]
    assert evaluate(trades, intel)["verdict"] == "INSUFFICIENT_DATA"


def test_evaluate_detects_helpful_filter():
    intel, trades = [], []
    for i in range(40):
        at = T0 + timedelta(days=i)
        lvl = "HIGH" if i % 5 == 0 else "LOW"
        intel.append(IntelRow(at, lvl))
        trades.append(ClosedTrade(at + timedelta(hours=1), -300 if lvl == "HIGH" else 50))
    r = evaluate(trades, intel)
    assert r["vetoed"] == 8 and r["verdict"] == "FILTER_HELPS"
    assert r["with_veto"]["expectancy"] > r["baseline"]["expectancy"]
