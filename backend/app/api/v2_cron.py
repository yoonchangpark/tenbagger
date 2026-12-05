"""
외부 크론 트리거 API — Railway Serverless(App Sleeping)를 켜도 정기 잡이 돌게 한다.

POST /api/v2/cron/{job} — 잡을 별도 프로세스로 백그라운드 실행 (같은 잡 중복 실행 방지)
GET  /api/v2/cron/{job} — 그 잡의 마지막 실행 상태 (GitHub Actions가 끝날 때까지 폴링)

두 엔드포인트 모두 `X-Cron-Token` 헤더가 환경변수 CRON_SECRET과 같아야 한다.
CRON_SECRET이 설정되면 main.py의 내부 APScheduler는 꺼지고, 이 엔드포인트가 유일한 실행 경로가 된다.
호출은 .github/workflows/scheduled-jobs.yml이 한다.

폴링 응답도 서비스의 아웃바운드 트래픽이라, 잡이 도는 동안 Railway가 서비스를 재우지 않는다.
"""
import asyncio
import datetime
import hmac
import os
import uuid
from typing import Optional

from fastapi import APIRouter, Header, HTTPException

from app.workers.cron_jobs import JOBS, run_job

router = APIRouter(prefix="/api/v2/cron", tags=["Cron v2"])

KST = datetime.timezone(datetime.timedelta(hours=9))

_state: dict[str, dict] = {}
_tasks: set = set()  # 백그라운드 태스크가 GC로 사라지지 않게 참조를 잡아 둔다


def external_cron_enabled() -> bool:
    return bool(os.getenv("CRON_SECRET"))


def _now_kst_iso() -> str:
    return datetime.datetime.now(KST).isoformat(timespec="seconds")


def _check(job: str, token: Optional[str]) -> None:
    secret = os.getenv("CRON_SECRET", "")
    if not secret:
        raise HTTPException(503, "CRON_SECRET 미설정 — 외부 크론 비활성 (내부 스케줄러 사용 중)")
    if not token or not hmac.compare_digest(token, secret):
        raise HTTPException(401, "크론 토큰 불일치")
    if job not in JOBS:
        raise HTTPException(404, f"알 수 없는 잡: {job}")


async def _run(job: str) -> None:
    try:
        result = await asyncio.to_thread(run_job, job)
    except Exception as e:
        result = {"ok": False, "returncode": None, "error": str(e)[-300:]}
    _state[job].update(running=False, finished_at=_now_kst_iso(), **result)


@router.post("/{job}")
async def trigger_job(job: str, x_cron_token: Optional[str] = Header(None)):
    _check(job, x_cron_token)
    st = _state.get(job)
    if st and st["running"]:
        return {"accepted": False, "reason": "이미 실행 중", "job": job, "run_id": st["run_id"]}
    run_id = uuid.uuid4().hex[:12]
    _state[job] = {"run_id": run_id, "running": True, "started_at": _now_kst_iso(),
                   "finished_at": None, "ok": None, "returncode": None, "error": None}
    task = asyncio.create_task(_run(job))
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)
    return {"accepted": True, "job": job, "run_id": run_id}


@router.get("/{job}")
def job_status(job: str, x_cron_token: Optional[str] = Header(None)):
    _check(job, x_cron_token)
    return {"job": job, **_state.get(job, {"run_id": None, "running": False})}
