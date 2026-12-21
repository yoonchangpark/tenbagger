import os
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.api.company import router as company_router
from app.api.search import router as search_router
from app.api.screener import router as screener_router, router_v2 as screener_v2_router
from app.api.backtest import router as backtest_router
from app.api.qualitative import router as qualitative_router
from app.api.kakao import router as kakao_router
from app.api.v2_dashboard import router as dashboard_router
from app.api.auth import router as auth_router
from app.api.payment import router as payment_router
from app.api.watchlist import router as watchlist_router
from app.api.admin import router as admin_router
from app.api.v2_portfolio import router as portfolio_router
from app.api.v2_committee import router as committee_router
from app.api.v2_news import router as news_router
from app.api.accuracy import router as accuracy_router
from app.api.v2_risk import router as risk_router
from app.api.v2_rebalance import router as rebalance_router
from app.api.v2_flow import router as flow_router
from app.api.v2_surprise import router as surprise_router
from app.api.v2_holdings import router as holdings_router
from app.api.v2_phase_d import router as phase_d_router
from app.api.v2_swap import router as swap_router
from app.api.v2_macro import router as macro_router
from app.api.v2_etl import router as etl_router, run_scheduled_etl
from app.api.v2_track_record import router as track_record_router
from app.api.v2_shorts_feed import router as shorts_feed_router
from app.api.factor_engine import router as factor_router
from app.api.v2_thesis import router as thesis_router
from app.api.v2_product import router as product_router
from app.api.v2_cron import router as cron_router, external_cron_enabled
from app.api.events import router as events_router
from app.workers.cron_jobs import run_job
from app.core.database import check_db, SessionLocal


def init_db():
    """DB 테이블 자동 생성 (IF NOT EXISTS)"""
    from sqlalchemy import text
    sql_path = os.path.join(os.path.dirname(__file__), "..", "..", "scripts", "init.sql")
    if not os.path.exists(sql_path):
        return
    with open(sql_path, "r", encoding="utf-8") as f:
        sql = f.read()
    db = SessionLocal()
    try:
        db.execute(text(sql))
        db.commit()
        print("✅ DB 초기화 완료")
    except Exception as e:
        print(f"⚠️ DB 초기화 중 오류 (이미 존재할 수 있음): {e}")
        db.rollback()
    finally:
        db.close()

    # 제품 흐름 v2: 저장소의 테마·스냅샷 원본을 DB로 옮긴다
    db = SessionLocal()
    try:
        from app.domain.product_seed import sync_product_seed
        print(f"✅ 제품 원본 동기화: {sync_product_seed(db)}")
        # 새로 승인된 후보가 아직 한 번도 판정되지 않았으면 주간 잡을 기다리지 않고 한 번 돌린다 (별도 프로세스)
        from app.workers.product_refresh import pending
        if pending(db):
            import threading
            threading.Thread(target=run_job, args=("product_refresh",), daemon=True).start()
            print("⏰ 판정 없는 테마 후보 발견 — product_refresh 1회 실행")
    except Exception as e:
        print(f"⚠️ 제품 원본 동기화 오류: {e}")
        db.rollback()
    finally:
        db.close()


def _start_internal_scheduler():
    """CRON_SECRET이 없을 때만 쓰는 웹서버 내부 APScheduler (서버가 항상 깨어 있어야 함)"""
    try:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
        from apscheduler.triggers.cron import CronTrigger

        scheduler = AsyncIOScheduler(timezone="Asia/Seoul")

        # 매일 새벽 2:00 KST — ETL (v2_etl의 가드 러너: 중복 실행 방지 + /api/v2/etl/status 기록)
        scheduler.add_job(
            run_scheduled_etl,
            CronTrigger(hour=2, minute=0, timezone="Asia/Seoul"),
            id="etl_daily", name="Daily ETL", replace_existing=True,
        )

        # 나머지 잡은 cron_jobs.JOBS 이름 그대로, 전부 별도 프로세스에서 실행.
        # Threads 발행 요일/시각은 THREADS_POST_DAYS / THREADS_POST_TIME 으로 덮어쓸 수 있다.
        _t_days = os.getenv("THREADS_POST_DAYS", "mon,tue,wed,thu,fri,sat,sun")
        _t_time = os.getenv("THREADS_POST_TIME", "18:30")
        schedule = [
            ("news_daily", dict(hour=4, minute=0)),
            ("advisor_daily", dict(hour=7, minute=0)),
            ("quarterly_alert_daily", dict(hour=7, minute=30)),
            ("weekly_report", dict(day_of_week="mon", hour=8, minute=0)),
            ("price_alert_daily", dict(hour=16, minute=0)),
            ("accuracy_weekly", dict(day_of_week="sun", hour=23, minute=0)),
            ("weight_tuner_weekly", dict(day_of_week="sun", hour=23, minute=30)),
            ("threads_refill", dict(day_of_week="sun", hour=21, minute=0)),
            ("product_refresh", dict(day_of_week="sun", hour=22, minute=0)),
        ]
        try:
            _t_hour, _t_minute = (int(x) for x in _t_time.split(":"))
            schedule.append(("threads_publish", dict(day_of_week=_t_days, hour=_t_hour, minute=_t_minute)))
        except Exception as e:
            # 값이 잘못돼도 다른 잡은 살아야 하므로 이 잡만 건너뛴다.
            print(f"⚠️ [SCHEDULER] 스레드 발행 스케줄 등록 실패 (무시): {e}")

        for name, when in schedule:
            scheduler.add_job(
                lambda name=name: asyncio.get_event_loop().run_in_executor(None, run_job, name),
                CronTrigger(timezone="Asia/Seoul", **when),
                id=name, name=name, replace_existing=True,
            )

        scheduler.start()
        print("✅ [SCHEDULER] 내부 스케줄러: etl_daily, " + ", ".join(n for n, _ in schedule))
    except Exception as e:
        print(f"⚠️ [SCHEDULER] 스케줄러 시작 실패 (무시): {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()

    # ── 정기 잡 ─────────────────────────────────────────────────
    # CRON_SECRET이 있으면 외부(GitHub Actions → /api/v2/cron/*, /api/v2/etl/run)가 잡을 깨워 부른다.
    # 이때 내부 스케줄러를 켜면 같은 잡이 두 번 돌므로 끈다. Railway Serverless를 켜려면 이 모드여야 한다.
    if external_cron_enabled():
        print("⏰ [SCHEDULER] CRON_SECRET 설정됨 — 내부 스케줄러 끔. "
              "GitHub Actions(scheduled-jobs.yml, daily-etl.yml)가 잡을 호출한다.")
    else:
        _start_internal_scheduler()

    yield


app = FastAPI(
    lifespan=lifespan,
    title="tenbagger API",
    description="Korean Stock Long-term Investment Analysis System",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(company_router)
app.include_router(search_router)
app.include_router(screener_router)
app.include_router(screener_v2_router)
app.include_router(backtest_router)
app.include_router(qualitative_router)
app.include_router(kakao_router, prefix="/api/kakao", tags=["kakao"])
app.include_router(dashboard_router)
app.include_router(auth_router)
app.include_router(payment_router)
app.include_router(watchlist_router)
app.include_router(admin_router)
app.include_router(portfolio_router)
app.include_router(committee_router)
app.include_router(news_router)
app.include_router(accuracy_router)
app.include_router(risk_router)
app.include_router(rebalance_router)
app.include_router(flow_router)
app.include_router(surprise_router)
app.include_router(holdings_router)
app.include_router(phase_d_router)
app.include_router(swap_router)
app.include_router(macro_router)
app.include_router(etl_router)
app.include_router(track_record_router)
app.include_router(shorts_feed_router)
app.include_router(factor_router)
app.include_router(thesis_router)
app.include_router(product_router)
app.include_router(cron_router)
app.include_router(events_router)


@app.get("/api/health")
def health():
    db_ok = check_db()
    from app.core.config import settings
    # 키 값은 한 글자도 내보내지 않는다. 응답 필드는 v1 호환을 위해 유지하고 설정 여부만 표시한다.
    openai_preview = "SET" if settings.openai_api_key else "EMPTY"
    env_preview = "IN_ENV" if os.environ.get("OPENAI_API_KEY") else "NOT_IN_ENV"
    return {
        "status": "ok",
        "db": "connected" if db_ok else "disconnected",
        "version": "2.0.0",
        "openai_key_set": bool(settings.openai_api_key),
        "openai_key_preview": openai_preview,
        "env_openai": env_preview,
    }


_frontend_dir = os.path.join(os.path.dirname(__file__), "..", "..", "frontend")
if os.path.exists(_frontend_dir):
    app.mount("/", StaticFiles(directory=_frontend_dir, html=True), name="frontend")
