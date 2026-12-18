from datetime import date

from core.config import load_config
from core.dates import date_pairs
from core.models import DatePair, TPPrice
from core.select import pick_candidate

TODAY = date(2026, 12, 18)
PAIRS = date_pairs(TODAY, load_config())
THU = DatePair(date(2027, 1, 7), date(2027, 1, 10))
SAT = DatePair(date(2027, 1, 9), date(2027, 1, 12))


def test_prefers_direct_even_if_pricier():
    c = pick_candidate("FUK", [TPPrice(THU, 200000, 0), TPPrice(SAT, 150000, 1)], PAIRS, TODAY)
    assert c.pair == THU and c.tp_price_per_adult == 200000 and c.source == "tp"


def test_falls_back_to_one_stop_when_no_direct():
    c = pick_candidate("FUK", [TPPrice(SAT, 150000, 1)], PAIRS, TODAY)
    assert c.pair == SAT


def test_ignores_pairs_not_allowed_and_two_stops():
    four_nights = DatePair(date(2027, 1, 7), date(2027, 1, 11))
    c = pick_candidate("FUK", [TPPrice(four_nights, 90000, 0), TPPrice(THU, 300000, 2)], PAIRS, TODAY)
    assert c.source == "rotation"


def test_rotation_when_no_data():
    c = pick_candidate("GUM", [], PAIRS, TODAY)
    assert c.source == "rotation" and c.tp_price_per_adult is None
    assert c.pair == PAIRS[TODAY.toordinal() % len(PAIRS)]
