"""특가 판정: 노선의 최근 30일 직항 확인가 평균 대비."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from core.models import Config


@dataclass(frozen=True)
class Judgement:
    status: str  # "deal" | "normal" | "collecting"
    avg_krw: int | None
    change_pct: float | None


def judge(route_code: str, total_krw: int, history: list[dict], today: date, cfg: Config) -> Judgement:
    start = today - timedelta(days=cfg.history_window_days)
    prices = [
        int(r["total_krw"]) for r in history
        if r["route"] == route_code and int(r["stops"]) == 0
        and start < date.fromisoformat(r["run_date"]) < today
    ]
    if len(prices) < cfg.deal_min_history:
        return Judgement("collecting", None, None)
    avg = round(sum(prices) / len(prices))
    change = round((total_krw / avg - 1) * 100, 1)
    status = "deal" if total_krw <= avg * (1 - cfg.deal_threshold) else "normal"
    return Judgement(status, avg, change)
