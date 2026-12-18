# 가족 항공권 특가 찾기 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 인천 출발 6개 노선의 3박4일(목→일, 토→화) 4인(성인2·소아2) 최저가를 매일 찾아 아이폰 웹페이지와 윈도우 EXE로 보여준다.

**Architecture:** 공용 `core/` 패키지가 날짜 쌍 생성 → Travelpayouts 훑기 → 후보 선정 → SerpApi 4인 확인 → 특가 판정 → 저장을 담당. GitHub Actions가 매일 `jobs/daily.py`를 돌려 `data/latest.json`·`data/history.csv`를 커밋하고 `web/index.html`+`data/`를 Pages로 배포. tkinter EXE는 Pages의 `latest.json`을 읽고, 직접 조회 시 `core/serpapi.py`를 재사용.

**Tech Stack:** Python 3.12, requests, pyyaml, pytest, tkinter/ttk, PyInstaller, GitHub Actions + Pages, 바닐라 HTML/CSS/JS.

**Spec:** `docs/superpowers/specs/2026-12-18-flight-deal-finder-design.md`

## Global Constraints

- 탑승객: 성인 2(`adults=2`), 소아 2(`children=2`). 표시 가격은 4인 총액 KRW.
- 출발 ICN. 노선: OKA(오키나와), FUK(후쿠오카), 도쿄 NRT+HND, KIX(오사카), HKG(홍콩), GUM(괌).
- 날짜: 오늘+3일 ~ 오늘+180일, 목 출발→일 귀국, 토 출발→화 귀국 (3박4일).
- 직항 우선. 1회 경유는 표시만, 특가 판정 제외. 2회 이상 버림.
- 특가: 노선 지난 30일 확인가 평균 대비 -15% 이하. 이력 7일 미만이면 판정 안 함("기준 수집 중").
- SerpApi 자동 사용 하루 최대 6회, 월 200회 상한. 수동(EXE) 50회, 40회 초과 시 경고.
- 데이터 36시간 초과 시 "데이터가 오래됐어요" 경고.
- 매일 07:00 KST (cron `0 22 * * *` UTC).
- 의존성: requests, pyyaml, (빌드) pyinstaller, (테스트) pytest. 그 외 추가 금지.
- 키: 깃허브 Secrets `TP_TOKEN`, `SERPAPI_KEY`; PC는 `%APPDATA%\FlightDeals\config.json`. 키를 코드·데이터·로그에 남기지 않음.
- 테스트는 저장된 fixture로만. 실제 API 호출 없음.
- UI 문구 한국어.

## Review Focus

1. Travelpayouts에 노선 데이터가 전혀 없음 → 순번 날짜로 SerpApi 확인 (Task 3 테스트).
2. SerpApi가 한 노선에서 오류/빈 결과 → 나머지 노선 진행, 해당 노선은 이전 값 + `stale_days` (Task 6 테스트).
3. 월 200회 도달 → SerpApi 건너뛰고 TP 1인가를 `estimated: true`로 표시, 4인 총액처럼 보이지 않게 (Task 6 테스트, Task 7 표시).
4. SerpApi `price`가 4인 총액인지 1인가인지 혼동 → 실제 응답 fixture로 확인 후 테스트로 고정 (Task 4).
5. 오래된 데이터(36h 초과)·오프라인 EXE → 경고 표시 (Task 7, Task 8).

---

## File Structure

```
flight-deals/
  config.yaml                 # 노선·요일·기간·특가기준·한도
  requirements.txt            # requests, pyyaml
  requirements-dev.txt        # pytest, pyinstaller
  core/__init__.py
  core/models.py              # dataclass: Route, DatePair, Candidate, Quote, RouteResult
  core/config.py              # load_config
  core/dates.py               # date_pairs
  core/travelpayouts.py       # fetch_month_prices
  core/select.py              # pick_candidate
  core/serpapi.py             # search_round_trip, parse_quotes
  core/deals.py               # judge
  core/storage.py             # history.csv / latest.json 읽기·쓰기, quota
  jobs/daily.py               # run(today, ...) 오케스트레이션
  web/index.html
  app/gui.py                  # tkinter 진입점
  app/settings.py             # %APPDATA% 설정·캐시·수동 quota
  tests/fixtures/*.json
  tests/test_*.py
  .github/workflows/daily.yml
  .github/workflows/build-exe.yml
  README.md                   # 가입·Secrets·Pages·아이폰 홈화면 안내
```

---

### Task 1: 프로젝트 골격, 설정, 날짜 쌍

**Files:**
- Create: `config.yaml`, `requirements.txt`, `requirements-dev.txt`, `core/__init__.py`, `core/models.py`, `core/config.py`, `core/dates.py`, `.gitignore`
- Test: `tests/test_dates.py`, `tests/test_config.py`

**Interfaces:**
- Produces:
  - `Route(code: str, name_ko: str, tp_destination: str, serp_arrival: str)` — 예: `Route("TYO","도쿄","TYO","NRT,HND")`, `Route("OSA","오사카","KIX","KIX")`
  - `DatePair(depart: date, ret: date)` (frozen, hashable)
  - `Config(origin: str, routes: list[Route], weekday_pairs: list[tuple[int,int]], min_days_ahead: int, max_days_ahead: int, deal_threshold: float, deal_min_history: int, history_window_days: int, auto_monthly_cap: int, auto_daily_max: int, manual_monthly_cap: int, manual_warn_at: int, stale_hours: int)`
  - `load_config(path: str = "config.yaml") -> Config`
  - `date_pairs(today: date, cfg: Config) -> list[DatePair]` — 출발일 오름차순

`config.yaml` 값: origin ICN; weekday_pairs `[[3,6],[5,1]]` (월=0); min 3, max 180; deal_threshold 0.15; deal_min_history 7; history_window_days 30; auto_monthly_cap 200; auto_daily_max 6; manual_monthly_cap 50; manual_warn_at 40; stale_hours 36. 노선 6개는 Global Constraints대로 (OKA/FUK/TYO/OSA/HKG/GUM 코드, Route 예시 형식).

- [ ] **Step 1: 실패 테스트 작성**

```python
def test_pairs_are_thu_sun_or_sat_tue_and_three_nights():
    pairs = date_pairs(date(2026,12,18), load_config())
    assert all((p.ret - p.depart).days == 3 for p in pairs)
    assert {(p.depart.weekday(), p.ret.weekday()) for p in pairs} == {(3,6),(5,1)}

def test_pairs_window():
    pairs = date_pairs(date(2026,12,18), load_config())
    assert pairs[0].depart >= date(2026,12,21)
    assert pairs[-1].depart <= date(2027,6,16)
    assert 50 <= len(pairs) <= 53

def test_config_has_six_routes():
    cfg = load_config()
    assert [r.code for r in cfg.routes] == ["OKA","FUK","TYO","OSA","HKG","GUM"]
    assert cfg.routes[2].serp_arrival == "NRT,HND"
```

- [ ] **Step 2:** `pytest tests/test_dates.py tests/test_config.py -v` → FAIL (import error)
- [ ] **Step 3:** models/config/dates 구현
- [ ] **Step 4:** 같은 명령 → PASS
- [ ] **Step 5:** `git init` (첫 태스크만), 커밋 `"scaffold: config and date pairs"`

---

### Task 2: Travelpayouts 클라이언트

**Files:**
- Create: `core/travelpayouts.py`, `tests/fixtures/tp_prices_for_dates.json`
- Test: `tests/test_travelpayouts.py`

**Interfaces:**
- Consumes: `Config`, `Route`, `DatePair`
- Produces:
  - `TPPrice(pair: DatePair, price_per_adult: int, transfers: int)` (models.py에 추가)
  - `fetch_month_prices(route: Route, origin: str, month: str, token: str, session=None) -> list[TPPrice]` — `month`는 `"2027-01"`
  - `parse_prices(payload: dict) -> list[TPPrice]`

엔드포인트 `GET https://api.travelpayouts.com/aviasales/v3/prices_for_dates`, 파라미터 `origin, destination=route.tp_destination, departure_at=month, one_way=false, currency=krw, sorting=price, limit=1000, token`. `transfers = max(transfers, return_transfers)`. `session`이 주어지면 그걸 사용(테스트 주입용). HTTP 오류·`success: false`는 `TPError` 발생.

fixture는 문서의 응답 형식대로 수작업 작성(직항 3건, 경유 1건, 4박 1건 포함).

- [ ] **Step 1: 실패 테스트**

```python
def test_parse_prices_maps_dates_and_transfers():
    items = parse_prices(json.load(open("tests/fixtures/tp_prices_for_dates.json")))
    assert items[0] == TPPrice(DatePair(date(2027,1,7), date(2027,1,10)), 189000, 0)
    assert any(i.transfers == 1 for i in items)

def test_fetch_raises_on_unsuccessful_payload():
    with pytest.raises(TPError):
        fetch_month_prices(ROUTE, "ICN", "2027-01", "x", session=FakeSession({"success": False}))
```

- [ ] **Step 2:** `pytest tests/test_travelpayouts.py -v` → FAIL
- [ ] **Step 3:** 구현
- [ ] **Step 4:** PASS
- [ ] **Step 5:** 커밋 `"travelpayouts client"`

---

### Task 3: 후보 선정

**Files:**
- Create: `core/select.py`
- Test: `tests/test_select.py`

**Interfaces:**
- Consumes: `TPPrice`, `DatePair`, `date_pairs`
- Produces:
  - `Candidate(route_code: str, pair: DatePair, tp_price_per_adult: int | None, source: Literal["tp","rotation"])`
  - `pick_candidate(route_code: str, tp_prices: list[TPPrice], allowed: list[DatePair], today: date) -> Candidate`

규칙: `allowed`에 있는 쌍만 사용 → transfers 0 중 최저가 → 없으면 transfers 1 중 최저가 → 그래도 없으면 `allowed[today.toordinal() % len(allowed)]`, `source="rotation"`, 가격 None.

- [ ] **Step 1: 실패 테스트**

```python
def test_prefers_direct_even_if_pricier(): ...  # 직항 200000, 경유 150000 → 직항 선택
def test_ignores_pairs_not_allowed(): ...       # 4박 저가는 무시
def test_rotation_when_no_data():
    c = pick_candidate("GUM", [], PAIRS, date(2026,12,18))
    assert c.source == "rotation" and c.pair == PAIRS[date(2026,12,18).toordinal() % len(PAIRS)]
```

- [ ] **Step 2:** FAIL 확인 → **Step 3:** 구현 → **Step 4:** PASS → **Step 5:** 커밋 `"candidate selection"`

---

### Task 4: SerpApi 클라이언트

**Files:**
- Create: `core/serpapi.py`, `tests/fixtures/serp_round_trip.json`
- Test: `tests/test_serpapi.py`

**Interfaces:**
- Produces:
  - `Quote(route_code: str, pair: DatePair, total_krw: int, stops: int, airline: str, depart_time: str, arrive_time: str, booking_url: str)`
  - `search_round_trip(route: Route, origin: str, pair: DatePair, api_key: str, session=None) -> dict` (원본 JSON)
  - `parse_quotes(route_code: str, pair: DatePair, payload: dict) -> dict[str, Quote | None]` — 키 `"direct"`, `"one_stop"`

파라미터: `engine=google_flights, departure_id=origin, arrival_id=route.serp_arrival, outbound_date, return_date, type=1, adults=2, children=2, currency=KRW, hl=ko, gl=kr, api_key`. `best_flights + other_flights` 합침. `stops = len(layovers)`; 2 이상 버림. `booking_url = search_metadata.google_flights_url`. `airline`은 첫 구간 airline, 시간은 첫 구간 출발/마지막 구간 도착. 오류(`error` 키·HTTP 오류)는 `SerpError`.

- [ ] **Step 1: fixture 확보.** SerpApi 키가 준비되면 실제로 1회 호출(ICN→FUK, 아무 목/일)해서 키를 지운 응답을 `tests/fixtures/serp_round_trip.json`에 저장한다. 구글 플라이트 화면의 같은 조건 4인 가격과 비교해서 `price`가 **4인 총액**인지 확인한다. 1인가라면 이 태스크를 멈추고 보고한다. 키가 아직 없으면 문서 예시 형식으로 fixture를 만들고 이 확인 항목을 TODO로 남긴다(Task 9 전에 반드시 해소).
- [ ] **Step 2: 실패 테스트**

```python
def test_parse_picks_cheapest_direct_and_one_stop():
    q = parse_quotes("FUK", PAIR, FIXTURE)
    assert q["direct"].stops == 0 and q["direct"].total_krw == <fixture 직항 최저가>
    assert q["one_stop"] is None or q["one_stop"].stops == 1
    assert q["direct"].booking_url.startswith("https://www.google.com/travel/flights")

def test_two_stop_flights_dropped(): ...
def test_params_include_four_passengers():
    s = FakeSession(FIXTURE); search_round_trip(ROUTE, "ICN", PAIR, "k", session=s)
    assert s.params["adults"] == 2 and s.params["children"] == 2 and s.params["currency"] == "KRW"
```

- [ ] **Step 3:** FAIL → **Step 4:** 구현 → **Step 5:** PASS → **Step 6:** 커밋 `"serpapi client"`

---

### Task 5: 저장소, 한도, 특가 판정

**Files:**
- Create: `core/storage.py`, `core/deals.py`
- Test: `tests/test_storage.py`, `tests/test_deals.py`

**Interfaces:**
- Produces:
  - `read_history(path: str) -> list[dict]` / `append_history(path: str, rows: list[dict]) -> None` — CSV 열 `run_date,route,depart,return,total_krw,stops`
  - `read_latest(path: str) -> dict | None` / `write_latest(path: str, data: dict) -> None` (UTF-8, `ensure_ascii=False`)
  - `quota_used(latest: dict | None, month: str) -> int` — `latest["quota"]` 가 `{"month": "2026-12", "auto_used": n}`, 달이 바뀌면 0
  - `Judgement(status: Literal["deal","normal","collecting"], avg_krw: int | None, change_pct: float | None)`
  - `judge(route_code: str, total_krw: int, history: list[dict], today: date, cfg: Config) -> Judgement` — 같은 노선, `stops == 0`, `today-30일 < run_date < today` 행으로 평균. 행 수 < 7 → collecting. `total <= avg*(1-0.15)` → deal.

- [ ] **Step 1: 실패 테스트**

```python
def test_collecting_under_seven_days(): ...           # 6행 → "collecting"
def test_deal_at_minus_15_percent():
    j = judge("FUK", 850000, hist(avg=1000000, n=10), TODAY, CFG); assert j.status == "deal"
def test_not_deal_at_minus_14_percent(): ...
def test_one_stop_rows_excluded_from_average(): ...
def test_quota_resets_on_new_month():
    assert quota_used({"quota": {"month": "2026-12", "auto_used": 180}}, "2027-01") == 0
```

- [ ] **Step 2:** FAIL → **Step 3:** 구현 → **Step 4:** PASS → **Step 5:** 커밋 `"history, quota, deal judgement"`

---

### Task 6: 일일 작업 오케스트레이션

**Files:**
- Create: `jobs/__init__.py`, `jobs/daily.py`
- Test: `tests/test_daily.py`

**Interfaces:**
- Consumes: Task 1~5 전부
- Produces: `run(today: date, cfg: Config, tp_fetch, serp_search, data_dir: str, now: datetime) -> dict` (작성된 latest 반환). `__main__`은 환경변수 `TP_TOKEN`, `SERPAPI_KEY`로 실제 함수를 주입하고 KST 기준 today/now로 실행.

`latest.json` 형식:
```json
{"updated_at": "2026-12-19T07:03:00+09:00", "passengers": "성인2·소아2",
 "quota": {"month": "2026-12", "auto_used": 42},
 "routes": [{"code":"FUK","name":"후쿠오카","depart":"2026-12-24","return":"2026-12-27",
   "total_krw":842000,"estimated":false,"stops":0,"airline":"제주항공",
   "depart_time":"...","arrive_time":"...","booking_url":"...",
   "status":"deal","avg_krw":1066000,"change_pct":-21.0,
   "one_stop": {"total_krw":790000,"airline":"..."} ,
   "trend":[{"date":"2026-11-20","total_krw":1010000}], "stale_days":0, "source":"tp"}]}
```

동작: 노선별로 TP 7개월치 조회(실패하면 빈 목록) → 후보 → 한도 남으면 SerpApi(실패 시 이전 latest의 해당 노선을 복사하고 `stale_days += 1`) → 한도 없으면 `total_krw = tp_price_per_adult`, `estimated: true`, `status: "collecting"` → 직항 결과만 history에 추가 → trend는 최근 30일 history → 정렬: deal 먼저, 그다음 total 오름차순.

- [ ] **Step 1: 실패 테스트** (가짜 tp_fetch/serp_search 주입, tmp_path)

```python
def test_writes_six_routes_and_counts_quota(tmp_path): ...       # auto_used == 6
def test_one_route_serp_error_keeps_previous_value(tmp_path):
    # 이전 latest에 FUK 900000 → 오늘 FUK만 SerpError
    assert fuk["total_krw"] == 900000 and fuk["stale_days"] == 1
    assert len(latest["routes"]) == 6
def test_quota_exhausted_uses_tp_estimate(tmp_path):
    # 이전 quota auto_used=200 같은 달
    assert all(r["estimated"] for r in latest["routes"] if r["source"] == "tp")
    assert serp_calls == 0
def test_deals_sorted_first(tmp_path): ...
def test_api_keys_never_written(tmp_path):
    assert "SECRETKEY" not in (tmp_path/"latest.json").read_text()
```

- [ ] **Step 2:** FAIL → **Step 3:** 구현 → **Step 4:** `pytest -v` 전체 PASS → **Step 5:** 커밋 `"daily job"`

---

### Task 7: 아이폰 웹페이지

**Files:**
- Create: `web/index.html`, `web/icon-180.png` (단색 비행기 아이콘, 직접 그림)

**Interfaces:**
- Consumes: `data/latest.json` (같은 사이트 경로 `./data/latest.json`)

요구: 스펙 6절 레이아웃. 상단에 갱신 시각과 "성인2·소아2 · 인천 출발 · 3박4일". 특가 카드는 빨간 강조와 "🔥 특가". `estimated: true`이면 "1인 추정가"라고 표시하고 4인 총액으로 보이지 않게 한다. `status: "collecting"`이면 "기준 수집 중". `stale_days > 0`이면 "N일 전 데이터". `now - updated_at > 36h`이면 상단 경고. 행을 탭하면 펼쳐서 SVG 30일 추이와 1회 경유 최저가를 보여준다. "예약하러 가기"는 `booking_url`을 새 탭으로 연다. `apple-touch-icon`, `apple-mobile-web-app-capable` 메타 포함. 외부 라이브러리 없음.

- [ ] **Step 1:** Task 6 테스트용 latest를 `web/data/latest.json`에 샘플로 복사(커밋 안 함, .gitignore)
- [ ] **Step 2:** 브라우저 모바일 뷰(375×812)로 열어 확인: 특가가 맨 위, 추정가 문구, 펼침 그래프, 예약 버튼 링크
- [ ] **Step 3:** 샘플의 `updated_at`을 40시간 전으로 바꿔 경고가 뜨는지 확인
- [ ] **Step 4:** 커밋 `"mobile web page"`

---

### Task 8: 윈도우 GUI (EXE)

**Files:**
- Create: `app/__init__.py`, `app/settings.py`, `app/gui.py`
- Test: `tests/test_settings.py`

**Interfaces:**
- Consumes: `load_config`, `Route`, `DatePair`, `search_round_trip`, `parse_quotes`
- Produces:
  - `settings_dir() -> Path` — `%APPDATA%\FlightDeals` (없으면 `~/.flightdeals`)
  - `load_settings() -> dict` / `save_settings(d: dict) -> None` — 키 `serpapi_key`, `pages_url`, `manual_quota: {"month","used"}`
  - `manual_remaining(s: dict, month: str, cap: int = 50) -> int`; `should_warn(s, month, warn_at=40) -> bool`
  - `return_date(depart: date) -> date` (= depart + 3일)
  - `fetch_latest(url: str, cache_path: Path) -> tuple[dict, bool]` — (데이터, 오프라인여부). 실패하면 캐시를 반환
  - EXE는 `config.yaml`을 번들에 포함한다(`--add-data`). `load_config`는 `sys._MEIPASS`도 찾는다.

GUI: `ttk.Notebook` 탭 2개.
- **"오늘의 특가":** Treeview 열(노선, 출발~귀국, 4인 총액, 평균대비, 직항/경유, 상태). 특가 행은 빨간 태그. 더블클릭하면 `webbrowser.open`. 아래쪽 Canvas에 선택 노선의 30일 추이. 상단에 갱신 시각과 오프라인·36h 경고.
- **"직접 조회":** 노선 Combobox, 출발일 Combobox(`date_pairs` 목록), 귀국일 라벨, "조회" 버튼, 결과 라벨과 예약 버튼, "이번 달 남은 횟수 N/50" 표시.
- **설정 창:** SerpApi 키(마스킹), Pages URL.
- 네트워크 호출은 `threading.Thread`로 하고 결과는 `after()`로 UI에 반영한다.

- [ ] **Step 1: 실패 테스트**

```python
def test_return_date_is_three_nights(): assert return_date(date(2027,1,7)) == date(2027,1,10)
def test_manual_quota_resets_monthly(): ...
def test_warn_after_40(): ...
def test_fetch_latest_falls_back_to_cache(tmp_path): ...   # 잘못된 URL → (캐시, True)
def test_settings_roundtrip(tmp_path, monkeypatch): ...
```

- [ ] **Step 2:** FAIL → **Step 3:** settings 구현 → **Step 4:** PASS
- [ ] **Step 5:** gui.py 구현 후 `python -m app.gui`로 수동 확인(샘플 latest로 표, 더블클릭, 오프라인 표시)
- [ ] **Step 6:** 커밋 `"windows gui"`

---

### Task 9: 깃허브 자동화, 배포, 안내서

**Files:**
- Create: `.github/workflows/daily.yml`, `.github/workflows/build-exe.yml`, `README.md`

**daily.yml:** `schedule: cron "0 22 * * *"` + `workflow_dispatch`. ubuntu, Python 3.12, `pip install -r requirements.txt`, `python -m jobs.daily` (env: secrets). `data/` 변경을 `github-actions[bot]`으로 커밋하고 push한다. 이어서 `site/`에 `web/*` + `data/`를 복사하고 `actions/upload-pages-artifact` → `actions/deploy-pages`. 권한은 `contents: write, pages: write, id-token: write`.

**build-exe.yml:** `push: tags: ["v*"]` + `workflow_dispatch`. windows-latest에서 `pyinstaller --onefile --noconsole --name FlightDeals --add-data "config.yaml;." app/gui.py`를 실행하고, `softprops/action-gh-release`로 `dist/FlightDeals.exe`를 Releases에 올린다.

**README.md** (한국어):
① Travelpayouts 가입, Aviasales 연결, 토큰 위치
② SerpApi 무료 가입, 키 위치
③ Secrets 등록
④ Settings → Pages → Source "GitHub Actions"
⑤ Actions에서 daily 수동 실행
⑥ 아이폰 사파리 → 공유 → 홈 화면에 추가
⑦ Releases에서 EXE 다운로드, "추가 정보 → 실행"
⑧ EXE 설정에 키와 Pages URL 입력

- [ ] **Step 1:** Task 4 Step 1의 TODO(가격이 4인 총액인지)가 해소됐는지 확인한다. 미해소면 여기서 멈춘다.
- [ ] **Step 2:** 사용자의 저장소에 push하고 Secrets 등록을 확인한다. 등록은 사용자가 하거나, 사용자 승인 후 진행한다.
- [ ] **Step 3:** daily를 `workflow_dispatch`로 실행한다. 확인할 것: 성공, `data/latest.json` 커밋, Pages URL에서 6개 노선 표시, `auto_used == 6`
- [ ] **Step 4:** 태그 `v0.1.0`을 push한다. 확인할 것: Releases에 `FlightDeals.exe`가 올라오고, 사용자 PC에서 더블클릭으로 표가 뜸
- [ ] **Step 5:** 커밋 `"ci, pages, exe release, readme"`
