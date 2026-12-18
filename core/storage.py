"""history.csv / latest.json 입출력과 월간 사용량."""
from __future__ import annotations

import csv
import json
import os

FIELDS = ["run_date", "route", "depart", "return", "total_krw", "stops"]


def read_history(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def append_history(path: str, rows: list[dict]) -> None:
    new = not os.path.exists(path)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in FIELDS})


def read_latest(path: str) -> dict | None:
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_latest(path: str, data: dict) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def quota_used(latest: dict | None, month: str) -> int:
    q = (latest or {}).get("quota") or {}
    return int(q.get("auto_used", 0)) if q.get("month") == month else 0
