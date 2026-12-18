from core.storage import append_history, quota_used, read_history, read_latest, write_latest


def test_history_roundtrip_appends(tmp_path):
    p = tmp_path / "h.csv"
    row = {"run_date": "2027-01-01", "route": "FUK", "depart": "2027-01-07", "return": "2027-01-10", "total_krw": 842000, "stops": 0}
    append_history(str(p), [row])
    append_history(str(p), [row])
    rows = read_history(str(p))
    assert len(rows) == 2 and rows[0]["route"] == "FUK" and rows[0]["total_krw"] == "842000"


def test_read_history_missing_file(tmp_path):
    assert read_history(str(tmp_path / "none.csv")) == []


def test_latest_roundtrip_keeps_korean(tmp_path):
    p = tmp_path / "latest.json"
    write_latest(str(p), {"name": "후쿠오카"})
    assert "후쿠오카" in p.read_text(encoding="utf-8")
    assert read_latest(str(p)) == {"name": "후쿠오카"}
    assert read_latest(str(tmp_path / "x.json")) is None


def test_quota_same_month_and_reset():
    latest = {"quota": {"month": "2026-12", "auto_used": 180}}
    assert quota_used(latest, "2026-12") == 180
    assert quota_used(latest, "2027-01") == 0
    assert quota_used(None, "2027-01") == 0
