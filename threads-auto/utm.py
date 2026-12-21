"""Threads 본문 속 텐배거 사이트 링크에 UTM 파라미터를 붙인다.

발행 직전(`publisher.publish_next`) 한 곳에서만 부른다. 생성기(빌드로그·카드뉴스·
주제 글)와 수동 `--add`가 모두 그 경로를 지나므로 생성기마다 따로 붙이지 않는다.

- 본문에 사이트 링크가 없으면 아무것도 바꾸지 않는다 (링크를 새로 넣지 않는다).
- 이미 `utm_source`가 붙은 링크는 그대로 둔다.
- 다른 도메인 링크는 건드리지 않는다.

캠페인은 큐 아이템의 `source_key`로 정한다.
  changelog:<버전>        → utm_campaign=devlog,   utm_content=<버전>
  changelog-cards:<버전>  → utm_campaign=cardnews, utm_content=<버전>
  (없음: 주제 글·수동 입력) → utm_campaign=post,     utm_content=<발행일 YYYY-MM-DD>
"""
from __future__ import annotations

import os
import re
from datetime import date
from typing import Optional, Tuple
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

DEFAULT_SITE_HOST = "tenbagger-production.up.railway.app"

# 문장 끝 구두점·괄호가 URL에 딸려 들어가지 않게 끝에서 뗀다.
_URL_RE = re.compile(r"https?://[^\s<>\"']+")
_TRAILING = ".,!?;:)]}」』\"'…"

_CAMPAIGN_BY_PREFIX = {
    "changelog-cards:": "cardnews",
    "changelog:": "devlog",
}


def site_hosts() -> set:
    """텐배거 사이트로 볼 호스트. 배포 도메인 환경변수가 있으면 함께 본다."""
    hosts = {DEFAULT_SITE_HOST}
    for name in ("RAILWAY_PUBLIC_DOMAIN", "THREADS_PUBLIC_BASE_URL", "SERVICE_URL"):
        value = os.getenv(name, "").strip()
        if not value:
            continue
        host = urlsplit(value if "://" in value else f"https://{value}").hostname
        if host:
            hosts.add(host.lower())
    return hosts


def campaign_for(source_key: str, today: Optional[date] = None) -> Tuple[str, str]:
    """source_key → (utm_campaign, utm_content)."""
    for prefix, campaign in _CAMPAIGN_BY_PREFIX.items():
        if source_key.startswith(prefix):
            return campaign, source_key[len(prefix):] or (today or date.today()).isoformat()
    return "post", (today or date.today()).isoformat()


def with_utm(url: str, *, source: str, medium: str, campaign: str, content: str) -> str:
    """URL 하나에 UTM 4개를 붙인다. 이미 utm_source가 있으면 그대로 반환."""
    parts = urlsplit(url)
    query = parse_qsl(parts.query, keep_blank_values=True)
    if any(k == "utm_source" for k, _ in query):
        return url
    query += [
        ("utm_source", source),
        ("utm_medium", medium),
        ("utm_campaign", campaign),
        ("utm_content", content),
    ]
    return urlunsplit(parts._replace(query=urlencode(query)))


def tag_site_links(text: str, campaign: str, content: str) -> str:
    """본문 안의 사이트 링크에만 Threads용 UTM을 붙인다."""
    hosts = site_hosts()

    def _replace(match: re.Match) -> str:
        raw = match.group(0)
        url = raw.rstrip(_TRAILING)
        tail = raw[len(url):]
        host = (urlsplit(url).hostname or "").lower()
        if host not in hosts:
            return raw
        return with_utm(url, source="threads", medium="social",
                        campaign=campaign, content=content) + tail

    return _URL_RE.sub(_replace, text)


def tag_post_text(text: str, source_key: str = "", max_chars: int = 500) -> str:
    """큐 아이템 본문에 UTM을 붙여 반환한다.

    붙인 결과가 Threads 한도(500자)를 넘으면 원문을 그대로 쓴다 —
    추적보다 발행이 먼저다.
    """
    campaign, content = campaign_for(source_key)
    tagged = tag_site_links(text, campaign, content)
    return tagged if len(tagged) <= max_chars else text
