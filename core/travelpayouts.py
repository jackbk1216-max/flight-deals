"""Travelpayouts(Aviasales) Data API — 성인 1인 캐시 가격."""
from __future__ import annotations

from datetime import date

import requests

from core.models import DatePair, Route, TPPrice

URL = "https://api.travelpayouts.com/aviasales/v3/prices_for_dates"


class TPError(Exception):
    pass


def parse_prices(payload: dict) -> list[TPPrice]:
    out = []
    for item in payload.get("data") or []:
        try:
            dep = date.fromisoformat(item["departure_at"][:10])
            ret = date.fromisoformat(item["return_at"][:10])
            price = int(item["price"])
        except (KeyError, TypeError, ValueError):
            continue
        transfers = max(item.get("transfers", 0) or 0, item.get("return_transfers", 0) or 0)
        out.append(TPPrice(DatePair(dep, ret), price, transfers))
    return out


def fetch_month_prices(route: Route, origin: str, month: str, token: str, session=None) -> list[TPPrice]:
    s = session or requests
    params = {
        "origin": origin,
        "destination": route.tp_destination,
        "departure_at": month,
        "one_way": "false",
        "currency": "krw",
        "sorting": "price",
        "limit": 1000,
        "token": token,
    }
    try:
        resp = s.get(URL, params=params, timeout=30)
        resp.raise_for_status()
        payload = resp.json()
    except (requests.RequestException, ValueError) as e:
        raise TPError(f"{route.code} {month}: {type(e).__name__}") from None
    if not payload.get("success"):
        raise TPError(f"{route.code} {month}: unsuccessful response")
    return parse_prices(payload)
