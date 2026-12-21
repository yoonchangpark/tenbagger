"""
제품 흐름 v2 — 테마(① 찾는다)와 검증 일지 API

GET /api/v2/themes               승인된 테마 목록 (후보 수 포함)
GET /api/v2/themes/{id}          내러티브 + 4필터 + 후보(5고리 단계순) + 제외 종목
GET /api/v2/snapshots            검증 일지 (최신순)
GET /api/v2/snapshots/{id}       스냅샷 한 건 (승인 당시 내용 그대로 + 분기 점검)
GET /api/v2/candidates/{ticker}  종목 화면: 5고리 근거 + 재무 3년 + 시장 반영 1년
                                 (비로그인·무료는 근거 서술·출처 링크를 가리고 locked=true)
GET /api/v2/simulate             내 돈 그려보기: 약세·기본·강세 + 가정 출처

원본은 content/product/*.json, 기동 시 domain/product_seed.py가 DB로 옮긴다.
초안(draft) 테마는 공개하지 않는다.
"""
import copy
import time

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text

from app.domain.candidate_view import build_candidate

from app.core.auth import TIER_RANK, get_current_tier
from app.core.database import SessionLocal

router = APIRouter(prefix="/api/v2", tags=["product"])

_THEME_COLS = "id, name, line, competence, money, invert, safety, sources, approved_by, approved_at"


def _theme_row(r) -> dict:
    d = dict(r._mapping)
    d["approved_at"] = d["approved_at"].isoformat() if d.get("approved_at") else None
    return d


@router.get("/themes")
def list_themes():
    db = SessionLocal()
    try:
        rows = db.execute(text(f"""
            SELECT {_THEME_COLS},
                   (SELECT COUNT(*) FROM product_theme_candidates c
                     WHERE c.theme_id = t.id AND c.excluded_reason IS NULL) AS candidate_count
              FROM product_themes t
             WHERE status = 'approved'
             ORDER BY approved_at DESC NULLS LAST, id
        """)).fetchall()
        return {"themes": [_theme_row(r) for r in rows]}
    finally:
        db.close()


@router.get("/themes/{theme_id}")
def get_theme(theme_id: str):
    db = SessionLocal()
    try:
        row = db.execute(text(f"SELECT {_THEME_COLS} FROM product_themes WHERE id = :id AND status = 'approved'"),
                         {"id": theme_id}).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="승인된 테마가 없습니다")
        # 단계는 주간 잡(product_refresh)이 운영 DART로 판정한 값을 먼저 쓰고, 없으면 원본 파일 값
        cands = db.execute(text("""
            SELECT c.ticker, c.name, COALESCE(s.stage, c.stage) AS stage, s.stage_label,
                   s.market_label, s.computed_at, c.survival_pass, c.excluded_reason
              FROM product_theme_candidates c
              LEFT JOIN product_candidate_status s ON s.ticker = c.ticker
             WHERE c.theme_id = :id
             ORDER BY COALESCE(s.stage, c.stage) DESC NULLS LAST, c.name
        """), {"id": theme_id}).fetchall()
        theme = _theme_row(row)
        rows = [{**dict(c._mapping), "computed_at": c.computed_at.isoformat() if c.computed_at else None}
                for c in cands]
        theme["candidates"] = [c for c in rows if not c["excluded_reason"]]
        theme["excluded"] = [c for c in rows if c["excluded_reason"]]
        return theme
    finally:
        db.close()


@router.get("/snapshots")
def list_snapshots(limit: int = 50):
    db = SessionLocal()
    try:
        rows = db.execute(text("""
            SELECT id, ticker, name, theme_id, version, approved_by, approved_at, price_at,
                   notion_url, payload->>'stage' AS stage
              FROM product_snapshots
             ORDER BY approved_at DESC, id DESC
             LIMIT :limit
        """), {"limit": max(1, min(limit, 200))}).fetchall()
        out = []
        for r in rows:
            d = dict(r._mapping)
            d["approved_at"] = d["approved_at"].isoformat()
            out.append(d)
        return {"snapshots": out}
    finally:
        db.close()


@router.get("/snapshots/{snapshot_id}")
def get_snapshot(snapshot_id: str):
    db = SessionLocal()
    try:
        row = db.execute(text("SELECT * FROM product_snapshots WHERE id = :id"), {"id": snapshot_id}).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="스냅샷이 없습니다")
        snap = dict(row._mapping)
        snap["approved_at"] = snap["approved_at"].isoformat()
        snap["created_at"] = snap["created_at"].isoformat() if snap.get("created_at") else None
        checks = db.execute(text("""
            SELECT quarter, link, stage_before, stage_after, verdict, evidence_url, note, checked_at
              FROM product_quarterly_checks WHERE snapshot_id = :id ORDER BY quarter, link
        """), {"id": snapshot_id}).fetchall()
        snap["quarterly_checks"] = [
            {**dict(c._mapping), "checked_at": c.checked_at.isoformat() if c.checked_at else None}
            for c in checks
        ]
        return snap
    finally:
        db.close()


# DART·주가·수급 호출이 묶여 있으므로 6시간 캐시. 근거(DB)는 테마 동기화 때만 바뀐다.
_CAND_CACHE: dict[str, tuple[float, dict]] = {}
_CAND_TTL = 6 * 3600


# 유료 경계: 비로그인·무료는 고리 단계와 확인/미확인 상태만, 근거 서술과 출처 링크는 유료(기본 이상)
_EVIDENCE_LOCKED_FIELDS = ("claim", "source_url", "source_type")


def _lock_evidence(data: dict) -> dict:
    """캐시 원본은 건드리지 않고 사본에서 근거 상세를 비운다. 키는 남겨 응답 구조를 유지한다."""
    out = copy.deepcopy(data)
    for link in out.get("links", []):
        for ev in link.get("evidence", []):
            for k in _EVIDENCE_LOCKED_FIELDS:
                ev[k] = None
    out["locked"] = True
    return out


@router.get("/candidates/{ticker}")
async def get_candidate(ticker: str, tier: str = Depends(get_current_tier)):
    hit = _CAND_CACHE.get(ticker)
    if hit and time.time() - hit[0] < _CAND_TTL:
        data = hit[1]
    else:
        data = await build_candidate(ticker)
        if not data.get("found"):
            raise HTTPException(status_code=404, detail="DART에서 종목을 찾을 수 없습니다")
        if data.get("financials"):
            _CAND_CACHE[ticker] = (time.time(), data)
    if TIER_RANK.get(tier, 0) < TIER_RANK["basic"]:
        return _lock_evidence(data)
    return {**data, "locked": False}


_CAGR_CACHE: dict[str, tuple[float, float | None]] = {}


async def _company_cagr(ticker: str) -> float | None:
    """DART 최근 사업보고서 기준 매출 2년 CAGR(%). 하루 캐시."""
    hit = _CAGR_CACHE.get(ticker)
    if hit and time.time() - hit[0] < 86400:
        return hit[1]
    from app.domain.thesis_checklist import fetch_thesis_financials
    from app.infra.clients.dart_client import get_corp_code
    corp_code, _ = await get_corp_code(ticker)
    if not corp_code:
        raise HTTPException(status_code=404, detail="DART에서 종목을 찾을 수 없습니다")
    rows, _ = await fetch_thesis_financials(corp_code)
    cagr = None
    if len(rows) >= 3 and (rows[-3].get("revenue") or 0) > 0 and (rows[-1].get("revenue") or 0) > 0:
        cagr = ((rows[-1]["revenue"] / rows[-3]["revenue"]) ** 0.5 - 1) * 100
    _CAGR_CACHE[ticker] = (time.time(), cagr)
    return cagr


@router.get("/simulate")
async def simulate_money(
    ticker: str | None = None,
    amount: float = Query(10_000_000, gt=0, le=10_000_000_000),
    mode: str = Query("lump", pattern="^(lump|monthly)$"),
    years: int = Query(10, ge=1, le=30),
):
    from app.domain.money_sim import simulate
    cagr = await _company_cagr(ticker) if ticker else None
    result = simulate(cagr, amount, years, mode == "monthly")
    result["ticker"] = ticker
    return result
