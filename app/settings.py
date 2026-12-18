"""EXE 설정·캐시·수동 조회 횟수 (%APPDATA%\\FlightDeals)."""
from __future__ import annotations

import json
import os
from datetime import date, timedelta
from pathlib import Path

import requests

DEFAULT_PAGES_URL = "https://jackbk1216-max.github.io/flight-deals/"
MANUAL_CAP = 50
WARN_AT = 40


def settings_dir() -> Path:
    base = os.environ.get("APPDATA")
    return Path(base) / "FlightDeals" if base else Path.home() / ".flightdeals"


def _path() -> Path:
    return settings_dir() / "config.json"


def load_settings() -> dict:
    s = {"serpapi_key": "", "pages_url": DEFAULT_PAGES_URL, "manual_quota": {"month": "", "used": 0}}
    try:
        s.update(json.loads(_path().read_text(encoding="utf-8")))
    except (OSError, ValueError):
        pass
    return s


def save_settings(d: dict) -> None:
    settings_dir().mkdir(parents=True, exist_ok=True)
    _path().write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def _used(s: dict, month: str) -> int:
    q = s.get("manual_quota") or {}
    return int(q.get("used", 0)) if q.get("month") == month else 0


def manual_remaining(s: dict, month: str, cap: int = MANUAL_CAP) -> int:
    return max(0, cap - _used(s, month))


def record_manual_use(s: dict, month: str) -> None:
    s["manual_quota"] = {"month": month, "used": _used(s, month) + 1}


def should_warn(s: dict, month: str, warn_at: int = WARN_AT) -> bool:
    return _used(s, month) > warn_at


def return_date(depart: date) -> date:
    return depart + timedelta(days=3)


def fetch_latest(url: str, cache_path: Path, session=None) -> tuple[dict | None, bool]:
    s = session or requests
    try:
        resp = s.get(url, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return data, False
    except (requests.RequestException, ValueError, OSError):
        try:
            return json.loads(Path(cache_path).read_text(encoding="utf-8")), True
        except (OSError, ValueError):
            return None, True
