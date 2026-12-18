"""예약 사이트 바로가기 링크 (가격 조회 없이 링크만)."""
from __future__ import annotations

from urllib.parse import urlencode

from core.models import DatePair, Route

ORIGIN_CITY = {"ICN": "sel", "GMP": "sel"}

# 항공사 사이트는 주소로 날짜·인원을 채우는 방식이 공개돼 있지 않아 예약 첫 화면으로 연결
AIRLINES = [
    ("대한항공", "https://www.koreanair.com/booking/search"),
    ("진에어", "https://www.jinair.com/booking/index"),
    ("이스타항공", "https://www.eastarjet.com/"),
]


def links_for(route: Route, origin: str, pair: DatePair) -> list[dict]:
    trip = "https://kr.trip.com/flights/showfarefirst?" + urlencode({
        "dcity": ORIGIN_CITY.get(origin, origin.lower()),
        "acity": route.code.lower(),
        "ddate": pair.depart.isoformat(),
        "rdate": pair.ret.isoformat(),
        "triptype": "rt",
        "class": "y",
        "quantity": 2,
        "childqty": 2,
        "infantqty": 0,
        "locale": "ko-KR",
        "curr": "KRW",
    })
    return [{"label": "트립닷컴", "url": trip}] + [{"label": n, "url": u} for n, u in AIRLINES]
