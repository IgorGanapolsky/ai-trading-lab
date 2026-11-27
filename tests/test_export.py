import json

from tools.export_weekly_pnl import build

TRADES = [
    {"exit_time": "2026-03-02T15:00:00+00:00", "realized_pnl": 50, "strategy": "spy_put_credit",
     "order_ids": ["SECRET"], "strikes": [500, 495], "status": "closed"},
    {"exit_time": "2026-03-04T15:00:00+00:00", "realized_pnl": -150, "strategy": "spy_put_credit",
     "status": "closed"},
    {"exit_time": "2026-03-10T15:00:00+00:00", "realized_pnl": 20, "strategy": "iron_condor",
     "status": "closed"},
]


def test_weekly_aggregation():
    out = build(TRADES, "paper", "2026-03-11")
    assert [w["week_start"] for w in out["weeks"]] == ["2026-03-02", "2026-03-09"]
    assert out["weeks"][0]["realized_pnl"] == -100 and out["weeks"][1]["cumulative_pnl"] == -80
    assert out["summary"]["profit_factor"] == round(70 / 150, 2)


def test_no_private_fields_leak():
    text = json.dumps(build(TRADES, "paper", "2026-03-11"))
    for banned in ("SECRET", "order_ids", "strikes", "500", "15:00"):
        assert banned not in text
