from core.config import load_config


def test_config_has_six_routes():
    cfg = load_config()
    assert [r.code for r in cfg.routes] == ["OKA", "FUK", "TYO", "OSA", "HKG", "GUM"]
    assert cfg.routes[2].serp_arrival == "NRT,HND"
    assert cfg.routes[3].tp_destination == "KIX"


def test_config_limits():
    cfg = load_config()
    assert cfg.origin == "ICN"
    assert cfg.deal_threshold == 0.15
    assert cfg.auto_monthly_cap == 200 and cfg.manual_monthly_cap == 50
    assert cfg.weekday_pairs == [(3, 6), (5, 1)]
