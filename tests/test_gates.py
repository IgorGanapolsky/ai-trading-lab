from lab.gates import EdgeEvidence, KillSwitch, OrderIntent, check, has_edge

SWITCH = KillSwitch(active_family="put_credit", killed_families=frozenset({"iron_condor"}))
NO_EDGE = EdgeEvidence(closed_trades=4, expectancy=-10, profit_factor=0.5)
EDGE = EdgeEvidence(closed_trades=40, expectancy=12, profit_factor=1.3)


def order(**kw):
    base = dict(family="put_credit", environment="paper", opens_risk=True, defined_risk=True,
                max_loss=450, account_equity=100_000)
    base.update(kw)
    return OrderIntent(**base)


def test_paper_order_passes_when_clean():
    assert check(order(), SWITCH, NO_EDGE, True, True).allowed


def test_killed_family_is_blocked():
    d = check(order(family="iron_condor"), SWITCH, NO_EDGE, True, True)
    assert not d.allowed and "active family" in d.reasons[0]


def test_live_blocked_even_with_edge():
    assert not check(order(environment="live"), SWITCH, EDGE, True, True).allowed


def test_live_needs_edge_when_switch_open():
    open_switch = KillSwitch("put_credit", paper_only=False, live_blocked=False)
    assert not check(order(environment="live"), open_switch, NO_EDGE, True, True).allowed
    assert check(order(environment="live"), open_switch, EDGE, True, True).allowed


def test_risk_budget_and_inventory_and_staleness():
    d = check(order(max_loss=5_000, defined_risk=False), SWITCH, NO_EDGE, False, False)
    assert len(d.reasons) == 4


def test_exits_are_never_blocked():
    assert check(order(opens_risk=False, family="iron_condor"), SWITCH, NO_EDGE, False, False).allowed


def test_edge_threshold_is_strict():
    assert not has_edge(EdgeEvidence(30, 0.0, 2.0))
    assert not has_edge(EdgeEvidence(30, 1.0, 1.05))
    assert not has_edge(EdgeEvidence(29, 5.0, 2.0))
    assert has_edge(EdgeEvidence(30, 0.01, 1.06))
