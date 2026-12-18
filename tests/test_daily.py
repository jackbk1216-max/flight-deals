import json
from datetime import date, datetime, timedelta, timezone

from core.config import load_config
from core.models import DatePair, TPPrice
from core.serpapi import SerpError
from core.storage import read_history, write_latest
from jobs.daily import run

KST = timezone(timedelta(hours=9))
TODAY = date(2026, 12, 18)
NOW = datetime(2026, 12, 18, 7, 3, tzinfo=KST)
CFG = load_config()
THU = DatePair(date(2027, 1, 7), date(2027, 1, 10))
PRICES = {"OKA": 300000, "FUK": 200000, "TYO": 250000, "OSA": 220000, "HKG": 280000, "GUM": 400000}
TOTALS = {"OKA": 1200000, "FUK": 842000, "TYO": 1000000, "OSA": 900000, "HKG": 1100000, "GUM": 1600000}


def tp_fetch(route, origin, month):
    return [TPPrice(THU, PRICES[route.code], 0)] if month == "2027-01" else []


class Serp:
    def __init__(self, fail=()):
        self.calls, self.fail = [], set(fail)

    def __call__(self, route, origin, pair):
        self.calls.append(route.code)
        if route.code in self.fail:
            raise SerpError(f"{route.code}: boom")
        return {"search_metadata": {"google_flights_url": f"https://www.google.com/travel/flights?x={route.code}"},
                "best_flights": [{"flights": [{"airline": "A", "departure_airport": {"time": "t1"}, "arrival_airport": {"time": "t2"}}],
                                  "price": TOTALS[route.code]}]}


def routes(latest):
    return {r["code"]: r for r in latest["routes"]}


def test_writes_six_routes_and_counts_quota(tmp_path):
    latest = run(TODAY, CFG, tp_fetch, Serp(), str(tmp_path), NOW)
    assert len(latest["routes"]) == 6 and latest["quota"] == {"month": "2026-12", "auto_used": 6}
    fuk = routes(latest)["FUK"]
    assert fuk["total_krw"] == 842000 and fuk["depart"] == "2027-01-07" and not fuk["estimated"]
    assert latest["updated_at"] == "2026-12-18T07:03:00+09:00"
    assert len(read_history(str(tmp_path / "history.csv"))) == 6


def test_one_route_serp_error_keeps_previous_value(tmp_path):
    run(TODAY, CFG, tp_fetch, Serp(), str(tmp_path), NOW)
    prev = json.loads((tmp_path / "latest.json").read_text(encoding="utf-8"))
    for r in prev["routes"]:
        if r["code"] == "FUK":
            r["total_krw"] = 900000
    write_latest(str(tmp_path / "latest.json"), prev)
    latest = run(TODAY + timedelta(days=1), CFG, tp_fetch, Serp(fail={"FUK"}), str(tmp_path), NOW + timedelta(days=1))
    fuk = routes(latest)["FUK"]
    assert fuk["total_krw"] == 900000 and fuk["stale_days"] == 1
    assert len(latest["routes"]) == 6


def test_tp_failure_uses_rotation(tmp_path):
    def broken(route, origin, month):
        from core.travelpayouts import TPError
        raise TPError("down")
    latest = run(TODAY, CFG, broken, Serp(), str(tmp_path), NOW)
    assert all(r["source"] == "rotation" for r in latest["routes"])
    assert all(r["total_krw"] for r in latest["routes"])


def test_quota_exhausted_uses_tp_estimate(tmp_path):
    write_latest(str(tmp_path / "latest.json"), {"quota": {"month": "2026-12", "auto_used": 200}, "routes": []})
    serp = Serp()
    latest = run(TODAY, CFG, tp_fetch, serp, str(tmp_path), NOW)
    assert serp.calls == []
    assert all(r["estimated"] and r["status"] == "collecting" for r in latest["routes"])
    assert routes(latest)["FUK"]["total_krw"] == 200000
    assert read_history(str(tmp_path / "history.csv")) == []


def test_deals_sorted_first(tmp_path):
    rows = [{"run_date": (TODAY - timedelta(days=i)).isoformat(), "route": "GUM", "depart": "x", "return": "y",
             "total_krw": 3000000, "stops": 0} for i in range(1, 11)]
    from core.storage import append_history
    append_history(str(tmp_path / "history.csv"), rows)
    latest = run(TODAY, CFG, tp_fetch, Serp(), str(tmp_path), NOW)
    assert latest["routes"][0]["code"] == "GUM" and latest["routes"][0]["status"] == "deal"
    totals = [r["total_krw"] for r in latest["routes"][1:]]
    assert totals == sorted(totals)
    assert latest["routes"][0]["trend"][-1]["total_krw"] == 1600000


def test_api_keys_never_written(tmp_path):
    run(TODAY, CFG, tp_fetch, Serp(fail={"FUK"}), str(tmp_path), NOW)
    assert "SECRETKEY" not in (tmp_path / "latest.json").read_text(encoding="utf-8")


def test_estimates_sorted_after_confirmed(tmp_path):
    latest = run(TODAY, CFG, tp_fetch, Serp(fail={"HKG"}), str(tmp_path), NOW)
    assert latest["routes"][-1]["code"] == "HKG" and latest["routes"][-1]["estimated"]


def test_trend_sorted_by_date(tmp_path):
    from core.storage import append_history
    rows = [{"run_date": (TODAY - timedelta(days=i)).isoformat(), "route": "FUK", "depart": "x", "return": "y",
             "total_krw": 900000 + i, "stops": 0} for i in range(1, 6)]
    append_history(str(tmp_path / "history.csv"), rows)
    latest = run(TODAY, CFG, tp_fetch, Serp(), str(tmp_path), NOW)
    dates = [t["date"] for t in routes(latest)["FUK"]["trend"]]
    assert dates == sorted(dates) and dates[-1] == TODAY.isoformat()


def test_every_route_has_site_links_matching_dates(tmp_path):
    latest = run(TODAY, CFG, tp_fetch, Serp(fail={"HKG"}), str(tmp_path), NOW)
    for r in latest["routes"]:
        assert [l["label"] for l in r["links"]][0] == "트립닷컴"
        assert f"ddate={r['depart']}" in r["links"][0]["url"]
