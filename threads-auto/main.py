"""Threads 자동 발행 스케줄러 진입점.

흐름:
  .env 로드 → 콘텐츠 큐 준비 → 스케줄러 등록 →
  지정 요일·시각마다 유효 토큰 확보(TokenManager) 후 큐의 다음 아이템을 발행.

사용법:
  python main.py            # 스케줄러 상주 실행
  python main.py --once     # 지금 즉시 한 건만 발행(테스트/수동)
  python main.py --add "본문 텍스트"   # 큐에 텍스트 아이템 추가
  python main.py --add "본문 텍스트" --images url1,url2,url3   # 캐러셀 아이템 추가
                                                                  # (2장 이상, 공개 접근 가능한 URL만 가능)
  python main.py --list     # 대기 중인 콘텐츠를 순서대로 보기
"""
from __future__ import annotations

import sys
import logging

from content_queue import build_queue
from publisher import build_client, publish_next
from scheduler import build_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("threads-auto.main")


def _load_env() -> None:
    """python-dotenv가 있으면 .env를 로드한다(없어도 무방)."""
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        logger.debug("python-dotenv 미설치 — OS 환경변수만 사용")


def _seed_batch(queue) -> None:
    """저장소에 커밋된 첫 발행 배치(seed_batch1.json)를 큐에 한 번만 적재한다."""
    import json as _json
    from pathlib import Path as _Path
    seeds = [_Path(__file__).with_name(n) for n in ("seed_batch1.json", "seed_batch2.json", "seed_batch3.json")]
    items = []
    for seed in seeds:
        if not seed.exists():
            continue
        try:
            items += _json.loads(seed.read_text(encoding="utf-8"))
        except Exception:
            logger.exception("%s 읽기 실패", seed.name)
    added = 0
    for item in items:
        key = item.get("source_key", "")
        if key and not queue.has_source(key):
            queue.add(item["text"], source_key=key)
            added += 1
    if added:
        logger.info("첫 발행 배치 %d건 큐 적재", added)


def main() -> int:
    _load_env()
    args = sys.argv[1:]

    queue = build_queue()
    _seed_batch(queue)

    if args and args[0] == "--add":
        rest = args[1:]
        image_urls: list[str] = []
        if "--images" in rest:
            idx = rest.index("--images")
            image_urls = [u.strip() for u in rest[idx + 1].split(",") if u.strip()]
            rest = rest[:idx]
        text = " ".join(rest).strip()
        if not text:
            print("사용법: python main.py --add \"발행할 본문\" [--images url1,url2,...]")
            return 1
        queue.add(text, image_urls=image_urls or None)
        print(f"큐에 추가했습니다{'(캐러셀 ' + str(len(image_urls)) + '장)' if image_urls else ''}.")
        return 0

    if args and args[0] == "--list":
        # 다음에 무엇이 나가는지 콘솔에서 바로 확인한다.
        items = queue.pending_items(20)
        if not items:
            print("대기 중인 콘텐츠가 없습니다.")
            return 0
        print(f"대기 {queue.pending_count()}건 — 위에서부터 순서대로 발행됩니다.\n")
        for n, item in enumerate(items, 1):
            text = (item.get("text") or "").replace("\n", " ")
            images = item.get("image_urls") or []
            mark = f" [카드 {len(images)}장]" if images else ""
            source = item.get("source_key") or ""
            head = f"{n}. {text[:70]}{'…' if len(text) > 70 else ''}"
            print(head + mark + (f"  ({source})" if source else ""))
        return 0

    if args and args[0] == "--check":
        # 발행 없이 토큰·계정 연결만 확인하는 읽기전용 점검
        try:
            uid = build_client().resolve_user_id()
        except Exception as exc:  # noqa: BLE001
            print(f"연결 실패: {exc}")
            return 1
        print(f"연결 성공 — Threads user_id={uid}, 대기 콘텐츠 {queue.pending_count()}건")
        return 0

    if args and args[0] == "--once":
        # 발행이 실제로 안 됐으면 비정상 종료 — 크론이 성공으로 기록하면 안 된다.
        return 0 if publish_next(build_client(), queue) else 1

    logger.info("스케줄러 시작 — 대기 중인 콘텐츠 %d건", queue.pending_count())
    # 발행 시점마다 build_client()를 다시 호출한다. 그래야 장기 토큰이
    # 만료에 가까워졌을 때 TokenManager가 refresh 할 기회를 얻는다.
    scheduler = build_scheduler(lambda: publish_next(build_client(), queue))
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("스케줄러 종료")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
