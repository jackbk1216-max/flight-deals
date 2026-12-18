"""매일 실행: 훑기 → 후보 → 4인 확인 → 판정 → 저장."""
from __future__ import annotations

import os
import sys
from datetime import date, datetime, timedelta, timezone
from urllib.parse import quote

from core.config import load_config
from core.dates import date_pairs
from core.deals import judge
from core.links import links_for
from core.models import Config, DatePair
from core.select import pick_candidate
from core.serpapi import parse_quotes
from core.storage import append_history, quota_used, read_history, read_latest, write_latest

KST = timezone(timedelta(hours=9))


def fallback_url(origin: str, dest: str, depart: str, ret: str) -> str:
    q = f"Flights to {dest} from {origin} on {depart} through {ret} 2 adults 2 children"
    return "https://www.google.com/travel/flights?hl=ko&curr=KRW&q=" + quote(q)


def _trend(history: list[dict], code: str, today: date, days: int) -> list[dict]:
    start = today - timedelta(days=days)
    rows = [{"date": r["run_date"], "total_krw": int(r["total_krw"])} for r in history
            if r["route"] == code and int(r["stops"]) == 0 and date.fromisoformat(r["run_date"]) > start]
    return sorted(rows, key=lambda t: t["date"])


def run(today: date, cfg: Config, tp_fetch, serp_search, data_dir: str, now: datetime) -> dict:
    latest_path = os.path.join(data_dir, "latest.json")
    hist_path = os.path.join(data_dir, "history.csv")
    prev = read_latest(latest_path)
    prev_routes = {r["code"]: r for r in (prev or {}).get("routes", [])}
    month = today.strftime("%Y-%m")
    used = quota_used(prev, month)
    calls_today = 0
    pairs = date_pairs(today, cfg)
    months = sorted({p.depart.strftime("%Y-%m") for p in pairs})
    history = read_history(hist_path)
    new_rows, out = [], []

    for route in cfg.routes:
        tp = []
        for m in months:
            try:
                tp.extend(tp_fetch(route, cfg.origin, m))
            except Exception as e:  # 한 달 실패해도 계속
                print(f"[TP] {route.code} {m}: {e}", file=sys.stderr)
        cand = pick_candidate(route.code, tp, pairs, today)
        base = {"code": route.code, "name": route.name_ko, "depart": cand.pair.depart.isoformat(),
                "return": cand.pair.ret.isoformat(), "source": cand.source, "stale_days": 0,
                "one_stop": None, "airline": "", "depart_time": "", "arrive_time": "",
                "avg_krw": None, "change_pct": None}
        base["booking_url"] = fallback_url(cfg.origin, route.serp_arrival.split(",")[0], base["depart"], base["return"])
        entry = None

        if used < cfg.auto_monthly_cap and calls_today < cfg.auto_daily_max:
            used += 1
            calls_today += 1
            try:
                q = parse_quotes(route.code, cand.pair, serp_search(route, cfg.origin, cand.pair))
                main = q["direct"] or q["one_stop"]
                if main is None:
                    raise ValueError("no flights")
                entry = dict(base, total_krw=main.total_krw, estimated=False, stops=main.stops,
                             airline=main.airline, depart_time=main.depart_time, arrive_time=main.arrive_time,
                             booking_url=main.booking_url or base["booking_url"])
                if q["direct"] and q["one_stop"]:
                    entry["one_stop"] = {"total_krw": q["one_stop"].total_krw, "airline": q["one_stop"].airline}
                if main.stops == 0:
                    j = judge(route.code, main.total_krw, history, today, cfg)
                    entry.update(status=j.status, avg_krw=j.avg_krw, change_pct=j.change_pct)
                    new_rows.append({"run_date": today.isoformat(), "route": route.code, "depart": entry["depart"],
                                     "return": entry["return"], "total_krw": main.total_krw, "stops": 0})
                else:
                    entry["status"] = "normal"
            except Exception as e:
                print(f"[SERP] {route.code}: {e}", file=sys.stderr)
                if route.code in prev_routes:
                    entry = dict(prev_routes[route.code])
                    entry["stale_days"] = entry.get("stale_days", 0) + 1

        if entry is None and cand.tp_price_per_adult is not None:
            entry = dict(base, total_krw=cand.tp_price_per_adult, estimated=True, stops=0, status="collecting")
        if entry is None and route.code in prev_routes:
            entry = dict(prev_routes[route.code])
            entry["stale_days"] = entry.get("stale_days", 0) + 1
        if entry is None:
            entry = dict(base, total_krw=None, estimated=True, stops=0, status="collecting")
        entry["links"] = links_for(route, cfg.origin, DatePair(date.fromisoformat(entry["depart"]),
                                                              date.fromisoformat(entry["return"])))
        out.append(entry)

    if new_rows:
        append_history(hist_path, new_rows)
        history = history + [{k: str(v) for k, v in r.items()} for r in new_rows]
    for e in out:
        e["trend"] = _trend(history, e["code"], today, cfg.history_window_days)

    out.sort(key=lambda e: (e.get("status") != "deal", e["total_krw"] is None, bool(e.get("estimated")), e["total_krw"] or 0))
    latest = {"updated_at": now.isoformat(timespec="seconds"), "passengers": "성인2·소아2",
              "quota": {"month": month, "auto_used": used}, "routes": out}
    write_latest(latest_path, latest)
    return latest


def main() -> None:
    from core.serpapi import search_round_trip
    from core.travelpayouts import fetch_month_prices

    tp_token, serp_key = os.environ.get("TP_TOKEN", "").strip(), os.environ["SERPAPI_KEY"]
    now = datetime.now(KST)
    if not tp_token:
        print("[TP] TP_TOKEN 없음 — 날짜 순번 방식으로만 진행", file=sys.stderr)
    run(now.date(), load_config(),
        (lambda r, o, m: fetch_month_prices(r, o, m, tp_token)) if tp_token else (lambda r, o, m: []),
        lambda r, o, p: search_round_trip(r, o, p, serp_key),
        "data", now)


if __name__ == "__main__":
    main()
