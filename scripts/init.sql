-- init.sql
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 기업 기본 정보
CREATE TABLE IF NOT EXISTS companies (
    id              SERIAL PRIMARY KEY,
    ticker          VARCHAR(10) UNIQUE NOT NULL,
    name            VARCHAR(100),
    market          VARCHAR(20),
    dart_code       VARCHAR(20),
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- 연간 재무 데이터
CREATE TABLE IF NOT EXISTS financials_annual (
    id                  SERIAL PRIMARY KEY,
    company_id          INTEGER REFERENCES companies(id) ON DELETE CASCADE,
    year                INTEGER NOT NULL,
    revenue             BIGINT,
    operating_profit    BIGINT,
    net_income          BIGINT,
    total_assets        BIGINT,
    total_equity        BIGINT,
    total_debt          BIGINT,
    cash                BIGINT,
    current_assets      BIGINT,
    current_liab        BIGINT,
    cfo                 BIGINT,
    capex               BIGINT,
    fcf                 BIGINT,
    eps                 BIGINT,
    dps                 BIGINT,
    payout_ratio        FLOAT,
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (company_id, year)
);

-- 스코어링 결과 캐시
CREATE TABLE IF NOT EXISTS scores (
    id                  SERIAL PRIMARY KEY,
    company_id          INTEGER REFERENCES companies(id) ON DELETE CASCADE,
    ticker              VARCHAR(10) NOT NULL,
    name                VARCHAR(100),
    market              VARCHAR(20),
    total_score         FLOAT,
    grade               VARCHAR(20),
    growth_score        FLOAT,
    stability_score     FLOAT,
    cashflow_score      FLOAT,
    dividend_score      FLOAT,
    consistency_score   FLOAT,
    revenue_cagr_5y     FLOAT,
    eps_cagr_5y         FLOAT,
    avg_roe_5y          FLOAT,
    avg_operating_margin FLOAT,
    avg_fcf_margin      FLOAT,
    debt_ratio          FLOAT,
    current_ratio       FLOAT,
    avg_payout_ratio    FLOAT,
    dividend_yield      FLOAT,
    per                 FLOAT,
    pbr                 FLOAT,
    close               BIGINT,
    market_cap          BIGINT,
    analyzed_at         TIMESTAMPTZ DEFAULT NOW()
);

-- 스코어 조회 인덱스
CREATE INDEX IF NOT EXISTS idx_scores_ticker    ON scores(ticker);
CREATE INDEX IF NOT EXISTS idx_scores_grade     ON scores(grade);
CREATE INDEX IF NOT EXISTS idx_scores_total     ON scores(total_score DESC);
CREATE INDEX IF NOT EXISTS idx_scores_analyzed  ON scores(analyzed_at DESC);
CREATE INDEX IF NOT EXISTS idx_companies_ticker ON companies(ticker);

-- =============================================
-- Phase 1: 인증 & 구독 스키마 (v2.0 추가)
-- =============================================

-- 사용자 테이블
CREATE TABLE IF NOT EXISTS users (
    id              SERIAL PRIMARY KEY,
    email           VARCHAR(255) UNIQUE NOT NULL,
    name            VARCHAR(100),
    password_hash   VARCHAR(255),       -- 이메일 로그인용 (카카오 로그인은 NULL 가능)
    kakao_id        VARCHAR(100) UNIQUE,
    created_at      TIMESTAMP DEFAULT NOW(),
    last_login      TIMESTAMP
);

-- 구독 테이블
CREATE TABLE IF NOT EXISTS subscriptions (
    id          SERIAL PRIMARY KEY,
    user_id     INTEGER REFERENCES users(id) ON DELETE CASCADE,
    tier        VARCHAR(20) NOT NULL DEFAULT 'free',    -- free, basic, pro (구 premium/platinum은 pro로 읽는다)
    status      VARCHAR(20) NOT NULL DEFAULT 'active',  -- active, expired, cancelled
    started_at  TIMESTAMP DEFAULT NOW(),
    expires_at  TIMESTAMP,
    payment_key VARCHAR(255)
);

-- 관심종목 테이블 (구독자용)
CREATE TABLE IF NOT EXISTS watchlist (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER REFERENCES users(id) ON DELETE CASCADE,
    ticker          VARCHAR(10) NOT NULL,
    name            VARCHAR(100),
    added_at        TIMESTAMP DEFAULT NOW(),
    alert_enabled   BOOLEAN DEFAULT TRUE,
    UNIQUE(user_id, ticker)
);

-- 결제 내역 테이블
CREATE TABLE IF NOT EXISTS payments (
    id          SERIAL PRIMARY KEY,
    user_id     INTEGER REFERENCES users(id) ON DELETE CASCADE,
    order_id    VARCHAR(100) UNIQUE NOT NULL,
    payment_key VARCHAR(255),
    amount      INTEGER NOT NULL,
    tier        VARCHAR(20) NOT NULL,
    status      VARCHAR(20) NOT NULL DEFAULT 'done',
    paid_at     TIMESTAMP DEFAULT NOW()
);

-- AI 기능 무료 체험 사용 기록 (무료 회원은 기능당 3회, 1행 = 1회)
CREATE TABLE IF NOT EXISTS ai_trial_usage (
    id       SERIAL PRIMARY KEY,
    user_id  INTEGER REFERENCES users(id) ON DELETE CASCADE,
    feature  VARCHAR(40) NOT NULL,
    used_at  TIMESTAMP DEFAULT NOW()
);
-- 체험 1회 시절의 제약이 남아 있으면 2회차 INSERT가 막힌다
ALTER TABLE ai_trial_usage DROP CONSTRAINT IF EXISTS ai_trial_usage_user_id_feature_key;
CREATE INDEX IF NOT EXISTS idx_ai_trial_usage_user_feature
    ON ai_trial_usage(user_id, feature);

-- 카카오 챗봇 채널 구독자 (Push 알림 대상)
CREATE TABLE IF NOT EXISTS kakao_bot_subscribers (
    id              SERIAL PRIMARY KEY,
    bot_user_key    VARCHAR(255) UNIQUE NOT NULL,  -- userRequest.user.id
    first_seen      TIMESTAMP DEFAULT NOW(),
    last_seen       TIMESTAMP DEFAULT NOW(),
    push_enabled    BOOLEAN DEFAULT TRUE
);
CREATE INDEX IF NOT EXISTS idx_kakao_sub_key ON kakao_bot_subscribers(bot_user_key);

-- 인증 관련 인덱스
CREATE INDEX IF NOT EXISTS idx_users_email          ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_kakao_id       ON users(kakao_id);
CREATE INDEX IF NOT EXISTS idx_subscriptions_user   ON subscriptions(user_id);
CREATE INDEX IF NOT EXISTS idx_watchlist_user       ON watchlist(user_id);
CREATE INDEX IF NOT EXISTS idx_watchlist_ticker     ON watchlist(ticker);
CREATE INDEX IF NOT EXISTS idx_payments_user        ON payments(user_id);

-- =============================================
-- Phase 2: 구독 가치 강화 스키마 (v2.1 추가)
-- =============================================

-- ETL 실행 상태 (재배포 후 이어받기용)
CREATE TABLE IF NOT EXISTS etl_run_state (
    id          SERIAL PRIMARY KEY,
    run_date    DATE UNIQUE NOT NULL,
    status      VARCHAR(20) DEFAULT 'running',  -- running | done | failed
    last_ticker VARCHAR(10),
    processed   INTEGER DEFAULT 0,
    total       INTEGER DEFAULT 0,
    started_at  TIMESTAMPTZ DEFAULT NOW(),
    finished_at TIMESTAMPTZ
);

-- 등급 이력 스냅샷 (가상 포트폴리오 시뮬레이터 기반 데이터)
-- ETL 실행마다 당일 1건씩 누적 → 날짜별 TENBAGGER 등급 이력 추적
CREATE TABLE IF NOT EXISTS score_history (
    id            SERIAL PRIMARY KEY,
    ticker        VARCHAR(10) NOT NULL,
    name          VARCHAR(100),
    market        VARCHAR(20),
    grade         VARCHAR(20) NOT NULL,
    total_score   FLOAT,
    growth_score  FLOAT,
    close_price   BIGINT,         -- ETL 실행 당일 종가 (매수 기준가)
    snapshot_date DATE NOT NULL DEFAULT CURRENT_DATE,
    created_at    TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(ticker, snapshot_date)
);
CREATE INDEX IF NOT EXISTS idx_score_history_grade  ON score_history(grade, snapshot_date DESC);
CREATE INDEX IF NOT EXISTS idx_score_history_ticker ON score_history(ticker, snapshot_date DESC);
CREATE INDEX IF NOT EXISTS idx_score_history_date   ON score_history(snapshot_date DESC);

-- 주가 일간 캐시 (pykrx 반복 호출 방지 — 차트·스파크라인·포트폴리오 공유)
CREATE TABLE IF NOT EXISTS price_daily_cache (
    id          SERIAL PRIMARY KEY,
    ticker      VARCHAR(10) NOT NULL,
    trade_date  DATE NOT NULL,
    open_price  INTEGER,
    close_price INTEGER,
    high_price  INTEGER,
    low_price   INTEGER,
    volume      BIGINT,
    created_at  TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(ticker, trade_date)
);
CREATE INDEX IF NOT EXISTS idx_price_cache ON price_daily_cache(ticker, trade_date DESC);

-- 가상 포트폴리오 설정 (사용자별 저장)
CREATE TABLE IF NOT EXISTS virtual_portfolios (
    id             SERIAL PRIMARY KEY,
    user_id        INTEGER REFERENCES users(id) ON DELETE CASCADE,
    name           VARCHAR(100) DEFAULT '내 포트폴리오',
    invest_amount  BIGINT DEFAULT 100000000,     -- 투자 원금 (원)
    grade_filter   TEXT DEFAULT 'TENBAGGER',     -- 쉼표 구분 복수 가능
    weight_method  VARCHAR(20) DEFAULT 'equal',  -- equal | score_weighted
    start_date     DATE NOT NULL,
    created_at     TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_virtual_portfolio_user ON virtual_portfolios(user_id);

-- =============================================
-- Phase 5: 뉴스 감성 분석 스키마 (v2.2 추가)
-- =============================================

-- 수집된 뉴스 기사 (article_hash로 중복 방지 → Delta 업데이트)
CREATE TABLE IF NOT EXISTS news_articles (
    id              SERIAL PRIMARY KEY,
    ticker          VARCHAR(10),          -- NULL이면 업종 뉴스
    sector          VARCHAR(50),          -- 업종 뉴스일 때 사용
    article_hash    VARCHAR(64) UNIQUE NOT NULL,  -- SHA256(url or title)
    title           TEXT NOT NULL,
    url             TEXT,
    published_at    TIMESTAMPTZ,
    source          VARCHAR(100),
    sentiment_score FLOAT,               -- -1.0 ~ +1.0
    sentiment_label VARCHAR(20),         -- positive | neutral | negative
    key_topics      TEXT[],              -- GPT 추출 키워드 (배열)
    analyzed_at     TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_news_ticker   ON news_articles(ticker, published_at DESC);
CREATE INDEX IF NOT EXISTS idx_news_sector   ON news_articles(sector, published_at DESC);
CREATE INDEX IF NOT EXISTS idx_news_hash     ON news_articles(article_hash);
CREATE INDEX IF NOT EXISTS idx_news_analyzed ON news_articles(analyzed_at DESC);

-- 종목별 일간 뉴스 감성 집계 (API 응답용)
CREATE TABLE IF NOT EXISTS news_sentiment (
    id              SERIAL PRIMARY KEY,
    ticker          VARCHAR(10) NOT NULL,
    name            VARCHAR(100),
    sentiment_date  DATE NOT NULL DEFAULT CURRENT_DATE,
    avg_score       FLOAT,               -- 평균 감성 점수 (-1~+1)
    signal          VARCHAR(20),         -- BUY_SIGNAL | SELL_SIGNAL | CAUTION | NEUTRAL
    article_count   INTEGER DEFAULT 0,
    positive_count  INTEGER DEFAULT 0,
    negative_count  INTEGER DEFAULT 0,
    neutral_count   INTEGER DEFAULT 0,
    key_topics      TEXT[],              -- 주요 키워드 Top5
    summary         TEXT,               -- GPT 요약 (1~2문장)
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(ticker, sentiment_date)
);
CREATE INDEX IF NOT EXISTS idx_sentiment_ticker ON news_sentiment(ticker, sentiment_date DESC);
CREATE INDEX IF NOT EXISTS idx_sentiment_signal ON news_sentiment(signal, sentiment_date DESC);
CREATE INDEX IF NOT EXISTS idx_sentiment_date   ON news_sentiment(sentiment_date DESC);

-- 업종별 일간 뉴스 감성 집계
CREATE TABLE IF NOT EXISTS sector_sentiment (
    id              SERIAL PRIMARY KEY,
    sector          VARCHAR(50) NOT NULL,
    sentiment_date  DATE NOT NULL DEFAULT CURRENT_DATE,
    avg_score       FLOAT,
    signal          VARCHAR(20),
    article_count   INTEGER DEFAULT 0,
    positive_count  INTEGER DEFAULT 0,
    negative_count  INTEGER DEFAULT 0,
    key_topics      TEXT[],
    summary         TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(sector, sentiment_date)
);
CREATE INDEX IF NOT EXISTS idx_sector_sentiment      ON sector_sentiment(sector, sentiment_date DESC);
CREATE INDEX IF NOT EXISTS idx_sector_sentiment_date ON sector_sentiment(sentiment_date DESC);

-- ─────────────────────────────────────────────────────────────────────
-- Phase 6: AI 투자위원회 캐시 (한 종목당 24시간 동일 결과 재사용)
-- ─────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS committee_cache (
    id              SERIAL PRIMARY KEY,
    ticker          VARCHAR(10) NOT NULL,
    name            VARCHAR(100),
    decision        VARCHAR(20),
    confidence      FLOAT,
    consensus_score FLOAT,
    result_json     JSONB NOT NULL,
    analyzed_at     TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(ticker, analyzed_at)
);
CREATE INDEX IF NOT EXISTS idx_committee_ticker ON committee_cache(ticker, analyzed_at DESC);
CREATE INDEX IF NOT EXISTS idx_committee_decision ON committee_cache(decision, analyzed_at DESC);

-- 비밀번호 재설정 토큰 컬럼 (users 테이블에 없으면 추가)
ALTER TABLE users ADD COLUMN IF NOT EXISTS reset_token VARCHAR(64);
ALTER TABLE users ADD COLUMN IF NOT EXISTS reset_token_expires_at TIMESTAMP;

-- 포트폴리오 트래킹: 매수가/매수일 컬럼 (watchlist 테이블에 없으면 추가)
ALTER TABLE watchlist ADD COLUMN IF NOT EXISTS entry_price NUMERIC(12,2);
ALTER TABLE watchlist ADD COLUMN IF NOT EXISTS entry_date DATE;

-- 매수 알림: 목표가 컬럼 (watchlist 테이블에 없으면 추가)
ALTER TABLE watchlist ADD COLUMN IF NOT EXISTS target_price NUMERIC(12,2);
ALTER TABLE watchlist ADD COLUMN IF NOT EXISTS alert_enabled BOOLEAN DEFAULT FALSE;
ALTER TABLE watchlist ADD COLUMN IF NOT EXISTS alert_sent_at TIMESTAMPTZ;

CREATE TABLE IF NOT EXISTS quarter_compare_cache (
    ticker          VARCHAR(10) PRIMARY KEY,
    corp_name       VARCHAR(100),
    prev_label      VARCHAR(60),
    curr_label      VARCHAR(60),
    prev_indices    JSONB,
    curr_indices    JSONB,
    analysis_md     TEXT,
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_qcc_updated ON quarter_compare_cache(updated_at DESC);

-- 실제 보유 종목 (내 종목)
CREATE TABLE IF NOT EXISTS user_holdings (
    id          SERIAL PRIMARY KEY,
    user_id     INTEGER REFERENCES users(id) ON DELETE CASCADE,
    ticker      VARCHAR(10) NOT NULL,
    name        VARCHAR(100),
    quantity    INTEGER NOT NULL DEFAULT 0,
    avg_price   NUMERIC(12,2),
    added_at    TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (user_id, ticker)
);
CREATE INDEX IF NOT EXISTS idx_user_holdings_user ON user_holdings(user_id);

-- Threads 자동 발행 큐 (threads-auto). 컨테이너 재배포와 무관하게 큐를 보존한다.
CREATE TABLE IF NOT EXISTS threads_queue (
    id           SERIAL PRIMARY KEY,
    text         TEXT NOT NULL,
    image_url    TEXT,
    image_urls   JSONB,
    video_url    TEXT,
    status       VARCHAR(20) NOT NULL DEFAULT 'pending',
    media_id     TEXT,
    error        TEXT,
    created_at   TIMESTAMPTZ DEFAULT NOW(),
    published_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_threads_queue_status ON threads_queue(status, created_at);

-- Threads 큐 자동 보충: 같은 출처(예: CHANGELOG 버전)로 두 번 적재하는 것을 막는다
ALTER TABLE threads_queue ADD COLUMN IF NOT EXISTS source_key TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS idx_threads_queue_source ON threads_queue(source_key);

-- Threads 장기 토큰 보관(한 행). 컨테이너 재배포와 무관하게 갱신된 토큰을 보존해,
-- 60일마다 사람이 재발급하지 않아도 스스로 갱신되게 한다.
CREATE TABLE IF NOT EXISTS threads_token (
    id           SMALLINT PRIMARY KEY DEFAULT 1,
    access_token TEXT NOT NULL,
    expires_at   BIGINT NOT NULL,
    updated_at   TIMESTAMPTZ DEFAULT NOW(),
    CONSTRAINT threads_token_single_row CHECK (id = 1)
);

-- ── 제품 흐름 v2 (찾는다 → 확인한다 → 그려 본다) ─────────────────────────────
-- 원본은 저장소의 content/product/*.json. 기동 시 domain/product_seed.py가 이 테이블로 옮긴다.
-- 테마: 시대 흐름 내러티브 + 버핏·멍거 4필터. 오너(또는 오너 위임 AI)가 승인한다.
CREATE TABLE IF NOT EXISTS product_themes (
    id           VARCHAR(40) PRIMARY KEY,
    name         VARCHAR(100) NOT NULL,
    line         TEXT NOT NULL,
    competence   TEXT NOT NULL,
    money        TEXT NOT NULL,
    invert       TEXT NOT NULL,
    safety       TEXT NOT NULL,
    sources      JSONB NOT NULL DEFAULT '[]',
    status       VARCHAR(20) NOT NULL DEFAULT 'draft',
    approved_by  VARCHAR(40),
    approved_at  DATE,
    updated_at   TIMESTAMPTZ DEFAULT NOW()
);

-- 테마별 후보와 제외 종목. 5고리 단계(1~5) 순으로 보여 준다.
CREATE TABLE IF NOT EXISTS product_theme_candidates (
    theme_id        VARCHAR(40) NOT NULL REFERENCES product_themes(id) ON DELETE CASCADE,
    ticker          VARCHAR(10) NOT NULL,
    name            VARCHAR(100) NOT NULL,
    stage           SMALLINT,
    survival_pass   BOOLEAN,
    excluded_reason TEXT,
    PRIMARY KEY (theme_id, ticker)
);

-- 5고리 근거. 출처 링크가 없는 주장은 '미확인'으로 둔다.
CREATE TABLE IF NOT EXISTS product_link_evidence (
    id          SERIAL PRIMARY KEY,
    ticker      VARCHAR(10) NOT NULL,
    link        SMALLINT NOT NULL CHECK (link BETWEEN 1 AND 5),
    status      VARCHAR(10) NOT NULL,
    claim       TEXT NOT NULL,
    source_url  TEXT,
    source_type VARCHAR(20),
    checked_at  DATE,
    UNIQUE (ticker, link, claim)
);
CREATE INDEX IF NOT EXISTS idx_product_link_evidence_ticker ON product_link_evidence(ticker, link);

-- 승인 스냅샷(검증 일지). 한 번 쓰면 고치지 않는다. 바뀌면 새 버전 행으로만 쌓는다.
CREATE TABLE IF NOT EXISTS product_snapshots (
    id           VARCHAR(20) PRIMARY KEY,
    ticker       VARCHAR(10) NOT NULL,
    name         VARCHAR(100) NOT NULL,
    theme_id     VARCHAR(40),
    version      SMALLINT NOT NULL DEFAULT 1,
    approved_by  VARCHAR(40) NOT NULL,
    approved_at  DATE NOT NULL,
    price_at     INTEGER,
    notion_url   TEXT,
    payload      JSONB NOT NULL,
    content_hash CHAR(64) NOT NULL,
    created_at   TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (ticker, version)
);

CREATE OR REPLACE FUNCTION product_snapshots_immutable() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'product_snapshots rows are immutable; add a new version instead';
END;
$$ LANGUAGE plpgsql;
DROP TRIGGER IF EXISTS trg_product_snapshots_immutable ON product_snapshots;
CREATE TRIGGER trg_product_snapshots_immutable
    BEFORE UPDATE OR DELETE ON product_snapshots
    FOR EACH ROW EXECUTE FUNCTION product_snapshots_immutable();

-- 후보의 최신 판정 (주간 잡 product_refresh가 채운다). 테마 동기화가 후보를 갈아 끼워도 남는다.
CREATE TABLE IF NOT EXISTS product_candidate_status (
    ticker       VARCHAR(10) PRIMARY KEY,
    stage        SMALLINT,
    stage_label  VARCHAR(40),
    market_label VARCHAR(20),
    price        INTEGER,
    report_year  INTEGER,
    computed_at  TIMESTAMPTZ DEFAULT NOW()
);

-- 분기 점검: 스냅샷이 주장한 고리가 실제로 진척됐는지 DART 숫자로 판정한 기록.
CREATE TABLE IF NOT EXISTS product_quarterly_checks (
    id           SERIAL PRIMARY KEY,
    snapshot_id  VARCHAR(20) NOT NULL REFERENCES product_snapshots(id),
    quarter      VARCHAR(7) NOT NULL,
    link         SMALLINT NOT NULL,
    stage_before SMALLINT,
    stage_after  SMALLINT,
    verdict      VARCHAR(10) NOT NULL,
    evidence_url TEXT,
    note         TEXT,
    checked_at   DATE DEFAULT CURRENT_DATE,
    UNIQUE (snapshot_id, quarter, link)
);

-- 퍼널 이벤트: 유입(UTM) → 가입 → 결제. POST /api/events 가 쌓고 GET /api/admin/revenue 가 집계한다.
CREATE TABLE IF NOT EXISTS events (
    id           SERIAL PRIMARY KEY,
    event_name   VARCHAR(30) NOT NULL,
    user_id      INTEGER,
    utm_source   VARCHAR(100),
    utm_medium   VARCHAR(100),
    utm_campaign VARCHAR(100),
    utm_content  VARCHAR(100),
    page         VARCHAR(200),
    created_at   TIMESTAMP DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_events_name_created ON events (event_name, created_at);
