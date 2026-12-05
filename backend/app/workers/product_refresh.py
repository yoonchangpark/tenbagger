"""
제품 흐름 v2 — 후보 판정 갱신과 승인 스냅샷 고정 (잡 이름: product_refresh)

1. 승인된 테마의 후보마다 종목 화면(build_candidate)을 만들어 5고리 단계·시장 반영을
   product_candidate_status에 남긴다. 테마 화면의 '5고리 단계순' 정렬이 이 값을 쓴다.
2. 아직 스냅샷이 없는 후보는 그 화면 그대로를 검증 일지에 고정한다
   (승인자·승인일은 테마의 것, 주가는 지금 값). 한 번 들어간 스냅샷은 DB 트리거가 수정을 막는다.

세션은 운영 DART·주가·수급에 닿지 못하므로, 스냅샷 내용은 운영 서버가 만든다.
실행: python -m app.workers.product_refresh
"""
import asyncio
import datetime
import json

from sqlalchemy import text

from app.core.database import SessionLocal
from app.domain.candidate_view import build_candidate
from app.domain.money_sim import simulate
from app.domain.product_seed import snapshot_hash

SIM_AMOUNT = 10_000_000
SIM_YEARS = 10


def _cagr2(fin: list[dict]):
    rev = [r.get("revenue") for r in fin]
    if len(rev) >= 3 and (rev[-3] or 0) > 0 and (rev[-1] or 0) > 0:
        return ((rev[-1] / rev[-3]) ** 0.5 - 1) * 100
    return None


def _targets(db) -> list[dict]:
    rows = db.execute(text("""
        SELECT c.ticker, c.name, t.id AS theme_id, t.name AS theme_name, t.line, t.competence,
               t.money, t.invert, t.safety, t.approved_by, t.approved_at
          FROM product_theme_candidates c JOIN product_themes t ON t.id = c.theme_id
         WHERE t.status = 'approved' AND c.excluded_reason IS NULL
         ORDER BY t.id, c.ticker
    """)).fetchall()
    return [dict(r._mapping) for r in rows]


def _snapshot_payload(t: dict, d: dict, sim: dict) -> dict:
    return {
        "theme": {k: t[k] for k in ("theme_id", "theme_name", "line", "competence", "money", "invert", "safety")},
        "stage": d.get("stage"), "stage_label": d.get("stage_label"), "stage_warning": d.get("stage_warning"),
        "links": d.get("links"), "financials": d.get("financials"), "report_year": d.get("report_year"),
        "market": d.get("market"), "sources": d.get("sources"), "as_of": d.get("as_of"),
        "simulation": {"amount": SIM_AMOUNT, "years": SIM_YEARS, "mode": "lump",
                       "assumptions": sim.get("assumptions"), "final": sim.get("final")},
    }


async def refresh() -> dict:
    db = SessionLocal()
    out = {"checked": 0, "snapshots": [], "failed": []}
    try:
        for t in _targets(db):
            tk = t["ticker"]
            try:
                d = await build_candidate(tk)
            except Exception as e:
                out["failed"].append(f"{tk}: {type(e).__name__}: {str(e)[:120]}")
                continue
            if not d.get("found") or not d.get("financials"):
                out["failed"].append(f"{tk}: DART 재무 없음")
                continue
            price = (d.get("market") or {}).get("price", {}).get("now")
            db.execute(text("""
                INSERT INTO product_candidate_status (ticker, stage, stage_label, market_label, price, report_year, computed_at)
                VALUES (:t, :s, :sl, :ml, :p, :ry, NOW())
                ON CONFLICT (ticker) DO UPDATE SET stage = EXCLUDED.stage, stage_label = EXCLUDED.stage_label,
                    market_label = EXCLUDED.market_label, price = EXCLUDED.price,
                    report_year = EXCLUDED.report_year, computed_at = NOW()
            """), {"t": tk, "s": d.get("stage"), "sl": d.get("stage_label"),
                   "ml": d["market"].get("label"), "p": int(price) if price else None, "ry": d.get("report_year")})
            db.commit()
            out["checked"] += 1

            # 승인 스냅샷: 종목당 첫 승인 한 번. 바꿀 일이 생기면 새 버전으로 (지금은 자동으로 만들지 않는다)
            if db.execute(text("SELECT 1 FROM product_snapshots WHERE ticker = :t"), {"t": tk}).first():
                continue
            sim = simulate(_cagr2(d["financials"]), SIM_AMOUNT, SIM_YEARS, False)
            approved_at = t["approved_at"] or datetime.date.today()
            snap = {
                "id": f"TB-{tk}-{approved_at.strftime('%Y%m%d')}", "ticker": tk, "name": t["name"],
                "theme_id": t["theme_id"], "version": 1, "approved_by": t["approved_by"] or "ai-delegated",
                "approved_at": approved_at.isoformat(), "price_at": int(price) if price else None,
                "notion_url": None, "payload": _snapshot_payload(t, d, sim),
            }
            snap["payload"] = json.loads(json.dumps(snap["payload"], ensure_ascii=False, default=str))
            db.execute(text("""
                INSERT INTO product_snapshots (id, ticker, name, theme_id, version, approved_by, approved_at,
                                               price_at, notion_url, payload, content_hash)
                VALUES (:id, :ticker, :name, :theme_id, :version, :approved_by, :approved_at,
                        :price_at, :notion_url, CAST(:payload AS JSONB), :h)
                ON CONFLICT DO NOTHING
            """), {**snap, "payload": json.dumps(snap["payload"], ensure_ascii=False), "h": snapshot_hash(snap)})
            db.commit()
            out["snapshots"].append(snap["id"])
    finally:
        db.close()
    return out


def pending(db) -> bool:
    """판정이 한 번도 없는 승인 후보가 있으면 True (기동 시 한 번 돌릴지 판단)."""
    return bool(db.execute(text("""
        SELECT 1 FROM product_theme_candidates c JOIN product_themes t ON t.id = c.theme_id
          LEFT JOIN product_candidate_status s ON s.ticker = c.ticker
         WHERE t.status = 'approved' AND c.excluded_reason IS NULL AND s.ticker IS NULL LIMIT 1
    """)).first())


if __name__ == "__main__":
    r = asyncio.run(refresh())
    print(f"[PRODUCT] 판정 {r['checked']}개, 새 스냅샷 {len(r['snapshots'])}개 {r['snapshots']}")
    for f in r["failed"]:
        print(f"[PRODUCT] 실패 {f}")
