"""config.yaml 로더. PyInstaller 번들 안에서도 찾는다."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import yaml

from core.models import Config, Route


def _resolve(path: str) -> Path:
    p = Path(path)
    if p.is_absolute() or p.exists():
        return p
    candidates = [Path(__file__).resolve().parent.parent / path]
    if hasattr(sys, "_MEIPASS"):
        candidates.insert(0, Path(sys._MEIPASS) / path)
    for c in candidates:
        if c.exists():
            return c
    return p


def load_config(path: str = "config.yaml") -> Config:
    with open(_resolve(path), encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    routes = [Route(**r) for r in raw.pop("routes")]
    pairs = [tuple(p) for p in raw.pop("weekday_pairs")]
    return Config(routes=routes, weekday_pairs=pairs, **raw)
