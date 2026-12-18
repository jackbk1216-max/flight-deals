# ✈ 우리 가족 항공권 특가 찾기

인천 출발 6개 노선(오키나와·후쿠오카·도쿄·오사카·홍콩·괌)을 대상으로 해요.
3박 4일(목→일, 토→화) 일정의 **성인2·소아2 4인 최저가**를 매일 아침 7시에 자동으로 찾아요.

- 📱 아이폰: `https://jackbk1216-max.github.io/flight-deals/`
- 💻 윈도우: [Releases](../../releases)에서 `FlightDeals.exe` 다운로드 후 더블클릭

## 처음 한 번만 하는 설정

### 1. Travelpayouts 토큰
1. https://www.travelpayouts.com 에 가입해요(이메일 가입 추천).
2. 대시보드에서 **Programs → Aviasales**를 찾아 **Join(참여)** 해요.
3. **Profile → API token**(또는 Tools → API)에서 토큰을 복사해요.

### 2. SerpApi 키
1. https://serpapi.com 에 무료 플랜(월 250회)으로 가입하고 이메일 인증을 해요.
2. https://serpapi.com/manage-api-key 에서 키를 복사해요.

### 3. 깃허브에 키 등록
저장소에서 **Settings → Secrets and variables → Actions → New repository secret**으로 들어가 두 개를 등록해요.
- `TP_TOKEN` = Travelpayouts 토큰
- `SERPAPI_KEY` = SerpApi 키

### 4. 깃허브 Pages 켜기
**Settings → Pages → Build and deployment → Source**를 **GitHub Actions**로 바꿔요.

### 5. 첫 실행
**Actions → daily-search → Run workflow**를 눌러요. 2~3분 뒤 위 아이폰 주소에 결과가 떠요.

### 6. 아이폰 홈 화면에 추가
사파리로 주소를 열고 **공유 버튼 → 홈 화면에 추가**를 눌러요.

### 7. 윈도우 프로그램
1. Releases에서 `FlightDeals.exe`를 받아 더블클릭해요.
2. "Windows의 PC 보호" 창이 뜨면 **추가 정보 → 실행**을 눌러요. 서명하지 않은 개인용 프로그램이라 처음 한 번 뜨는 창이에요.
3. **설정** 버튼에서 SerpApi 키를 넣으면 "직접 조회" 탭을 쓸 수 있어요. 키는 이 PC(`%APPDATA%\FlightDeals`)에만 저장돼요.

## 화면 보는 법
- **🔥 특가**: 그 노선의 최근 30일 평균보다 15% 이상 싼 경우예요.
- **기준 수집 중**: 기록이 7일 미만이라 아직 특가를 판단하지 않아요.
- **1인 추정가**: 무료 조회 한도를 다 썼거나 4인 조회에 실패해서, 성인 1명 기준 참고 가격만 보여주는 경우예요.
- **N일 전 데이터**: 오늘 조회에 실패해서 이전 결과를 보여주는 경우예요.
- **"예약하러 가기"**: 구글 플라이트 결과로 이동해요. 결제는 직접 해요.

## 무료 한도
SerpApi는 월 250회까지 무료예요.
- 자동 조회는 하루 6회, 월 최대 200회까지만 써요.
- 남는 50회는 EXE의 직접 조회용이에요. 40회를 넘으면 경고가 떠요.

## 설정 바꾸기
`config.yaml`에서 노선, 요일, 기간, 특가 기준을 바꿀 수 있어요.

## 개발
```bash
pip install -r requirements-dev.txt
pytest -q
python -m app.gui             # GUI 실행
TP_TOKEN=... SERPAPI_KEY=... python -m jobs.daily   # 실제 조회 1회
```
