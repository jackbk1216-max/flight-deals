"""공용 데이터 모델."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Route:
    code: str
    name_ko: str
    tp_destination: str
    serp_arrival: str


@dataclass(frozen=True)
class DatePair:
    depart: date
    ret: date


@dataclass(frozen=True)
class Config:
    origin: str
    routes: list[Route]
    weekday_pairs: list[tuple[int, int]]
    min_days_ahead: int
    max_days_ahead: int
    deal_threshold: float
    deal_min_history: int
    history_window_days: int
    auto_monthly_cap: int
    auto_daily_max: int
    manual_monthly_cap: int
    manual_warn_at: int
    stale_hours: int


@dataclass(frozen=True)
class TPPrice:
    pair: DatePair
    price_per_adult: int
    transfers: int


@dataclass(frozen=True)
class Candidate:
    route_code: str
    pair: DatePair
    tp_price_per_adult: int | None
    source: str  # "tp" | "rotation"


@dataclass(frozen=True)
class Quote:
    route_code: str
    pair: DatePair
    total_krw: int
    stops: int
    airline: str
    depart_time: str
    arrive_time: str
    booking_url: str
