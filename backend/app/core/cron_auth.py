"""
운영용 실행 API 공통 인증.

`X-Cron-Token` 헤더가 환경변수 CRON_SECRET과 같아야 통과한다 (/api/v2/cron/* 와 같은 규칙).
CRON_SECRET이 없으면 열어 두지 않고 503으로 막는다.
"""
import hmac
import os
from typing import Optional

from fastapi import Header, HTTPException


def require_cron_token(x_cron_token: Optional[str] = Header(None)) -> None:
    secret = os.getenv("CRON_SECRET", "")
    if not secret:
        raise HTTPException(503, "CRON_SECRET 미설정")
    if not x_cron_token or not hmac.compare_digest(x_cron_token.encode(), secret.encode()):
        raise HTTPException(401, "크론 토큰 불일치")
