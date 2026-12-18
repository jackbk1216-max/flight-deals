"""SerpApi Google Flights — 성인2·소아2 왕복 실가격."""
from __future__ import annotations

import requests

from core.models import DatePair, Quote, Route

URL = "https://serpapi.com/search"
ADULTS = 2
CHILDREN = 2


class SerpError(Exception):
    pass


def search_round_trip(route: Route, origin: str, pair: DatePair, api_key: str, session=None) -> dict:
    s = session or requests
    params = {
        "engine": "google_flights",
        "departure_id": origin,
        "arrival_id": route.serp_arrival,
        "outbound_date": pair.depart.isoformat(),
        "return_date": pair.ret.isoformat(),
        "type": 1,
        "adults": ADULTS,
        "children": CHILDREN,
        "currency": "KRW",
        "hl": "ko",
        "gl": "kr",
        "api_key": api_key,
    }
    try:
        resp = s.get(URL, params=params, timeout=60)
        resp.raise_for_status()
        payload = resp.json()
    except (requests.RequestException, ValueError) as e:
        raise SerpError(f"{route.code}: {type(e).__name__}") from None
    if "error" in payload:
        raise SerpError(f"{route.code}: {str(payload['error'])[:200]}")
    return payload


def parse_quotes(route_code: str, pair: DatePair, payload: dict) -> dict[str, Quote | None]:
    url = (payload.get("search_metadata") or {}).get("google_flights_url", "")
    best: dict[str, Quote | None] = {"direct": None, "one_stop": None}
    for opt in (payload.get("best_flights") or []) + (payload.get("other_flights") or []):
        price, segs = opt.get("price"), opt.get("flights") or []
        if not price or not segs:
            continue
        stops = len(opt.get("layovers") or [])
        key = {0: "direct", 1: "one_stop"}.get(stops)
        if key is None:
            continue
        q = Quote(
            route_code, pair, int(price), stops,
            segs[0].get("airline", ""),
            (segs[0].get("departure_airport") or {}).get("time", ""),
            (segs[-1].get("arrival_airport") or {}).get("time", ""),
            url,
        )
        if best[key] is None or q.total_krw < best[key].total_krw:
            best[key] = q
    return best
