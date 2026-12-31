# 텐배거 헌터 - 버전 기록

---

## v9.10 — 분기 비교 저장 오류 수정 + 실행 API 인증 (2026-12)

### 수정
- 분기 비교 결과를 DB에 저장할 때 나던 SQL 문법 오류를 고쳤다 (`:x::jsonb` → `CAST(:x AS jsonb)`).
- 분기 비교 캐시에 금액 지표가 없으면 실적 서프라이즈가 빈 결과 대신 연간 비교를 보여준다.

### 보안
- `POST /api/v2/etl/run`, `POST /api/v2/admin/quarter-compare/precache`에 `X-Cron-Token` 인증을 추가했다. 응답 구조는 그대로다.
- 카카오 Push 테스트, 정확도 검증·백필 실행, 요소 IC 측정·상태 변경, 종목 캐시 갱신 API에도 같은 인증을 추가하고 수동 워크플로우 3개가 토큰을 보내게 했다.
- `daily-etl.yml`이 GitHub Secret `CRON_SECRET`을 헤더로 보낸다.

---

## v9.9 — Threads 매일 발행 (2026-12)

### 수정
- Threads 기본 발행 요일을 월·수·금에서 매일 18:30으로 변경. 환경변수로 덮어쓸 수 있다.

---

## v9.8 — Threads 첫 발행 배치 큐 적재 (2026-12)

### 추가
- Threads 게시물 6편(seed_batch1.json)을 발행 큐에 자동 적재한다. source_key로 중복 적재를 막는다.

---

## v9.7 — 요금제 페이지 v2 반영 (2026-12)

### 수정
- 요금제 혜택 설명을 v2 기준(5고리 근거·출처 공개, 분기 진척 업데이트)으로 교체.
- "10배 성장" 같은 수익 기대 표현을 제거하고 투자 책임 고지를 추가.

---

## v9.6 — 첫 화면 v2 교체 (2026-12)

### 수정
- 첫 화면(`/`)을 v2(테마→5고리 근거→내 돈 시나리오)로 교체. UTM 쿼리와 해시를 그대로 전달한다.
- 기존 재무 점수 화면은 `legacy.html`로 강등해 참고용으로만 유지한다.

---

## v9.5 — 후보 근거 10건 추가 (2026-12)

### 추가
- 산일전기·대한전선·클래시스·파마리서치·ISC·테크윙에 출처(DART 공시·IR·증권사 리포트) 있는 5고리 근거 10건을 채웠다.
- 1차 출처를 확인하지 못한 근거(제룡전기·원텍 등)는 반영하지 않고 미확인으로 유지했다.

---

## v9.4 — 콘텐츠 UTM 추적 + 소재 기둥 전환 (2026-12)

### 수정
- Threads 발행 링크에 UTM(utm_source=threads) 자동 부착 (`threads-auto/utm.py` 공통 헬퍼).
- 숏츠 설명란 CTA 링크에 UTM(utm_source=yt_shorts, utm_content=회차) 규칙 반영, shorts feed에도 적용.
- Threads 소재 생성을 실패 기록 공개·5고리 해부·테마 근거 추적·빌드인퍼블릭 4개 기둥 중심으로 전환. 확정적 후보 표현·수익 보장 뉘앙스 금지 명시.

---

## v9.3 — 옛 등급 라벨 철거 + v2 근거 유료 경계 (2026-12)

### 배경
- 옛 재무 점수 등급은 자체 백테스트에서 실패 판정됐으나 첫 화면이 '텐배거 후보' 라벨을 전면에 보여주고 있었다. v2 무료/유료 경계도 없었다.

### 수정
- `index.html`·`screener.html`·`dashboard.html`: 등급 라벨을 중립 표현(재무점수 상위 구간/중상위/중간/하위)으로 교체, 상단에 백테스트 실패 안내 배너와 v2 링크 추가. 로직과 API 응답은 유지.
- `GET /api/v2/candidates/{ticker}`: 비로그인·무료 사용자는 근거 서술·출처 링크를 서버에서 마스킹하고 `locked=true` 반환. 고리 단계와 확인/미확인 상태는 공개. 유료 구독자는 전체 공개.
- `v2.html`: 잠금 시 요금제 안내 표시.

---

## v9.2 — 퍼널 이벤트 수집 + 관리자 매출 대시보드 (2026-12)

### 배경
- 유입→가입→결제→유지 중 어디서 사람이 빠지는지, 지금 매출이 얼마인지 한 번에 볼 곳이 없었다.

### 추가
- **`events` 테이블** (`scripts/init.sql`, `CREATE TABLE IF NOT EXISTS`): `event_name`, `user_id`(NULL 가능), `utm_source/medium/campaign/content`, `page`, `created_at`.
- **`POST /api/events`** (`backend/app/api/events.py`, 인증 불필요): `event_name`은 `page_view`, `signup_complete`, `paywall_view`, `checkout_click`, `payment_complete`만 받는다(그 외 422). UTM 각 100자, `page` 200자 초과는 422. `user_id`는 본문이 아니라 Bearer 토큰에서만 읽는다.
- **`frontend/funnel.js`**: URL의 `utm_*`를 sessionStorage에 저장하고 `page_view`를 보낸다. `v2.html`, `index.html`, `pricing.html` 맨 끝에서 불러오고, `pricing.html`은 `paywall_view`도 보낸다. 전송 실패는 무시해 기존 화면 동작에 영향이 없다.
- **`GET /api/admin/revenue?secret=`** (기존 `_check_secret`): 전체 가입자, 유료 구독자(tier별, 사용자별 최신 active·미만료 구독 기준, 구 premium/platinum은 pro), MRR(현재 요금표 × 구독자 수), 최근 30일 결제 건수·금액(`status='done'`), 무료→유료 전환율(유료 구독자 ÷ 전체 가입자), `utm_source`별 이벤트 퍼널(UTM 없음은 `(direct)`). 테이블·컬럼이 없으면 해당 값은 0/빈 값.

---

## v9.1 — 제품 흐름 v2 5단계: 첫 테마 3개 + 후보 판정·승인 스냅샷 잡 (2026-12)

### 추가
- **첫 테마 3개** (`content/product/themes/`, AI 초안, 오너 위임 승인 2026-12-05): 전력망 교체 주기(5종목), K-미용 의료기기 수출(3종목), AI 반도체 테스트 소모품(3종목).
  4필터를 모두 채우고 테마마다 출처를 달았다. 후보 11개 모두 생존 기준 통과(최근 분기 부채비율 200% 이하, 2025년 흑자, DART·FinQuest 확인).
  종목 근거는 출처가 있는 4건만 넣었다. 나머지 고리는 화면에 "미확인"과 필요한 근거로 보인다.
- **`product_refresh` 잡** (`backend/app/workers/product_refresh.py`, 일 22:00 KST, GitHub Actions와 내부 스케줄러 양쪽에 등록):
  승인 후보마다 운영 DART·주가·수급으로 종목 화면을 만들어 5고리 단계·시장 반영을 `product_candidate_status`에 남기고,
  스냅샷이 없는 후보는 그 화면과 10년 시나리오를 검증 일지에 고정한다(`TB-<종목>-<승인일>`, 수정 불가).
  기동 시 판정이 한 번도 없는 승인 후보가 있으면 한 번 바로 돌린다.
- `GET /api/v2/themes/{id}` 후보에 `stage`(판정값 우선), `stage_label`, `market_label`, `computed_at`.

### 수정
- `/v2.html` 종목 화면: 5고리 숫자 값이 묶음일 때 `[object Object]`로 보이던 것을 "매출 증가율 12.1, 계약부채 전전기 12억, 당기 34억"처럼 표시. 외국인 보유율 끝값이 없으면 "→ null%" 대신 줄을 숨김 (오너 운영 화면 녹화 2026-12-05).

---

## v9.0 — 정기 잡을 외부 트리거로 분리: Railway Serverless 켜도 스케줄 유지 (2026-12)

### 배경
- Railway `tenbagger` 서비스가 하는 일 없이도 600~700MB를 24시간 잡고 있어 메모리 요금이 계속 나온다 (이번 주기 RAM $8.37).
- Serverless(App Sleeping)를 켜면 쉬는 동안 요금이 거의 0이 되지만, 정기 잡 10개가 웹서버 안 APScheduler에 묶여 있어 서버가 자면 잡도 멈춘다.
- 뉴스 잡(04:00)만 웹서버 프로세스 안에서 돌아, 끝난 뒤에도 메모리가 반환되지 않았다.

### 추가
- **`POST /api/v2/cron/{job}`**, **`GET /api/v2/cron/{job}`** (`backend/app/api/v2_cron.py`): 9개 잡(`news_daily`, `advisor_daily`, `quarterly_alert_daily`, `weekly_report`, `price_alert_daily`, `accuracy_weekly`, `weight_tuner_weekly`, `threads_publish`, `threads_refill`)을 밖에서 부르고 결과를 조회한다. `X-Cron-Token` 헤더가 환경변수 `CRON_SECRET`과 같아야 하고, 같은 잡이 돌고 있으면 새로 시작하지 않는다.
- **`.github/workflows/scheduled-jobs.yml`**: 목표 시각 15분 전에 떠서 그 시각까지 기다린 뒤 서버를 깨우고(502면 재시도) 잡을 부른 다음, 끝날 때까지 1분마다 상태를 본다. 그 응답이 서버의 바깥 트래픽이라 잡 도중 Railway가 재우지 않는다. 수동 실행 버튼(잡 선택) 포함.

### 변경
- 잡 실행 코드를 `backend/app/workers/cron_jobs.py` 한 곳으로 모았다. 내부 스케줄러와 외부 트리거가 같은 함수를 쓴다.
- **뉴스 잡도 별도 프로세스**(`python -m app.workers.news_worker --sector-only`, 제한 30분)에서 돈다.
- `CRON_SECRET`이 설정되면 내부 APScheduler(ETL 포함)를 켜지 않는다. 설정이 없으면 지금처럼 내부 스케줄러가 돈다. 이 모드에서는 `THREADS_POST_DAYS`/`THREADS_POST_TIME`이 아니라 워크플로우의 cron이 발행 시각을 정한다.
- `daily-etl.yml`: 호출 전에 서버를 깨우고, ETL이 끝날 때까지 1분마다 `/api/v2/etl/status`를 보며 실패하면 Actions를 실패로 표시한다.

---

## v8.9 — 제품 흐름 v2 4단계: 새 화면 `/v2.html` (2026-11)

### 추가
- **`frontend/v2.html`**: 승인된 프로토타입 v2의 배치(첫 화면·① 후보 찾기·② 관심종목·③ 내 돈·검증 일지, 휴대폰 하단 탭)를 그대로 쓰고 데이터는 `/api/v2/themes|snapshots|candidates|simulate`와 `/api/search`에서 받는다. 예시 데이터는 모두 뺐다 (W 사례·숏츠 카드는 실제 값이라 유지).
  - 종목 화면: 5고리마다 숫자 판정(값·기준)과 출처 링크 있는 근거, 필요한 근거를 따로 보여 준다. 매출·영업이익 3년, 시장 반영(주가·외국인·기관·판정 규칙·소스).
  - 내 돈: 서버 시나리오와 가정 출처를 그대로 보여 주고, 비교 사례가 전체 표본이면 그 사실을 적는다.
  - 모든 호출에 로딩·빈 상태·실패 메시지, `res.ok` 확인, `encodeURIComponent`, API 문자열 escape.
  - 관심종목은 이 브라우저(localStorage)에만 저장 (로그인 연동 전).
- 지금 첫 화면(`index.html`)은 그대로 둔다. 운영 확인 뒤 7단계에서 바꾼다.

---

## v8.8 — 종목 화면 수급: 네이버 모바일 경로 추가 + 실패 진단 (2026-11)

### 수정
- 운영에서 v8.7의 수급 소스 3개가 모두 "빈 응답"이었다 (오너 확인 2026-11-26).
  - **네이버 증권 모바일 JSON**(`m.stock.naver.com/api/stock/{code}/trend`)을 첫 소스로 추가. 외국인·기관 순매수와 외국인 보유율을 1년치 모은다.
  - 네이버 PC 페이지가 표 없이 돌아오면 HTTP 상태·길이·앞부분을 `flow.errors`에 남긴다 (차단 페이지인지 구조 변경인지 구분).
  - pykrx 투자자별 데이터는 KRX 로그인(`KRX_ID`/`KRX_PW`)이 있어야 받는다. 없으면 그 이유를 `flow.errors`에 적는다.

---

## v8.7 — 제품 흐름 v2 3단계: 내 돈 그려보기 API (2026-11)

### 추가
- **`GET /api/v2/simulate?ticker=&amount=&mode=lump|monthly&years=10`** (`backend/app/domain/money_sim.py`):
  약세·기본·강세 연 성장률과 연도별 평가액, 그리고 가정의 출처(`assumptions.basis`, `assumptions.rule`).
  - 가정 = 회사 최근 2년 매출 CAGR(DART) + `backfill_results`에 쌓인 과거 사례의 연환산 수익률 분포.
    약세는 사례 하위 25%, 기본은 중앙값, 강세는 회사 CAGR과 사례 상위 10% 중 작은 값. 사례가 5개 미만이면 회사 실적만 쓴다.
  - 연 -20%~+30%로 제한. 등급별 고정 기대수익은 쓰지 않는다 (proof #6). 배당은 넣지 않았다.
  - 5고리 단계별 사례가 아직 없어서 비교 사례는 전체 표본이고, 응답에 그렇게 적는다.
- 기존 `/api/v2/portfolio/simulate`와 `simulator.py`는 그대로 둔다 (새 화면이 대체한 뒤 정리).

### 수정
- **`/api/v2/candidates/{ticker}` 시장 반영 수급이 운영에서 비어 있음** (오너 확인 2026-11-26, 제룡전기 `flow.days: 0`):
  네이버 '투자자별 매매동향' 한 소스에만 의존했다. 이제 네이버 '외국인·기관 순매매'(13쪽 ≈ 1년, 외국인 보유율 포함) →
  KRX(pykrx) → 기존 소스 순으로 시도하고, 응답에 `flow.source`(쓰인 소스)와 `flow.errors`(실패 이유)를 싣는다.

---

## v8.6 — 제품 흐름 v2 2단계: 종목 화면 API (2026-11)

### 추가
- **`GET /api/v2/candidates/{ticker}`** (`backend/app/domain/candidate_view.py`): 종목 화면(② 확인한다)에 필요한 것을 한 번에 돌려준다.
  - 5고리마다 숫자 판정(기존 `thesis_checklist.evaluate`, DART)과 서술 근거(`product_link_evidence`, 출처 있는 것만 `확인`),
    아직 채워야 할 서술 항목 목록
  - 재무 3년(매출·영업이익·순이익), 속한 승인 테마
  - 시장 반영 1년: 주가 변화(기존 주가 캐시) + 같은 기간 외국인·기관 누적 순매수(기존 네이버 수급 스크래퍼).
    `아직 덜 알려짐 / 반영 시작 / 가격에 반영 중` 판정 기준 문장을 응답에 함께 싣는다. 확인 신호이지 매수 신호가 아니다.
  - 가져오지 못한 조각은 `미확인`과 null로 둔다. 6시간 캐시.
- 기존 `/api/*`·기존 v2 응답은 바뀌지 않는다.

---

## v8.5 — 제품 흐름 v2 1단계: 테마·검증 일지 테이블과 API (2026-11)

### 배경
`ops/product/` 방향(찾는다 → 확인한다 → 그려 본다)을 실제 데이터로 옮기는 첫 단계. 세션은 운영 DB에 닿지 못하므로
테마와 승인 스냅샷의 원본을 저장소 파일로 두고, 기동할 때 DB로 옮긴다. 기존 `/api/*`와 기존 테이블은 그대로다.

### 추가
- **`scripts/init.sql`**: `product_themes`, `product_theme_candidates`, `product_link_evidence`, `product_snapshots`,
  `product_quarterly_checks`. 스냅샷은 트리거로 수정·삭제를 막는다(바뀌면 새 버전 행).
- **`backend/app/domain/product_seed.py`**: `content/product/` JSON → DB 동기화. 4필터가 빈 테마는 올리지 않고,
  출처 링크 없는 근거는 `미확인`으로 저장한다. 이미 들어간 스냅샷과 내용이 다르면 경고만 남긴다.
- **`backend/app/api/v2_product.py`**: `GET /api/v2/themes`, `/api/v2/themes/{id}`, `/api/v2/snapshots`,
  `/api/v2/snapshots/{id}`. 초안 테마는 공개하지 않는다.
- **`content/product/README.md`**: 원본 파일 형식.

---

## v8.4 — 제품 방향 매뉴얼: 찾는다 → 확인한다 → 그려 본다 (2026-11)

### 배경
기능이 20개 넘게 쌓이면서 단기 시세(수급·뉴스 감성), 계좌 관리(보유·스왑), 장기 가치(재무·시뮬레이션)가
같은 무게로 섞여 있었다. 메인 등급은 자체 10년 백테스트에서 실제 수익률과 역상관인데 화면에 그대로였고,
시뮬레이터는 등급별 고정 기대수익을 가정했다. 무엇을 넣고 뺄지 정할 기준이 없었다.

### 추가
- **`ops/product/`**: 오너 인터뷰(2026-11-24)로 정한 제품 방향. 후보는 시대 흐름 → 재무 최소선 → 5고리 단계순,
  테마 내러티브는 버핏·멍거 필터 네 개를 채워 AI가 초안·오너가 승인, 시뮬레이션 가정은 회사 실적과 비슷한 과거 사례 범위,
  승인 스냅샷은 고정해 Notion에도 남긴다. 검증은 단기 수익률이 아니라 근거 출처·고리 진척·스냅샷 누적으로. 코드 변경은 없다.

---

## v8.3 — 보안: /api/health가 OpenAI 키 앞자리를 노출하지 않게 (2026-11)

### 배경
`/api/health`는 Railway 헬스체크용 공개 엔드포인트인데, 응답의 `openai_key_preview`·`env_openai`에
OpenAI API 키 앞 10자리가 그대로 담겨 누구나 볼 수 있었다.

### 수정
- **`backend/app/main.py`**: 두 필드는 v1 응답 호환을 위해 남기고 값만 바꿨다. `openai_key_preview`는 `SET`/`EMPTY`,
  `env_openai`는 `IN_ENV`/`NOT_IN_ENV`. 키 문자는 내보내지 않는다. 키 교체는 하지 않았다(오너 결정).

---

## v8.2 — 배포 재발 방지: 백엔드 의존성 전부 정확한 버전으로 고정 (2026-11)

### 배경
v8.1에서 `sqlalchemy`만 2.1 미만으로 묶었지만, 나머지 15개 패키지도 버전 없이(또는 하한만) 적혀 있어
Railway가 빌드할 때마다 최신판을 받는다. `openai`는 `>=1.30.0`이라 이미 3.x가 설치되고 있었고,
`fastapi`·`bcrypt`·`pydantic` 중 하나만 큰 버전이 올라가도 같은 식으로 헬스체크 실패가 다시 날 수 있다.

### 변경
- **`backend/requirements.txt`**: 직접 의존성 16개를 `==`로 고정하고, `passlib`이 쓰는 `bcrypt`도 명시했다.
  값은 Python 3.11 새 가상환경에 지금 main의 requirements를 설치해 나온 버전 그대로다(= v8.1 빌드가 받는 버전).
  고정본으로 다시 설치해 `pip check` 통과, `pip freeze`가 고정 전과 완전히 같음, `uvicorn app.main:app` 기동 후
  `/api/health` 200, `passlib` bcrypt 해시·검증 통과를 확인했다. 코드 변경은 없다.

---

## v8.1 — 배포 복구: SQLAlchemy 2.1 미만으로 고정 (2026-11)

### 배경
`backend/requirements.txt`의 `sqlalchemy`가 버전 없이 적혀 있어 새로 빌드할 때마다 최신판이 설치된다.
2.1 계열(2.1.8~)이 나온 뒤 Railway 배포가 빌드는 통과하지만 헬스체크에서 실패해, 서비스는 두 달 전 빌드(#115)에
머물러 있었다. #120(스코어링 v2)과 #121(Railway 메모리 과금 절감) 이후의 변경이 운영에 반영되지 않았을 수 있다.

### 수정
- **`backend/requirements.txt`**: `sqlalchemy` → `sqlalchemy<2.1`. 2.0.x로 설치돼 앱 임포트까지 확인했다.

---

## v8.0 — 운영 매뉴얼: 모든 작업을 5단계 루프로 (2026-11)

### 배경
숏츠·Threads·구독·스코어링 자동화는 "실행" 단계는 대부분 돌아가지만, 결과를 검사하고 그 결과로
다음 회차를 정하는 단계가 비어 있었다. 숏츠 대본 점수가 기준 미달이어도 그대로 발행됐고, Threads 반응과
구독자 수는 어디에도 집계되지 않았다. 여러 작업 흐름이 같은 기능을 겹쳐 만들거나 버전 번호가 충돌하는
일도 반복됐다.

### 추가
- **`OPERATIONS_MANUAL.md`**: INTERVIEW → MANUAL → TOOLBOX → EXECUTE → VERIFY 다섯 단계로 각 자동화 흐름의 빈 칸을 표로 정리했다.
- **`ops/`**: 업무마다 매뉴얼 폴더 하나(숏츠·Threads·카드뉴스·구독·작업 위임). 폴더마다 절차(`SKILL.md`), 쓰는 파일 목록(`files/INDEX.md`),
  외부 증거로만 판정하는 완료 체크(`proof.md`), 고친 이력(`notes.md`)을 둔다. 결과가 틀리면 결과물이 아니라 매뉴얼을 고친다.
  지금 코드가 체크를 통과하지 못하는 곳은 각 `SKILL.md`의 "알려진 차이"에 적었다. 코드 변경은 없다.

---

## v7.9 — Railway 메모리 과금 절감: 새벽 ETL을 별도 프로세스로 (2026-11)

### 배경
2026-10-11~11-11 Railway 청구 $14.13 중 $13.90이 메모리 과금(평균 약 1.3GB를 한 달 내내 점유)이었다.
매일 02:00 전종목 ETL이 웹서버 프로세스 안(스레드)에서 돌아, 수집 중 커진 메모리가 끝난 뒤에도
반환되지 않고 하루 종일 과금됐을 가능성이 크다. 다른 스케줄 잡은 이미 별도 프로세스로 돈다.

### 변경
- **`v2_etl._run_etl_guarded`**: ETL을 `python -m app.workers.etl --market … [--skip-existing]`
  하위 프로세스로 실행한다. 종료와 함께 메모리가 반환된다. 종료 코드가 0이 아니면 `last_error`에 기록.
  `/api/v2/etl/run`·`/status` 시그니처와 응답 구조는 그대로.

---

## v7.8 — 스코어링 v2: 내러티브 체크리스트 + 검증 프로토콜 판정 (2026-09)

### 배경
`scoring_v2_design.md` §5는 발굴·모멘텀 점수를 제품에 반영하기 전에 세 가지를 확인하라고
정해 뒀다: Spearman이 기존 점수보다 높은지, 상위 10%가 TENBAGGER 등급과 시장을 이기는지,
실제 승자가 상위 분위로 올라오는지. 지금까지의 검증(`/api/v2/accuracy/factor-eval`)은
밴드별 중간값만 봤고 이 세 가지는 한 번도 계산된 적이 없다. 또 백필 유니버스가
"현재 점수 상위 N"이라 구 공식이 AVOID로 찍은 실제 승자가 표본에서 빠져 있었다.

### 추가
- **`GET /api/v2/accuracy/protocol?hold_years=5`**: `backfill_results`에서 quality·discovery·momentum
  세 점수의 코호트별 Spearman, 상위 10% 중간수익률과 시장 대비 초과, 실제 승자(코호트 수익률
  상위 5%)의 점수 백분위를 계산하고 discovery/momentum의 통과 여부를 판정한다. 읽기 전용.
- **`POST /api/v2/accuracy/backfill`**: `universe=sample`(점수와 무관한 고정 해시 표본)과
  `skip_existing=true`(이미 채워진 종목·연도는 건너뛰고 이어서 실행) 파라미터. 기본값은 기존 동작 그대로.
- **`run-factor-eval.yml`**: 위 두 파라미터를 넘기고, 마지막에 프로토콜 판정을 출력한다.
  수동 실행 기본값은 `universe=sample`, `skip_existing=true`.

- **`backtest.py`**: 과거 재무를 2015 사업연도 이전으로는 조회하지 않는다. DART 재무 API가
  2015년부터만 제공해 그 앞 연도는 연결·별도 두 번씩 빈 응답을 받으며 쿼터를 썼다. 결과는 같고 백필 한 건당
  DART 호출이 base_year 2017 기준 약 27회 → 9회로 준다.

### 참고
- 같은 이유로 base_year 2015·2016은 재무가 3년 미만이라 discovery·momentum이 계산되지 않는다.
  설계 문서의 "2014~2020 코호트"는 이 두 점수에 대해 재현할 수 없고, 유효 코호트는 **2017~2021**이다.

- **`agent_prompts/narrative_thesis_structure.md`** (초안): "수요 폭발 → 독자성 → 진입장벽 → 수급 불균형 →
  단가·마진 상승" 다섯 고리를 서술 판정(LLM, 근거 필수)과 숫자 확인(DART)으로 나눈 구조 정의.
  종목이 이야기의 몇 번째 고리에 와 있는지(`stage`)를 함께 낸다. 코드 반영은 오너 확정 후.

- **`GET /api/v2/company/{ticker}/thesis-checklist`** (`v2_thesis.py`, `domain/thesis_checklist.py`): 위 구조의
  다섯 고리를 서술 항목 10개(리서치 근거 전까지 전부 `미확인`)와 숫자 항목 12개로 판정하고 `stage`를 낸다.
  최신 사업보고서 1건(당기·전기·전전기)에서 매출총이익·재고·매출채권·계약부채·유형자산을 v2 전용으로
  추출해 종목당 DART 호출은 1~2회, 결과는 하루 캐시. GPT 호출 없음.
  제룡전기·HD현대일렉트릭·이마트 사업보고서 원자료로 점검해 규칙 두 개를 고쳤다(구조 문서 §7).

### 변경 없음
- `/api/*` v1 엔드포인트 시그니처·응답과 `calculate_tenbagger_score()`, 등급 기준은 그대로다.

---

## v7.5 — 숏츠 전망편 후보 2종 추가 검증 (2026-09)

### 추가
- **`backend/app/api/v2_shorts_feed.py`**: v6.9에서 "다음 차수 검증 대상"으로 남겨뒀던
  한화오션(042660)·풍산(103140)을 DART 사업보고서(11011, 연결 CFS)로 대조해 `CANDIDATES`에
  추가. **7종목 → 9종목**. 둘 다 편입 기준(2023→2024 매출·영업이익 동반 증가)을 충족한다.
  - 한화오션: 매출 4조8,602억→10조7,760억(2.2배), 영업이익 -1조6,136억(적자)→2,379억(흑자전환).
  - 풍산: 매출 4조3,730억→4조1,253억→4조5,544억, 영업이익 2,316억→2,286억→3,238억.

### 참고
- 한화오션은 기존 후보 HD한국조선해양(009540)과 조선업 턴어라운드 서사가 겹친다.
  `risk_note`에 명시해 두 종목을 같은 회차에 함께 다루지 않도록 했다.
- 풍산은 2024 매출이 2022년보다 소폭 높은 수준에 그쳐, 구리 가격에 연동된 원자재
  사이클 반등으로 다뤄야 한다는 점을 `risk_note`에 명시했다.

---

## v7.4 — 카드뉴스 발행 전 이미지 공개 확인 (2026-09)

### 배경
카드뉴스를 붙인 게시물은 이미지 주소를 함께 큐에 넣는데, Meta는 발행하는 그
순간에 그 주소로 이미지를 직접 가져간다. 카드 PNG는 저장소에 커밋하고 배포가
끝나야 주소가 살아나므로, 배포 전에 발행일이 오면 요청이 실패하고 그 게시물은
실패로 처리돼 버려졌다. 글과 카드 다섯 장을 다시 만들어야 했다.

### 추가
- **`publisher.py`**: 캐러셀 발행 직전에 이미지 주소가 실제로 열리는지 확인한다.
  하나라도 아직 안 열리면 그 아이템을 실패로 적지 않고 제자리에 둔 채 **큐의
  다음 대기 글로 넘어간다**. 배포 전 카드 하나가 큐 앞에 앉아 그 주 발행을
  통째로 막지 않는다. 이미지 없는 글은 확인을 거치지 않는다.
- **`main.py`**: `--list`. 대기 중인 콘텐츠를 발행 순서대로 보여준다. 기존
  `preview.py`는 JSON 파일 큐만 읽고 브라우저를 열어서, 서버 콘솔에서는 다음에
  무엇이 나가는지 확인할 방법이 없었다.
- **`content_queue.py`**: 세 백엔드에 `pending_items(limit)`를 더했다. 발행 쪽이
  맨 앞 한 건만 보지 않고 앞쪽 몇 건 중 지금 낼 수 있는 것을 고를 수 있게 한다.
- **`devlog_generator.py`**: 자동 보충이 이미 카드뉴스로 나간 버전을 다시 글로
  만들지 않는다. 같은 변경이 텍스트와 카드로 두 번 나가는 것을 막는다.

---

## v7.3 — 카드뉴스 이미지 생성기 (빌딩인퍼블릭) (2026-09)

### 배경
`frontend/media/threads-posts/`의 카드뉴스(첫 영상 제작기 5장, 오늘의 디버깅 로그 5장)는
손으로 만든 PNG만 커밋돼 있어 원본도 만드는 방법도 남아 있지 않았다. 같은 톤으로 한 장
더 만들려면 처음부터 다시 디자인해야 했고, 그래서 주 3~4회 발행에 이미지를 붙일 수 없었다.

### 추가
- **`threads-auto/cardnews/template.html`**: 카드 한 장의 레이아웃. 기존 카드의 형태를
  그대로 옮겼다 — 4:5, 방안지 격자, 좌상단 모노 라벨 + 우상단 번호, 하단 SWIPE.
  카드 종류는 `hook`(표지) · `compare`(AS-IS 빨강 → ↓ → TO-BE 초록) · `body` · `outro`(마무리+질문).
- **`threads-auto/cardnews/render.py`**: 스펙 JSON을 받아 Chromium(Playwright)으로
  카드를 한 장씩 캡처한다(1080×1350 @2x). `public_urls()`는 캐러셀 발행에 넣을
  공개 URL을 만들어 준다. 버전이 어긋난 환경에서는 `CHROMIUM_PATH`로 실행 파일 지정.
- **`threads-auto/cardnews/publish.py`**: CHANGELOG 한 항목 → 카드 5장 + 본문 →
  발행 큐(캐러셀). 카드 문구는 `### 배경`(AS-IS)·`### 추가`(TO-BE)에서 뽑고,
  본문은 `devlog_generator.generate_devlog_post()`를 그대로 재사용한다
  (글 쓰는 규칙을 복제하지 않기 위해). 같은 버전 중복 발행은 `source_key`로 막는다.
- **`threads-auto/cardnews/README.md`**: 스펙 필드와 발행 연결 방법.
- **`threads-auto/cardnews/examples/2026-09-21-shorts-inventory.json`** + 결과 PNG 5장:
  이번 숏츠 소재 확충 작업(후보 10개 목표 → DART 확인에서 3개 탈락 → 7개)을
  그대로 카드뉴스로 만든 첫 사례.

### 범위
`devlog_generator.py`·`publisher.py`·`scheduler.py`는 건드리지 않았다. 새 파일에서
읽어 쓰기만 한다. 둘을 잇는 접점은 큐 아이템의 `image_urls` 한 필드뿐이다.

### 실행 위치 제약
렌더에 Chromium이 필요하고 배포 컨테이너 파일시스템은 재배포마다 초기화된다.
Meta는 **발행 시점에** image_url을 직접 가져가므로 그때 이미지가 배포돼 있어야 한다.
순서: 로컬에서 렌더 → PNG 커밋·푸시 → 배포 → 예정일에 발행.
큐를 Postgres로 두면 로컬 적재분을 배포된 스케줄러가 그대로 읽는다.
공개 URL은 `RAILWAY_PUBLIC_DOMAIN` → `THREADS_PUBLIC_BASE_URL` 순으로 만든다 —
발행 직전에 이미지를 확인하는 `publisher.images_ready()`(v7.4)와 같은 순서여야
한쪽이 만든 주소를 다른 쪽이 그대로 확인할 수 있다.

---

## v7.2 — Threads 토큰 DB 보관 → 60일 수동 재발급 제거 (2026-09)

### 배경
실제 운영에 붙여보니 토큰이 저장되지 않았다. 넣어둔 `ACCESS_TOKEN`이 이미 장기
토큰이라 단기→장기 교환이 `Session key invalid`로 거부됐고, 그러면 저장 없이 그
토큰을 그때그때 쓰기만 했다. 자동 갱신 경로를 못 타니 60일 뒤 발행이 멈추고,
사람이 직접 토큰을 재발급해 넣어야 했다. 저장 위치도 컨테이너 파일시스템이라
재배포하면 사라졌다.

### 추가
- **`token_manager.py`**: 토큰 저장소를 `TokenStore`로 분리하고 `FileTokenStore`와
  `PostgresTokenStore`를 뒀다. `build_token_store()`가 `DATABASE_URL` 유무를 보고
  고른다 — Railway에는 항상 있으므로 자동으로 DB에 저장된다.
- **`scripts/init.sql`**: `threads_token` 테이블(한 행, `id=1` 제약).

### 수정
- **`token_manager.py`**: seed 토큰을 장기 토큰으로 만드는 경로를 고쳤다. 교환이
  거부되면 이미 장기 토큰으로 보고 `refresh`를 시도한다. 성공하면 만료가 60일
  연장된 토큰과 만료시각을 받아 저장하므로, 이후로는 스스로 갱신한다.
  둘 다 실패하는 경우(갓 발급한 장기 토큰은 24시간 전까지 갱신 거부)에만 이번
  실행에 seed를 쓰고 저장하지 않으며, 다음 실행에서 다시 시도한다.
- **`publisher.py`**: `TOKEN_FILE`을 직접 넘기지 않고 저장소 선택을 위임한다.

### 운영 메모
`ACCESS_TOKEN`은 최초 한 번만 필요하다. 한 번 저장되면 만료 5일 전부터 자동으로
갱신되므로 사람이 다시 발급할 일이 없다.

---

## v7.1 — 요금제 3단계 개편 (2026-09)

### 배경
진입 문턱을 낮추기 위해 Free와 Pro 사이에 5,900원 플랜을 넣는다.
최상위 플랜(19,900원)은 내세운 혜택 — 카카오 알림·백테스트 무제한·API 접근 — 이
**구현되어 있지 않아** 팔 수 없는 상태였다. 파는 것만 남긴다.

### 변경
- 플랜: **Free ₩0 · 기본 ₩5,900 · Pro ₩9,900** 3단계. 최상위 플랜은 제거.
- 등급 경계: 스크리너 무제한은 **기본**부터, AI 정성 분석·투자위원회·주간 리포트는 **Pro**부터.
- 관심종목 한도: free 0 / 기본 10 / Pro 20. 무제한 등급이 사라져 `-1`(무제한) 분기도 제거.
- `TIER_RANK`는 `free < basic < pro`. **DB에 남아 있는 `premium`·`platinum` 행은
  `LEGACY_TIERS` 매핑으로 `pro`로 읽는다** — 마이그레이션 없이 기존 구독자가 권한을 잃지 않는다.
  오너 이메일(`settings.admin_email`)도 `pro`로 판정된다.
- 리포트 표기를 **주간 관심종목 리포트**로 통일. 실제 구현(`workers/weekly_report.py`)이
  매주 월요일 08:00 KST 발송이라 "월간"은 사실과 달랐다.
  (플랜 정의·요금제 카드·비교표·결제 완료 화면 4곳)
- 요금제 비교표에서 미구현 항목(카카오톡 알림·API 직접 접근) 행 삭제, 백테스트는 실제대로
  전 플랜 제공으로 표기(등급별 제한 로직이 코드 어디에도 없다).
- 관심종목 한도 초과 안내 문구가 없어진 Premium을 가리키던 문제 수정.

### AI 체험 횟수 — 무료 3회 · 기본 플랜 매주 3회
- `FREE_TRIAL_LIMIT = 3` — 무료 회원이 기능당 써볼 수 있는 횟수를 1회에서 3회로 늘린다.
- `BASIC_TRIAL_LIMIT = 3` — 기본 플랜(5,900원)은 **매주 월요일 00:00 KST에 3회로 초기화**된다.
  게이트 기준이 Pro라 기본 구독자도 체험 분기로 가는데, 평생 3회면 네 번째부터는 돈을 내고도
  AI를 못 쓴다. 판정 시 `used_at >= 이번 주 월요일`만 세는 것으로 해결했다(주간 리포트와 같은 요일).
  무료는 초기화 없이 계정당 3회 그대로다.
- `ai_trial_usage`는 **1행 = 1회**로 바뀌어 `UNIQUE(user_id, feature)` 제약을 제거하고
  조회용 인덱스를 추가했다. 판정은 존재 확인에서 `COUNT(*)` 비교로 교체.
- 403 안내 문구와 프론트 카피(요금제 카드·비교표·잠금 카드 4곳)를 3회로 맞췄다.
- 분석 결과 위에 **남은 체험 횟수**를 띄우고 버튼 라벨에도 실었다(`trial_remaining`).
  1회일 때는 티가 안 났지만 3회부터는 몇 번 남았는지가 실제 질문이 된다.

### 검수 반영 (디버깅·UX 에이전트)
- **캐시 조회가 체험을 깎던 문제 수정**: `/api/v2/committee/{ticker}`가 24시간 캐시를
  그대로 돌려줘도 의존성의 post-yield 블록이 사용 기록을 남겨, AI를 한 번도 안 부르고
  체험이 소진됐다. 엔드포인트가 `consume_trial = False`로 표시하면 차감하지 않는다.
- **동시 요청이 한도를 넘던 문제**: `UNIQUE` 제약을 뺀 뒤 `COUNT` 판정과 INSERT 사이가
  비어 있었다. INSERT를 한도 조건이 붙은 `INSERT … SELECT … WHERE (count) < :limit`으로 교체.
- 체험 1회 시절 제약이 남아 있는 DB를 위해 `init.sql`에
  `ALTER TABLE … DROP CONSTRAINT IF EXISTS` 한 줄 추가(멱등).
- **강제 재분석 403이 방금 본 분석을 지우던 문제**: `/run`은 체험 없이 Pro 전용이라
  체험 사용자는 반드시 403인데, 잠금 카드가 결과를 통째로 덮어썼다. 결과를 살려 두고
  안내만 아래에 붙인다.
- **주간 리포트를 실제로 Pro 전용으로 만들었다**: `weekly_report.py`의 수신자 쿼리에
  등급 조건이 없어 관심종목이 있는 기본 플랜 구독자도 받고 있었다. 요금제에서 Pro 혜택으로
  파는 이상 발송도 Pro(레거시 등급명 포함)와 오너로 제한한다.
- **기본 플랜도 AI 체험 3회를 쓴다**: 게이트 기준이 Pro라 기본 구독자도 체험 분기로
  떨어지는데 비교표는 `—`로 적어, 돈을 내면 체험이 사라지는 것처럼 보였다. 표기 정정.
- **스크리너 업그레이드 안내가 Pro를 팔던 문제**: 스크리너 무제한은 기본(5,900원)부터인데
  9,900원 Pro로 유도하고 있었다(안내 배너·슬라이더 툴팁·빈 결과 문구 3곳).
- 관심종목 안내에 남아 있던 "Premium 무제한" 문구와 도달 불가가 된 `-1` 분기 정리,
  좁은 화면(681~1071px)에서 카드 3장이 2+1로 깨지던 레이아웃 수정, 최상위 플랜에 붙어 있던
  "가장 인기" 배지 문구 교체, 백테스트를 무료 혜택으로 명시, 결제 실패 화면에 복귀 경로 추가.

## v7.0 — 구독 게이트 실제 적용 (2026-09)

### 배경
결제(토스페이먼츠)·플랜 정의·인증은 이미 있었지만 유료 게이트 함수
`require_subscription()`이 **정의만 되고 어떤 엔드포인트에도 붙어 있지 않아**
Free와 Pro가 쓸 수 있는 기능이 사실상 같았다. 구독의 값을 실제로 만드는 작업.

### 추가
- **`core/auth.py`**: `resolve_tier(user, db)` — 등급 판정 단일 진입점.
  비로그인·구독 없음·만료는 모두 `free`, 오너 이메일(`settings.admin_email`)은 항상 최상위 등급.
  `get_current_tier` Dependency 추가(비로그인 허용 + 등급별 결과 제한용).
  `require_subscription()`은 이 함수를 쓰도록 정리 — 기존에 빠져 있던 오너 예외가 함께 적용된다.

### 변경
- **`/api/screener`**: 무료·비로그인은 상위 `FREE_SCREENER_LIMIT`(10)개까지만 반환.
  Pro 이상은 기존대로 무제한. 쿼리 파라미터는 그대로이고 응답에 `tier`·`limited`·`free_limit`
  필드가 **추가**됐다(기존 필드 불변 — v1 계약 유지, 401/403 없이 결과만 줄어든다).
- **`/api/v2/company/{ticker}/qualitative`**, **`/api/v2/committee/{ticker}`**,
  **`/api/v2/committee/{ticker}/run`**: Pro 이상 필요(비로그인 401, 등급 미달 403).
  `payment.PLANS`의 `limits.ai_analysis: false`를 서버에서 처음으로 강제한다.
- **`frontend/index.html`**: AI 정성 분석·투자위원회 호출에 `Authorization` 헤더 전송,
  401/403이면 잠금 카드(로그인 또는 Pro 업그레이드 CTA)를 띄운다.
  기존 `localStorage` 기반 "무료 체험 1회" 게이트는 서버 게이트로 대체되어 제거
  (클라이언트 저장값이라 개발자도구로 우회 가능했다).
- **`frontend/screener.html`**: 토큰을 실어 보내고, 응답이 `limited`면 결과 아래
  업그레이드 안내 배너를 노출.
- **`frontend/dashboard.html`**: AI 정성 분석을 `authFetch`로 호출하고 403이면 잠금 카드.

### 검수 반영 (디버깅·UX 에이전트)
- **회귀 방지**: `dashboard.html`의 `/api/screener` 호출 5곳과 `index.html` 2곳이 토큰을 안 보내
  Pro 사용자도 10개로 잘리던 문제 수정(`authHeaders()` 추가).
- `limited` 오탐 수정 — 결과가 한도보다 적으면(필터를 좁힌 경우) 제한 배너를 띄우지 않는다.
- 비로그인 사용자는 "10~20초 소요" 스피너를 거치지 않고 즉시 잠금 카드를 본다.
  `dashboard.html`에서 비로그인이 로그인 페이지로 튕기던 동작도 잠금 카드로 교체.
- 스크리너 안내 배너를 결과 표 **위로** 이동. 무료 제한 중에는 "결과 개수" 슬라이더를
  잠그고 라벨을 `10개 (무료 제한)`으로 표시(안 먹는 필터처럼 보이던 문제).
- 토큰이 만료돼 조용히 free로 내려온 유료 구독자에게는 결제 유도 대신 재로그인 안내를 띄운다.
- 잠금 버튼 라벨을 `구독 후 다시 시도`로 바꿔 재시도 가능함을 알린다. 로그인 이동 시
  보던 종목으로 돌아오도록 `redirect`에 현재 경로를 인코딩해 싣는다.
- **`/api/v2/auth/me`**: 등급 계산을 `resolve_tier`로 교체 — 만료된 구독자가 PRO 배지를
  보면서 403을 받거나, 오너가 "무료 플랜" 배너를 보던 불일치 해소.
- **`watchlist._get_user_tier`**: 만료 검사가 없어 만료 구독자가 관심종목 권한을 유지하던
  문제 수정(`resolve_tier`로 위임).

### 무료 체험 (서버 구현)
- **`ai_trial_usage` 테이블 신설**(`scripts/init.sql`, 1행 = 체험 1회).
  기존 `localStorage` 체험 게이트는 개발자도구로 우회 가능했으므로 계정 단위로 서버가 센다.
  `main.py`의 `init_db()`가 기동 시 `init.sql`을 재실행하므로 배포하면 자동 생성된다.
- **`require_subscription_or_trial(feature)`**: Pro 이상은 그대로 통과, 무료 회원은
  기능당 `FREE_TRIAL_LIMIT`회 체험. 기록은 **엔드포인트가 정상 종료된 뒤**에 남기므로
  분석이 실패하면 체험 횟수가 깎이지 않는다. 비로그인은 401 — 횟수를 셀 수 없기 때문.
- 적용: `/api/v2/company/{ticker}/qualitative`, `/api/v2/committee/{ticker}` 각각 별도 카운트.
  강제 재분석 `/api/v2/committee/{ticker}/run`은 체험 없이 Pro 전용 유지.
- 프론트는 403 응답의 `detail`("무료 체험 3회를 모두 사용하셨습니다…")을 잠금 카드에
  그대로 노출하고, 비로그인에게는 "로그인하시면 3회 무료로 체험할 수 있습니다"로 안내한다.

### 남은 것
- 정기결제(빌링키) 미구현 — 30일 만료 후 자동 갱신되지 않는다.
- `/api/company/{ticker}`의 관련 종목 목록과 `/api/v2/committee/recent`는 게이트가 없어
  무료 사용자가 일부 정보를 우회 조회할 수 있다 — 막을지는 결정 필요.

---

## v6.9 — 숏츠 전망편 후보 재고 확충 (2026-09)

### 추가
- **`backend/app/api/v2_shorts_feed.py`**: `CANDIDATES`에 DART 검증 후보 6종목 추가
  (효성중공업 298040 · LS ELECTRIC 010120 · 비에이치아이 083650 · 파마리서치 214450 ·
  HD한국조선해양 009540 · 이수페타시스 007660). 기존 제룡전기 포함 **1종목 → 7종목**.
  모든 `facts[]`는 DART 사업보고서(11011, 연결 CFS) 실공시 확인분이며 `dart_verified=True`.
- **편입 기준 명문화**: 가장 최근 연도(2023→2024)에 매출·영업이익이 **둘 다 증가**한
  종목만 후보에 넣는다. "앞으로 좋아질 것"이 아니라 "이미 숫자가 가속 중"인 것만 다룬다.

### 제외 (DART 근거)
- **에스티팜(237690)**: 2024 매출 2,738억·영업이익 277억으로 2023(2,850억·335억) 대비 감소.
- **두산에너빌리티(034020)**: 2024 매출 16조2,331억·영업이익 1조176억으로
  2023(17조5,899억·1조4,673억) 대비 감소. 원전·SMR은 아직 실적이 아닌 시나리오 단계.
- **이수페타시스**는 후보로는 넣되, 2024 영업이익(1,019억)이 2022년(1,166억)보다
  아직 낮다는 사실을 `risk_note`에 명시했다. 회고편 "성공 사례"로는 쓰지 않는다.

### 배경
aiva 숏츠 파이프라인(`tenbagger_topic.py`)은 후보 목록을 소진하면
`ValueError: 미사용 텐배거 후보 없음`으로 멈춘다. 주 2~3편 발행 목표에서 후보가
1종목뿐이라 한 편 만들고 바로 고갈되는 상태였다. 회고편 쪽은 aiva의
`data/tenbagger_history.json`을 9 → 15종목으로 함께 확장했다(별도 저장소).

### 다음 차수 검증 대상
한화오션(042660) · 풍산(103140) — DART 대조 미완료로 이번 편성에서 제외.
---

---

## v6.8 — 스레드 큐 자동 보충 + AS-IS/TO-BE 빌드로그 (2026-09)

### 배경
v6.7로 발행은 자동이 됐지만 글 만드는 건 여전히 수동이었다. 큐가 비면 월·수·금
스케줄이 돌아도 아무것도 올라가지 않는다. 또 지금까지는 종목 콘텐츠만 있었는데,
만들고 있는 걸 공개해 반응을 보고 싶다는 요구가 있었다.

### 추가
- **`devlog_generator.py`** (신규): 개발 내용을 AS-IS → TO-BE 구조의 Threads
  게시물로 만든다. 글감은 `CHANGELOG.md` — 항목이 이미 `### 배경`(AS-IS)과
  `### 추가`/`### 변경`/`### 수정`(TO-BE)으로 나뉘어 있어 그대로 파싱해 쓴다.
  투자 콘텐츠와 페르소나가 달라 별도 모듈로 뒀다(종목 추천이 아니므로 투자 책임
  고지 없이, 반응을 유도하는 질문으로 끝낸다).
- **`devlog_generator.py --refill`**: 대기 건수가 `QUEUE_TARGET_PENDING`(기본 3)
  보다 적을 때만 그 차이만큼 채운다. 이미 충분하면 아무것도 하지 않는다.
- **`content_queue.py`**: 큐 아이템에 `source_key` 추가 + `has_source()`.
  같은 CHANGELOG 버전으로 두 번 적재하는 것을 막는다. 세 백엔드 모두 지원.
- **`scripts/init.sql`**: `threads_queue.source_key` 컬럼 + 유니크 인덱스.
- **`backend/app/main.py`**: 매주 일요일 21:00 KST `threads_refill` 잡 등록.
  발행일(월·수·금)보다 앞서 채워 `preview.py`로 걸러낼 시간을 남긴다.
  발행·보충이 같은 실행 경로를 쓰도록 `_run_threads_script()`로 공통화.

### 안전장치
- 글감은 최신 5개 항목까지만 본다(`MAX_BACKLOG`). 오래된 변경을 이제 와서
  "방금 고쳤다"로 내보내지 않기 위해서다.
- 모델에 파일명·함수명·환경변수명을 쓰지 말고 독자가 겪는 일로 옮겨 쓰도록,
  주어지지 않은 수치는 지어내지 말도록 지시한다.

---

## v6.7 — threads-auto 주 3~4회 자동 발행 (백엔드 스케줄러 합류) (2026-09)

### 배경
발행 파이프라인은 동작했지만 실제로 "자동"이 아니었다. `scheduler.py`가 요일 없이
매일 4회(07:30/12:30/18:30/21:00) 발행하도록 돼 있어 주 28회였고, threads-auto를
상주 실행해 줄 호스트가 없어 사람이 `python main.py`를 켜둬야만 돌았다.

### 추가
- **`scheduler.py`**: `POST_DAYS` 환경변수로 발행 요일 지정. 기본값을
  `mon,wed,fri` × `18:30` → **주 3회**로 변경(기존 매일 4회). 주 4회는 요일 추가.
- **`publisher.py`** (신규): `build_client()` / `publish_next()`를 `main.py`에서
  분리. 백엔드 스케줄러가 같은 발행 로직을 재사용한다.
- **`content_queue.py`**: `PostgresQueue` 추가. tenbagger 백엔드와 같은 DB의
  `threads_queue` 테이블을 쓴다(`CONTENT_QUEUE_BACKEND=postgres`). 컨테이너
  파일시스템이 재배포마다 초기화되는 Railway에서도 큐가 보존된다.
- **`scripts/init.sql`**: `threads_queue` 테이블 + 상태 인덱스.
- **`backend/app/main.py`**: APScheduler에 `threads_publish` 잡 등록 —
  월·수·금 18:30 KST에 `threads-auto/main.py --once` 실행. 새로 띄울 프로세스가
  없다. 요일·시각은 `THREADS_POST_DAYS` / `THREADS_POST_TIME`으로 조정.

### 수정
- **`main.py`**: 상주 실행 시 토큰이 갱신되지 않던 버그. 프로세스 시작 때
  `build_client()`를 한 번만 호출해, 60일 뒤 토큰이 만료되면 발행이 계속
  실패했다. 이제 발행 직전마다 클라이언트를 다시 만들어 `TokenManager`가
  refresh 할 기회를 갖는다.
- **`publisher.py`**: 큐가 비면 `warning`으로 남기고, 발행 후 남은 대기 건수를
  로그에 찍는다(큐 고갈을 미리 알 수 있게).

### 남은 작업
- 토큰(`.token.json`)도 컨테이너 파일시스템에 있어 재배포 시 사라진다. 현재는 매
  발행마다 `ACCESS_TOKEN`으로 재교환하므로 60일마다 수동 재발급이 필요하다.
  토큰을 DB에 보관하는 것은 후속 작업.

---

## v6.6 — threads-auto 캐러셀(이미지 여러 장) 발행 지원 (2026-08)

### 추가
- **`threads_api.py`**: `create_carousel_item()`/`create_carousel_container()`/
  `publish_carousel()` 추가. Meta Threads 캐러셀 발행(자식 이미지 컨테이너 → 부모
  CAROUSEL 컨테이너 → 발행) 3단계를 구현.
- **`content_queue.py`**: 큐 아이템 스키마에 `image_urls`(리스트) 필드 추가 —
  기존 단일 `image_url`과 공존, 있으면 캐러셀로 우선 발행.
- **`main.py`**: `--add "본문" --images url1,url2,...` 로 캐러셀 아이템을 큐에 바로
  추가 가능. 스케줄러(`publish_next`)는 `image_urls` 존재 시 자동으로 캐러셀 발행 경로를 탄다.
- `frontend/media/threads-posts/`: Threads 게시물용 이미지 정적 호스팅 폴더 신설.
  첫 사용처로 "첫 영상 제작기" 카드뉴스 5장(`2026-08-27-first-video-card-0{1..5}.png`) 추가.
  배포 후 `https://tenbagger-production.up.railway.app/media/threads-posts/...` 로 공개 접근 가능
  (Meta 서버가 image_url을 직접 fetch하므로 공개 URL 필수).

### 배경
카드뉴스 형태(여러 장 이미지 + 캡션)로 빌딩인퍼블릭 콘텐츠를 올리고 싶었는데
threads-auto는 단일 이미지/영상만 지원했다. 캐러셀을 추가해 이후에도 진행 상황을
이미지 여러 장으로 기록해 자동 발행 큐에 넣을 수 있게 했다.

## v6.5 — 첫 분석 영상 홈 연결 (2026-08)

### 추가
- `frontend/index.html`의 `VIDEOS`에 **첫 실제 YouTube Shorts** 등록:
  에코프로비엠(247540) 회고 분석 — "2019년의 에코프로비엠, 모두가 환호할 때 데이터는 식고 있었다" (0:57).
- aiva 파이프라인(shorts-feed → 대본 → B롤 → ElevenLabs TTS → 렌더링)으로 제작한 첫 결과물이
  홈 "최신 영상" 섹션에 노출된다. `VIDEOS`는 v6.0에서 가짜 데이터를 제거한 뒤 비어 있었다.

> 배지는 현재 스코어 등급이 아니라 `회고 분석`으로 표기한다. 과거 사례 해부 영상을
> 현재 등급처럼 보이게 하지 않기 위함(정직성).

## v6.4 — threads-auto ↔ shorts-feed 연결 (2026-07)

### 추가
- **`content_generator.py --ticker`**: 종목코드 하나로 `/api/v2/shorts-feed`
  (candidate → retrospective 순으로 탐색)에서 topic·facts를 자동으로 채워 게시물 생성.
  기존 수동 `--facts` 입력 방식은 그대로 유지(선택 사항).
- `facts_from_shorts_feed_item()`: shorts-feed의 `facts[]`·`narrative`·`target_scenario`를
  게시물 생성용 문자열로 변환. candidate(미확정 미래 시나리오)일 땐 단정 표현 금지 주의문 자동 추가.

### 배경
숏츠 영상(aiva)과 Threads 텍스트 포스트(threads-auto)가 지금까지 같은 "DART 검증
facts만 인용" 원칙을 쓰면서도 데이터 입력은 각자 따로(코드 하드코딩 / `--facts` 수동)였다.
`shorts-feed`를 공통 데이터 소스로 연결해 종목 하나 검증하면 영상·텍스트 콘텐츠가
같은 근거로 동시에 나올 수 있게 했다.

## v6.3 — threads-auto: 콘텐츠 생성기 + 프롬프트 팩 + 연결 점검 (2026-07)

### 추가
- **`threads-auto/content_generator.py`**: 텐배거 주제(topic)를 입력받아 OpenAI로
  한국어 Threads 게시물(후킹→재무 근거→CTA, 500자 이내, 매수/매도 단정 금지)을
  생성해 `content_queue`에 적재. DB에 직접 붙지 않는 느슨한 결합.
  CLI: `python content_generator.py "주제1" "주제2" --count N`.
- **`threads-auto/prompt_pack.md`**: Notion 콘텐츠 기획 프롬프트의 `[ ]`를 텐배거
  컨텍스트로 채우고 Threads(텍스트 우선)에 맞게 조정한 운영자용 프롬프트 팩.
- **`threads-auto/SETUP.md`**: Meta 앱 생성 → 토큰 발급 → 연결 점검 → 발행 검증까지
  단계별 가이드(각 단계 검증 포인트 포함).
- **`main.py --check`**: 발행 없이 토큰 유효성·계정(user_id)만 확인하는 읽기전용 점검.
- `requirements.txt`에 `openai>=1.30.0` 추가.

### 검증 완료 (2026-07-30)
- 실계정 `@yoonchangpark` (user_id 28320090220929486) 연결 및 **라이브 발행 1건 성공**.
- 과정에서 발견·수정: 토큰 교환 실패 시 잘못된 토큰을 캐시에 저장하던 결함,
  설정 누락 시 traceback 노출.

### 추가 (2026-07-30)
- **`preview.py`**: 발행 전 큐 내용을 Threads 게시물 형태 HTML로 미리보기.
  글자 수·숫자 개수(재무 근거)·책임 고지·해시태그를 점검해 표시.
- **`content_generator.py --facts`**: DART 확인 수치를 프롬프트에 주입.
  모델은 주어진 숫자만 인용하고 없는 수치는 지어내지 않는다. 수치 미제공 시엔
  '지표 해석·흔한 실수' 방향으로 유도해 허위 숫자 생성을 차단.
  일반론 문장("미래의 핵심입니다" 등) 금지 규칙을 시스템 프롬프트에 추가.

> 배경: 주제만 주고 생성했더니 숫자가 하나도 없는 일반론이 나왔다.
> "DART 재무데이터 기반"이라는 계정 포지셔닝과 어긋나므로, 실제 수치 주입을
> 기본 경로로 만들고 미리보기에서 자동 검출하도록 했다.

## v6.2 — 숏츠 피드 회고편 DART 팩트체크 완료 (2026-07)

### 변경
- `RETRO_NARRATIVES`(회고편 3종목) DART 실공시로 facts 채움, `dart_verified: True` 전환:
  - **알테오젠**: 매출 288억→1,029억(3.6배), 영업이익 적자→254억 흑자전환 (2022→2024)
  - **SK하이닉스**: 매출 32.8조→66.2조(2.0배), 영업이익 -7.7조→23.5조 흑자전환 (2023→2024)
  - **삼양식품**: 매출 9,090억→1조7,280억(1.9배), 영업이익 904억→3,446억(3.8배) (2022→2024)
- **포스코퓨처엠(003670) 회고편에서 제외**: 2022→2024 DART 확인 결과 영업이익이
  1,659억→359억→7.2억(사실상 소멸)로 붕괴, 2024년 순손실 전환(-2,313억).
  "산업전환→소재 과점→실적 폭발" 서사와 정반대(2차전지 캐즘) — 정직성 원칙에 따라 제외.
  실제 주가 급등은 에코프로·에코프로비엠과 같은 2022~2023년 "광풍" 랠리로 판단됨.

## v6.1 — 숏츠 피드 API: AIVA 연동 데이터 계약 (2026-07)

### 배경
tenbagger(발굴·검증)와 aiva_server(영상 생성)를 연결하는 첫 단계.
aiva의 `tenbagger_topic.py`가 이 API를 읽어 "거시→산업 독점→해자=숫자" 구조의
숏츠 대본을 생성한다.

### 추가
- **`GET /api/v2/shorts-feed`** (`v2_shorts_feed.py`): mode 파라미터로 2단계 콘텐츠 전환.
  - `mode=retrospective` (Phase 1): 과거 실측 승자 — backfill_results 수익률 상위에서
    추출 (우리 과거 등급이 아니라 **결과** 기준 — 정직성). 큐레이션된 탑다운 내러티브·
    B롤 키워드·DART 검증 facts 결합. `grade_then`(대부분 AVOID)이 그 자체로 스토리.
  - `mode=candidate` (Phase 2): 현재 탑다운 후보 (제룡전기 등) — 미래 시나리오.
- **정직성 계약**: 화면 자막은 `facts[]`(DART 검증분)만 허용, `approx_return_pct`는
  백테스트 근사치라 자막 인용 금지 명시. `fact_check_required` 플래그로 미검증 종목 표시.

---

## v6.0 — 홈 "예측 정확도" 정직화 → "텐배거 방정식" 사례 (2026-07)

### 배경
백테스트로 구 TENBAGGER 등급이 실제 텐배거와 역상관임이 확인됨(scoring_postmortem.md).
그런데 홈 트랙레코드 카드는 SK하이닉스를 "2016 TENBAGGER 8.8 선정"으로 표시 —
실제 백테스트(AVOID 3.48)와 정면 모순되는 조작된 예측값이었다.

### 변경
- **조작 제거**: `v2_track_record.py`의 하드코딩된 가짜 예측점수(_static grade/score) 삭제.
  −14%(표본 5) TENBAGGER 10년 통계 위젯도 제거.
- **탑다운 사례로 재구성**: 홈 섹션을 "🔭 텐배거는 이렇게 나온다 — 거시→산업 독점→실적 폭발"로 전환.
  한미반도체(AI/HBM 본더)·한화에어로스페이스(방산)·제룡전기(AI전력/변압기) 사례,
  **모든 재무 배수는 DART 사업보고서 실값** (매출·영업이익 배수·영업이익률).
- **정직성 명시**: "과거 예측 적중 주장 아님, 방법론 사례" 캐넛 노출.

---

## v5.0 — 홈 첫 화면 티저 최적화 (스레드 공유·가치투자자 타겟) (2026-06-25)

### 목표
스레드(Threads)에 링크를 공유해 가치투자자 반응을 먼저 보는 단계.
모바일(375px) 기준 스크롤 없이 피처드 카드(추천 종목 + 저평가 판정)까지 보이도록 최적화.

### 레이아웃 개선 (~160px 절감)
- **히어로 압축** (모바일): padding 40px→18px, h1 24px, 서브카피 숨김 (~60px 절감)
- **방법론 박스 이동**: 히어로↔카드 사이 → 카드 아래로 이동 (~100px 절감)
- **결과**: 피처드 카드 시작 318px → 160px, 539px 뷰포트에서 카드 전체 노출

### 신뢰 신호 추가
- **실시간 신뢰 뱃지**: `/api/screener/summary`로 "📊 KOSPI·KOSDAQ XX종목 분석 · 현재 TENBAGGER 등급 YY종목" 칩 표시
- **OG/Twitter 메타태그**: Threads·카카오톡 공유 시 링크 프리뷰 카드 활성화
- **PER/PBR 저평가 판정**: 피처드 카드에 저평가/적정/고평가 뱃지 + 근거 ("PER 8.2x · PBR 1.1x — 이익·순자산 대비 낮은 시장 평가")

### 히어로 카피
"시장은 삼전·하이닉스만 봅니다. 나머지가 기회입니다"

### 유튜브 썸네일 카드
- 피처드 카드 유튜브 슬롯: 가로 배너 → 16:9 썸네일 카드 (재생버튼 + 제목 + 조회수)
- `thumbnail` 필드로 실제 YouTube 이미지 주입 가능

### 수정 파일
- `frontend/index.html` (CSS 3곳, HTML 구조 1곳, JS 2곳)

---

## v4.9 — 홈 배당/투자 섹션 혼선 정리 (순서·라벨 차별화) (2026-06-25)

### 문제 (UX/PM 합동 검토)
- "💰 배당 계산기"(목표 역산)와 "🔥 실제로 투자했다면"(과거 적립식 사례)이 둘 다 '배당' 간판·'시뮬레이션' 명칭·동일 CTA 목적지(`dashboard.html#dividend`)를 써서 첫 방문자가 **중복으로 오인**.

### 수정 (구조 변경 없음, 프론트 카피·순서)
- **순서 교체**: 감정 후킹이 강한 "🔥 실제로 투자했다면"을 위로, "💰 배당 계산기"를 아래로 (증거 → 유틸 흐름)
- **역할 부제 추가**: 각 섹션 제목 아래 한 줄 설명 (과거 적립식 사례 / 목표 자본 역산)
- **CTA 라벨 분리**: "적립 투자 시뮬레이션 더 보기 →" / "목표 배당 시뮬레이터 열기 →"

---

## v4.8 — '오늘의 텐배거 후보' 카드에 종목 유튜브 자리 추가 (2026-06-25)

### 홈 (`index.html`)
- 피처드 카드 헤더(점수·등급 배지) 바로 아래에 **해당 종목 유튜브 슬롯** 추가
  - `VIDEOS[ticker]`에 영상이 있으면 빨간 유튜브 바(제목·길이·바로보기 ↗)로 표시, 카드 클릭과 분리(`stopPropagation`)되어 새 탭으로 열림
  - 영상이 없으면 "○○ 분석 영상 준비 중" 점선 플레이스홀더로 **자리만 예약** (레이아웃 흔들림 방지)

---

## v4.7 — 트랙레코드 상·하단 시간축 통일 (10년 보유 기준) (2026-06-25)

### 문제
- 홈 "예측 정확도" 위젯(상단)은 **2년 보유 백필**(+11%/0%/표본4), 그 아래 "2016→2026" 사례 카드(하단)는 **10년 보유 큐레이션**(+621%/+358%/…)으로 시간축이 달랐다.
- 상단 "검증 표본 4"가 우연히 하단 카드 4개와 같아 **같은 데이터처럼 오인**되고, "+50% 달성률 0%"가 +621% 텐배거 카드 바로 위에 놓여 **정면 모순**으로 보였다.

### 수정 — 상단을 10년 보유 기준으로 통일
- `get_backfill_summary(hold_years)` — 보유기간 필터 추가 (2년·10년 결과 혼입 방지), 응답에 `hold_years`·`meta.requested_hold_years` 노출 (`backfill.py`)
- `GET /api/v2/accuracy/backfill?hold_years=` 필터 파라미터 추가, `POST`의 `hold_years` 상한 6→10·기본 보유 10년·기본 base_years `2016`(하단 사례와 동일한 2016→2026 창) (`accuracy.py`)
- 홈/트랙레코드 위젯이 `?hold_years=10`만 조회하도록 변경, 범위 라벨 "시장 전수 · 10년 보유" 명시, 10년 집계 부재 시 "준비 중" 정직 안내 (2년 수치 오인 방지)

> ⚠️ 실제 10년 백필 데이터는 배포 백엔드에서 재실행 필요 (2016→2026 단일 창):
> `POST /api/v2/accuracy/backfill?base_years=2016&hold_years=10`

---

## v4.6 — 종목별 DCA 시뮬레이션 (홈 티저 + 대시보드 거치식/적립식) (2026-06-25)

### 홈 (`index.html`)
- "💰 배당 계산기" 다음에 **"🔥 실제로 투자했다면" DCA 티저 카드** 추가
  - 두산에너빌리티 고정 노출(추후 "오늘의 텐배거 후보" 연동 예정), 매월 50만원·10년 적립·배당 재투자 가정
  - 지금 평가자산 + 총 납입 + 수익률 + 평가자산/원금 라인 차트(Chart.js), "대시보드에서 자세히 보기 →" CTA
  - ⚠️ 현재 mock 데이터 — 실제로는 pykrx 종가 + DART 배당으로 배당 재투자 누적 계산 예정

### 대시보드 (`dashboard.html`)
- DCA 시뮬레이터를 **거치식(1,000만원) / 적립식(월 60만원) 2탭** 으로 확장
  - 거치식: 일시금 거치 후 연 복리 성장 / 적립식: 매년 원금 추가 + 누적 복리
- **단위 버그 수정**: 기존 적립식 계산이 `/10000`으로 값이 0에 수렴하던 문제 → 만원 단위 일관 처리

---

## v4.5 — 요소 발굴 엔진 v1 (2026-06-18)

### 요소 발굴 엔진 (`app/domain/factors/`, `/api/v2/factors`)
- **IC(Information Coefficient) 측정 엔진** (`ic_engine.py`): 스피어만 순위 상관으로 요소 예측력 수치화
- **Walk-forward 검증**: train(2018~2019) / test(2020) 분리 — 과적합 탐지 자동화 (train IC와 test IC 차이 >0.1 → overfit_flag)
- **기준선 IC** (`POST /api/v2/factors/ic/baseline`): v1 total_score의 IC 측정 → 이후 요소 개선 기준점
- **검색량 요소** (`search_volume.py`, `POST /api/v2/factors/ic/search-volume`): Naver DataLab 기준일 직전 3개월 검색 추세 → 0~10 점수 → IC 측정
- **IC 리더보드** (`GET /api/v2/factors/ic`): 요소별 train/test IC + overfit_flag 조회
- **모니터링 워크플로우** (`.github/workflows/backfill-completion-monitor.yml`): 30분마다 백필 완료 체크 → 완료 시 이슈 자동 생성

---

## v4.4 — 검증 정확도 백필 v1 (2026-06-14)

### 백필 엔진 (`app/domain/backfill.py`, `/api/v2/accuracy/backfill`)
- 점-인-타임 재구성: (종목 × 과거연도) 격자를 돌며 그 시점 재무로 등급 산출 → 실제 이후 수익률과 대조 → `backfill_results` 저장
- 등급별 집계: 중간값 수익률·적중률·표본수 (요소 발굴 엔진의 v1 기준선)
- **GET /api/v2/accuracy/backfill**: 집계 + 진행상황 / **POST**: 백그라운드 실행(연도·보유기간·종목수 파라미터)
- 룩어헤드 방지(시점 이전 재무만) + 정직성 한계 명시(상폐 제외 표본 = 낙관 편향 가능)
- trackrecord.html: 편향 없는 실시간 추적이 비면 백필 v1으로 보완 표시('백필 기준선 v1' 라벨 + 편향 경고)

---

## v4.3 — 백테스트 사례 유형 자동분류 + 트랙레코드 (2026-06-14)

### 백테스트 사례 유형 자동 판정 (`/api/backtest/{ticker}`)
- **`classify_case_type()` 신규**: 보유기간(base_year~end_year) 재무 추세를 DART에서 가져와 `success`/`frenzy`를 데이터로 자동 판정
  - 최종 연도 영업적자 OR 매출 정점대비 30%+ 하락 OR 영업이익 정점대비 70%+ 하락 → `frenzy`
  - 그 외 견조한 성장 → `success`
- 백테스트 응답에 `financial_trajectory`(연도별 매출·영업이익) + `case_analysis`(case_type·적자여부·하락률·근거) 추가
- 목적: 콘텐츠(쇼츠 대본) 생성 시 사람이 손으로 라벨링하던 success/frenzy 오분류를 구조적으로 제거 (예: 에코프로비엠 — 수동 success였으나 2024년 영업적자로 실제 frenzy)

### 트랙 레코드 공개 페이지 (`/api/v2/track-record`, `trackrecord.html`)
- 큐레이션 종목의 과거 예측 등급 vs 실제 수익률을 DART 공시 기반으로 투명 공개
- **생존자 편향 제거**: 큐레이션 승자 기반 적중률 집계를 폐기하고, 편향 없는 `accuracy_validator`(예측 시점 등급 전수 추적)를 '검증된 정확도'로 분리 표기. 큐레이션은 '주요 분석 사례(예시)'로 명확히 라벨
- 스크리너 CTA (시청자→서비스 유입 펀넬)

---

## v4.2 — ETL 외부 스케줄 트리거 (2026-06-14)

### GitHub Actions 일일 ETL (신규: `.github/workflows/daily-etl.yml`)
- **매일 02:00 KST(UTC 17:00) Railway ETL 엔드포인트 자동 호출** — GitHub 서버가 외부에서 발동하므로 Railway 컨테이너 재시작·로컬 PC 전원과 무관하게 100% 실행
- **workflow_dispatch**: Actions 탭에서 수동 즉시 트리거 가능
- 기존 in-process APScheduler(02:00 KST)와 동일 시각이나, v2_etl 가드가 중복 실행 차단 → 이중 안전장치
- 대상 주소는 repo Variable `TENBAGGER_API_BASE`로 덮어쓰기 가능 (기본값: 운영 주소)

---

## v4.1 — ETL 원격 트리거 + 실행 상태 가시화 (2026-06-11)

### ETL API (신규: `/api/v2/etl`)
- **POST /api/v2/etl/run**: ETL 백그라운드 즉시 실행 (market=ALL|KOSPI|KOSDAQ, skip_existing 기본 true). 실행 중이면 중복 거부
- **GET /api/v2/etl/status**: 실행 중 여부·시작/종료 시각·트리거 종류(manual/schedule)·에러·다음 스케줄 시각 조회
- **02:00 KST 일일 스케줄 잡 개선**: subprocess 방식 → v2_etl 가드 러너로 교체. 수동/스케줄 실행이 같은 가드를 공유해 중복 실행 방지 + status로 실행 기록 확인 가능

---

## v4.0 — 인증 강화 + UX 개선 + 어드바이저 고도화 (2026-05-10)

### 인증 시스템 개선
- **JWT TTL 연장**: 60분 → 8시간 (`ACCESS_TOKEN_EXPIRE_MINUTES=480`)
- **자동 토큰 갱신**: `POST /api/v2/auth/refresh` 엔드포인트 신규 추가
- **authFetch() 래퍼**: 401 응답 시 refresh_token으로 자동 재발급 후 재요청
- **카카오 닉네임**: 로그인마다 DB 갱신 (기존: 최초 1회만)

### 관심종목 & 검색 수정
- **오너 권한 bypass**: `admin_email` 설정으로 관심종목 Premium 제한 없이 사용
- **검색 fallback 체인**: `companies` 테이블 → `scores` 테이블 → pykrx (기존: companies → pykrx)
- **관심종목 카드 강화**: 5개 서브점수 미니 바 + PER·PBR·배당수익률 태그 추가
- **watchlist API**: 서브점수(cashflow/dividend/consistency) + 밸류에이션 필드 추가

### 포트폴리오 시뮬레이터
- **관심종목 시뮬레이션**: `tickers=` 파라미터로 관심종목 직접 시뮬레이션 지원
- **UI**: 관심종목 탭에 "📊 시뮬레이션" 원클릭 버튼 추가
- **pfGrade select**: "⭐ 내 관심종목" 옵션 추가

### 대시보드 UI
- **헤더**: 로그인/로그아웃 버튼 + 사용자 이름 표시
- **로고**: `<a>` 태그로 변경 → 클릭 시 `index.html` 이동
- **모바일 반응형** (`@media max-width:768px`):
  - 헤더 패딩 축소, 탭버튼 크기 조정
  - 2열 그리드(차트·시나리오·SWOT·AI분석) → 1열 전환
  - 섹션 헤더 세로 배치

### 어드바이저 (advisor.py) 고도화
- **GPT 모델**: `gpt-4o-mini` → `gpt-4o` (실패 시 mini 자동 폴백)
- **프롬프트 데이터**: 5개 서브점수 + PER·PBR·배당수익률·시총 + EPS CAGR + FCF마진 전달
- **시장 온도 판단**: TENBAGGER 비율 기반 과열/적정/저평가 자동 분류
- **리포트 구조**: 5개 섹션 (시장온도·신규스포트라이트·Top3심층·신뢰도·행동제안)
- **`_fmt_candidate_row()`**: 후보 종목 포맷 헬퍼 함수 추출

### ETL 수정
- **`etl_run_state` 자동 생성**: 최초 실행 시 테이블 없으면 `CREATE TABLE IF NOT EXISTS` 자동 실행

### 정확도 검증
- **`accuracy_validator.py`** 신규 작성: TENBAGGER/COMPOUNDER 예측 실제 수익률 주간 검증
- **crontab**: 매주 일요일 오전 7시 정확도 검증 자동 실행 추가

### API (신규)
| 엔드포인트 | 설명 |
|-----------|------|
| POST /api/v2/auth/refresh | refresh_token → 새 access_token 발급 |

---

## v3.0 — MCP 연동 + 아티팩트 대시보드 (2026-05-05)

### 핵심 변경
- **Cowork 라이브 아티팩트**: opendart MCP + NaverSearch MCP 직접 호출
  - 탭1: KOSPI/KOSDAQ 신규 공시 실시간 모니터 (최근 5일, 필터: 전체/시장/유형)
  - 탭2: 종목명 입력 → DART 재무지표 4종 자동 수집 → 텐배거 점수 실시간 계산
  - 탭3: 네이버 뉴스 실시간 검색

- **백엔드 ETL 이중 전략**:
  - 1순위: `DART fnlttCmpnyIndx.json` (전처리된 재무지표 직접 사용 → 빠름)
  - 2순위: 원시 재무제표 파싱 (fallback)

- **새 함수 추가**:
  - `dart_client.get_financial_index()` — DART 재무지표 API 직접 호출
  - `dart_client.get_all_financial_indices()` — 4개 카테고리 병렬 수집
  - `dart_client.parse_idx()` — 지표 리스트 키워드 검색
  - `scoring.calculate_score_from_indices()` — 전처리된 지표로 점수 계산

### 아키텍처 변화
```
Before: Browser → FastAPI → DART HTTP 클라이언트 (원시 재무제표 파싱)
After:  Cowork Artifact → opendart MCP (전처리 지표) + NaverSearch MCP
        ETL → DART fnlttCmpnyIndx (우선) → 원시 재무제표 (fallback)
```

---

## v1.0 — 정량적 분석 시스템 (완성)

### 핵심 기능
- **DART 재무 데이터 수집**: 8년치 매출/영업이익/순이익/자산/부채/FCF 자동 수집
- **텐배거 스코어링 엔진**: 성장성(30%) + 안정성(20%) + 현금흐름(20%) + 배당(15%) + 일관성(15%)
- **4단계 등급**: TENBAGGER / COMPOUNDER / WATCHLIST / AVOID
- **종목 검색**: 종목명/코드 자동완성, 분석 이력 저장 (localStorage)
- **전체 시장 스크리너**: KOSPI/KOSDAQ 전체 종목 필터링 + 정렬
- **5년 시나리오 시뮬레이터**: 주가 CAGR × 수익 시나리오 (낙관/기본/보수) 계산
- **역사적 백테스트**: 특정 연도 기준 매수 → N년 보유 수익률 검증

### API 엔드포인트 (prefix: /api)
| 엔드포인트 | 설명 |
|-----------|------|
| GET /api/company/{ticker} | 종목 분석 + 스코어 |
| GET /api/company/{ticker}/simulate | 5년 시뮬레이터 |
| GET /api/search?q= | 종목명 검색 |
| GET /api/screener | 전체 시장 스크리너 |
| GET /api/backtest/{ticker} | 역사적 백테스트 |

### 인프라
- FastAPI + PostgreSQL + Docker Compose
- FinanceDataReader: KOSPI/KOSDAQ 종목 목록
- pykrx: 주가/PER/PBR 데이터
- ETL 워커: `docker exec -it tenbagger_api python -m app.workers.etl`

---

## v2.0 — AI 정성적 분석 (개발 중)

### 핵심 기능 (신규)
- **Claude AI 정성 분석**: DART 기업정보 + 재무 트렌드 → AI가 자동 분석
  - 사업모델 요약 및 수익구조
  - 경쟁우위(경제적 해자) 분석
  - SWOT 분석 (강점/약점/기회/위협)
  - 향후 5년 CAGR 추산 근거 (산업성장률 + 기업경쟁력 + 리스크)
  - 미래 사업 전망 및 핵심 관전포인트
  - AI 투자의견 (BUY/HOLD/AVOID)
- **주요주주 분석**: DART majorstock API 연동
- **최근 공시 목록**: 사업보고서 등 최근 5건 표시

### API 엔드포인트 (prefix: /api/v2)
| 엔드포인트 | 설명 |
|-----------|------|
| GET /api/v2/company/{ticker}/qualitative | AI 정성 분석 (신규) |

### 설정 필요
```
# .env 파일에 추가
ANTHROPIC_API_KEY=sk-ant-...
```

### 향후 계획 (v2.x)
- [ ] 이익수익률 (Earnings Yield) 지표 추가
- [ ] 자사주 제외 시가총액 보정
- [ ] 20년 배당 복리 시뮬레이터
- [ ] 배당분리과세 필터
- [ ] 포트폴리오 트래킹
