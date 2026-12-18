"""노선별로 SerpApi에 확인할 날짜 1개 고르기."""
from __future__ import annotations

from datetime import date

from core.models import Candidate, DatePair, TPPrice


def pick_candidate(route_code: str, tp_prices: list[TPPrice], allowed: list[DatePair], today: date) -> Candidate:
    ok = set(allowed)
    for max_transfers in (0, 1):
        pool = [p for p in tp_prices if p.pair in ok and p.transfers == max_transfers]
        if pool:
            best = min(pool, key=lambda p: (p.price_per_adult, p.pair.depart))
            return Candidate(route_code, best.pair, best.price_per_adult, "tp")
    pair = allowed[today.toordinal() % len(allowed)]
    return Candidate(route_code, pair, None, "rotation")
