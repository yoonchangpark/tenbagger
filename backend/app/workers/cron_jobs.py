"""
정기 잡 실행기 — 내부 APScheduler와 외부 트리거(/api/v2/cron/{job})가 같이 쓴다.

모든 잡은 별도 프로세스에서 돈다. 웹서버 프로세스 안에서 돌리면 잡이 키운 메모리가
끝난 뒤에도 반환되지 않아 Railway 메모리 과금이 쌓인다 (v7.9 ETL과 같은 이유).

ETL(02:00)은 v2_etl.py가 따로 맡는다.
"""
import os
import subprocess
import sys

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
THREADS_DIR = os.path.join(os.path.dirname(BACKEND_DIR), "threads-auto")

# 잡 이름 → 실행 정보. 이름은 GitHub Actions 워크플로우와 /api/v2/cron/{job}에서 그대로 쓴다.
JOBS: dict[str, dict] = {
    "news_daily": dict(
        label="뉴스 업종 감성 분석",
        argv=["-m", "app.workers.news_worker", "--sector-only"], timeout=1800),
    "advisor_daily": dict(
        label="어드바이저 리포트",
        argv=["-m", "app.agents.advisor", "--skip-etl"], timeout=600),
    "quarterly_alert_daily": dict(
        label="분기보고서 알림",
        argv=["-c", "from app.workers.quarterly_alert import run_quarterly_alerts; run_quarterly_alerts()"],
        timeout=300),
    "weekly_report": dict(
        label="주간 관심종목 리포트",
        argv=["-c", "from app.workers.weekly_report import run_weekly_report; run_weekly_report()"],
        timeout=600),
    "price_alert_daily": dict(
        label="목표가 알림",
        argv=["-c", "from app.workers.price_alert import run_price_alerts; run_price_alerts()"],
        timeout=300),
    "accuracy_weekly": dict(
        label="정확도 검증",
        argv=["-m", "app.agents.accuracy_validator"], timeout=1800),
    "weight_tuner_weekly": dict(
        label="가중치 자동 조정 분석",
        argv=["-m", "app.agents.weight_tuner"], timeout=300),
    "product_refresh": dict(
        label="테마 후보 판정·승인 스냅샷",
        argv=["-m", "app.workers.product_refresh"], timeout=1800),
    "threads_publish": dict(
        label="Threads 발행",
        argv=["main.py", "--once"], timeout=300, threads=True),
    "threads_refill": dict(
        label="Threads 큐 보충",
        argv=["devlog_generator.py", "--refill"], timeout=600, threads=True),
}


def run_job(name: str) -> dict:
    """잡 하나를 별도 프로세스로 실행하고 결과를 돌려준다 (블로킹)."""
    job = JOBS[name]
    label = job["label"]
    cwd, env = BACKEND_DIR, None
    if job.get("threads"):
        if not os.path.isdir(THREADS_DIR):
            print(f"⚠️ [CRON] threads-auto 경로 없음: {THREADS_DIR}")
            return {"ok": False, "returncode": None, "error": "threads-auto 경로 없음"}
        cwd = THREADS_DIR
        env = dict(os.environ)
        # 컨테이너 파일시스템은 재배포마다 초기화되므로 큐는 DB에 둔다.
        env.setdefault("CONTENT_QUEUE_BACKEND", "postgres")

    print(f"⏰ [CRON] {label} 시작...")
    try:
        result = subprocess.run(
            [sys.executable, *job["argv"]],
            capture_output=True, text=True, timeout=job["timeout"], cwd=cwd, env=env,
        )
    except Exception as e:
        print(f"❌ [CRON] {label} 오류: {e}")
        return {"ok": False, "returncode": None, "error": str(e)[-300:]}

    print(f"✅ [CRON] {label} 완료 (exit {result.returncode})\n{(result.stdout or '')[-500:]}")
    if result.returncode != 0:
        print(f"⚠️ [CRON] {label} stderr: {(result.stderr or '')[-300:]}")
    return {
        "ok": result.returncode == 0,
        "returncode": result.returncode,
        "error": (result.stderr or "")[-500:] if result.returncode != 0 else None,
        # 성공이어도 마지막 로그를 남긴다 — 발행 성공/건너뜀을 상태 조회로 구분하기 위함.
        "output": ((result.stdout or "") + (result.stderr or ""))[-500:],
    }
