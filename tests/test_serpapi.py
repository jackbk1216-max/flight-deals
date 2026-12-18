import json
from datetime import date

import pytest

from core.models import DatePair, Route
from core.serpapi import SerpError, parse_quotes, search_round_trip
from tests.fakes import FakeSession

ROUTE = Route("FUK", "후쿠오카", "FUK", "FUK")
TYO = Route("TYO", "도쿄", "TYO", "NRT,HND")
PAIR = DatePair(date(2027, 1, 7), date(2027, 1, 10))
FIXTURE = json.load(open("tests/fixtures/serp_round_trip.json", encoding="utf-8"))


def test_parse_picks_cheapest_direct():
    q = parse_quotes("FUK", PAIR, FIXTURE)["direct"]
    assert q.stops == 0 and q.total_krw == 842000 and q.airline == "제주항공"
    assert q.depart_time == "2027-01-07 08:00" and q.arrive_time == "2027-01-07 09:30"
    assert q.booking_url.startswith("https://www.google.com/travel/flights")


def test_parse_picks_cheapest_one_stop():
    q = parse_quotes("FUK", PAIR, FIXTURE)["one_stop"]
    assert q.stops == 1 and q.total_krw == 790000


def test_two_stop_and_priceless_flights_dropped():
    q = parse_quotes("FUK", PAIR, FIXTURE)
    assert 500000 not in (q["direct"].total_krw, q["one_stop"].total_krw)


def test_empty_payload_gives_none():
    assert parse_quotes("FUK", PAIR, {"search_metadata": {}}) == {"direct": None, "one_stop": None}


def test_params_include_four_passengers():
    s = FakeSession(FIXTURE)
    search_round_trip(TYO, "ICN", PAIR, "k", session=s)
    p = s.params
    assert p["adults"] == 2 and p["children"] == 2 and p["currency"] == "KRW"
    assert p["arrival_id"] == "NRT,HND" and p["outbound_date"] == "2027-01-07" and p["return_date"] == "2027-01-10"
    assert p["type"] == 1 and p["engine"] == "google_flights"


def test_error_key_raises():
    with pytest.raises(SerpError):
        search_round_trip(ROUTE, "ICN", PAIR, "k", session=FakeSession({"error": "Invalid API key"}))


def test_http_error_raises_without_key_in_message():
    with pytest.raises(SerpError) as e:
        search_round_trip(ROUTE, "ICN", PAIR, "SECRETKEY", session=FakeSession({}, status=500))
    assert "SECRETKEY" not in str(e.value)
