from datetime import date
from urllib.parse import parse_qs, urlparse

from core.links import links_for
from core.models import DatePair, Route

TYO = Route("TYO", "도쿄", "TYO", "NRT,HND")
PAIR = DatePair(date(2027, 1, 7), date(2027, 1, 10))


def test_labels_in_order():
    assert [l["label"] for l in links_for(TYO, "ICN", PAIR)] == ["트립닷컴", "대한항공", "진에어", "이스타항공"]


def test_tripcom_prefilled_for_family():
    url = links_for(TYO, "ICN", PAIR)[0]["url"]
    q = parse_qs(urlparse(url).query)
    assert url.startswith("https://kr.trip.com/flights/")
    assert q["dcity"] == ["sel"] and q["acity"] == ["tyo"]
    assert q["ddate"] == ["2027-01-07"] and q["rdate"] == ["2027-01-10"]
    assert q["quantity"] == ["2"] and q["childqty"] == ["2"] and q["triptype"] == ["rt"]


def test_all_links_https():
    assert all(l["url"].startswith("https://") for l in links_for(TYO, "ICN", PAIR))
