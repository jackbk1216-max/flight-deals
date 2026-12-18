"""여행 날짜 쌍 생성."""
from __future__ import annotations

from datetime import date, timedelta

from core.models import Config, DatePair


def date_pairs(today: date, cfg: Config) -> list[DatePair]:
    out: list[DatePair] = []
    for offset in range(cfg.min_days_ahead, cfg.max_days_ahead + 1):
        d = today + timedelta(days=offset)
        for dep_wd, ret_wd in cfg.weekday_pairs:
            if d.weekday() == dep_wd:
                nights = (ret_wd - dep_wd) % 7
                out.append(DatePair(d, d + timedelta(days=nights)))
    return out
