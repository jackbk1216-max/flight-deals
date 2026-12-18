from datetime import date, timedelta

from core.config import load_config
from core.deals import judge

CFG = load_config()
TODAY = date(2027, 1, 20)


def hist(avg, n, stops=0, route="FUK", start_days_ago=1):
    return [{"run_date": (TODAY - timedelta(days=start_days_ago + i)).isoformat(), "route": route,
             "depart": "2027-02-04", "return": "2027-02-07", "total_krw": str(avg), "stops": str(stops)}
            for i in range(n)]


def test_collecting_under_seven_days():
    assert judge("FUK", 500000, hist(1000000, 6), TODAY, CFG).status == "collecting"


def test_deal_at_minus_15_percent():
    j = judge("FUK", 850000, hist(1000000, 10), TODAY, CFG)
    assert j.status == "deal" and j.avg_krw == 1000000 and j.change_pct == -15.0


def test_not_deal_at_minus_14_percent():
    assert judge("FUK", 860000, hist(1000000, 10), TODAY, CFG).status == "normal"


def test_one_stop_rows_excluded_from_average():
    rows = hist(1000000, 10) + hist(100000, 10, stops=1)
    assert judge("FUK", 900000, rows, TODAY, CFG).avg_krw == 1000000


def test_other_routes_and_old_rows_excluded():
    rows = hist(1000000, 10) + hist(10, 10, route="OKA") + hist(10, 10, start_days_ago=40)
    assert judge("FUK", 900000, rows, TODAY, CFG).avg_krw == 1000000


def test_today_rows_not_counted():
    rows = hist(1000000, 6) + hist(1000000, 1, start_days_ago=0)
    assert judge("FUK", 500000, rows, TODAY, CFG).status == "collecting"
