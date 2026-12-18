import json
from datetime import date

from app import settings as st


def test_return_date_is_three_nights():
    assert st.return_date(date(2027, 1, 7)) == date(2027, 1, 10)


def test_settings_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    assert st.settings_dir() == tmp_path / "FlightDeals"
    st.save_settings({"serpapi_key": "k", "pages_url": "https://x"})
    assert st.load_settings()["serpapi_key"] == "k"


def test_load_settings_defaults_when_missing(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    s = st.load_settings()
    assert s["serpapi_key"] == "" and s["pages_url"].startswith("https://jackbk1216-max.github.io/flight-deals")


def test_manual_quota_resets_monthly():
    s = {"manual_quota": {"month": "2026-12", "used": 45}}
    assert st.manual_remaining(s, "2026-12") == 5
    assert st.manual_remaining(s, "2027-01") == 50


def test_record_manual_use_increments_and_resets():
    s = {"manual_quota": {"month": "2026-12", "used": 3}}
    st.record_manual_use(s, "2026-12")
    assert s["manual_quota"] == {"month": "2026-12", "used": 4}
    st.record_manual_use(s, "2027-01")
    assert s["manual_quota"] == {"month": "2027-01", "used": 1}


def test_warn_after_40():
    assert not st.should_warn({"manual_quota": {"month": "2026-12", "used": 40}}, "2026-12")
    assert st.should_warn({"manual_quota": {"month": "2026-12", "used": 41}}, "2026-12")


def test_fetch_latest_falls_back_to_cache(tmp_path):
    cache = tmp_path / "cache.json"
    cache.write_text(json.dumps({"routes": []}), encoding="utf-8")
    data, offline = st.fetch_latest("http://127.0.0.1:9/none", cache)
    assert data == {"routes": []} and offline is True


def test_fetch_latest_no_cache_offline(tmp_path):
    data, offline = st.fetch_latest("http://127.0.0.1:9/none", tmp_path / "nope.json")
    assert data is None and offline is True


def test_fetch_latest_writes_cache(tmp_path):
    from tests.fakes import FakeSession
    cache = tmp_path / "c.json"
    data, offline = st.fetch_latest("https://x/data/latest.json", cache, session=FakeSession({"routes": [1]}))
    assert data == {"routes": [1]} and offline is False
    assert json.loads(cache.read_text(encoding="utf-8")) == {"routes": [1]}
