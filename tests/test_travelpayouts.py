import json
from datetime import date

import pytest

from core.models import DatePair, Route, TPPrice
from core.travelpayouts import TPError, fetch_month_prices, parse_prices
from tests.fakes import FakeSession

ROUTE = Route("FUK", "후쿠오카", "FUK", "FUK")
FIXTURE = json.load(open("tests/fixtures/tp_prices_for_dates.json", encoding="utf-8"))


def test_parse_prices_maps_dates_and_transfers():
    items = parse_prices(FIXTURE)
    assert items[0] == TPPrice(DatePair(date(2027, 1, 7), date(2027, 1, 10)), 189000, 0)
    assert items[1].transfers == 1  # 귀국편 경유 반영


def test_fetch_sends_round_trip_params():
    s = FakeSession(FIXTURE)
    fetch_month_prices(ROUTE, "ICN", "2027-01", "tok", session=s)
    assert s.params["destination"] == "FUK" and s.params["departure_at"] == "2027-01"
    assert s.params["one_way"] == "false" and s.params["currency"] == "krw"


def test_fetch_raises_on_unsuccessful_payload():
    with pytest.raises(TPError):
        fetch_month_prices(ROUTE, "ICN", "2027-01", "x", session=FakeSession({"success": False}))


def test_fetch_raises_on_http_error():
    with pytest.raises(TPError):
        fetch_month_prices(ROUTE, "ICN", "2027-01", "x", session=FakeSession({}, status=401))


def test_parse_skips_items_without_price():
    payload = {"data": [{"departure_at": "2027-01-07T08:00:00+09:00", "return_at": "2027-01-10T19:00:00+09:00"}] + FIXTURE["data"]}
    assert len(parse_prices(payload)) == len(FIXTURE["data"])
