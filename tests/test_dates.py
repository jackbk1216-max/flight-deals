from datetime import date

from core.config import load_config
from core.dates import date_pairs


def test_pairs_are_thu_sun_or_sat_tue_and_three_nights():
    pairs = date_pairs(date(2026, 12, 18), load_config())
    assert all((p.ret - p.depart).days == 3 for p in pairs)
    assert {(p.depart.weekday(), p.ret.weekday()) for p in pairs} == {(3, 6), (5, 1)}


def test_pairs_window():
    pairs = date_pairs(date(2026, 12, 18), load_config())
    assert pairs[0].depart >= date(2026, 12, 21)
    assert pairs[-1].depart <= date(2027, 6, 16)
    assert 50 <= len(pairs) <= 53


def test_pairs_sorted_and_unique():
    pairs = date_pairs(date(2026, 12, 18), load_config())
    assert pairs == sorted(set(pairs), key=lambda p: p.depart)
