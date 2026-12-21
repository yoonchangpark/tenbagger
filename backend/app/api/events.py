"""
backend/app/api/events.py
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
퍼널 이벤트 수집 (인증 불필요)
  POST /api/events   page_view / signup_complete / paywall_view / checkout_click / payment_complete

user_id는 요청 본문이 아니라 Bearer 토큰에서만 읽는다 (위조 방지). 토큰이 없으면 NULL.
"""
from typing import Literal, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.auth import get_db, get_optional_user

router = APIRouter(prefix="/api", tags=["events"])

EVENT_NAMES = ("page_view", "signup_complete", "paywall_view", "checkout_click", "payment_complete")


class EventIn(BaseModel):
    event_name: Literal[EVENT_NAMES]
    utm_source: Optional[str] = Field(None, max_length=100)
    utm_medium: Optional[str] = Field(None, max_length=100)
    utm_campaign: Optional[str] = Field(None, max_length=100)
    utm_content: Optional[str] = Field(None, max_length=100)
    page: Optional[str] = Field(None, max_length=200)


@router.post("/events", summary="퍼널 이벤트 기록")
def record_event(
    body: EventIn,
    user: Optional[dict] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    try:
        db.execute(
            text("""
                INSERT INTO events (event_name, user_id, utm_source, utm_medium, utm_campaign, utm_content, page)
                VALUES (:event_name, :user_id, :utm_source, :utm_medium, :utm_campaign, :utm_content, :page)
            """),
            {**body.model_dump(), "user_id": user["id"] if user else None},
        )
        db.commit()
    except Exception:
        # events 테이블이 아직 없어도 페이지 동작에는 영향을 주지 않는다
        db.rollback()
        return {"ok": False}
    return {"ok": True}
