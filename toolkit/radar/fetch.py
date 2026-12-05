"""Optional read-only fetch of recent posts from the X API.

This module only calls the recent-search endpoint. It never posts, likes,
follows, or writes to an account.
"""

from __future__ import annotations

import os
from typing import Any

SEARCH_URL = "https://api.x.com/2/tweets/search/recent"


class FetchError(RuntimeError):
    pass


def posts_from_json(payload: Any) -> list[dict]:
    """Normalize a list (or {"posts": [...]}) into the radar post shape."""
    if isinstance(payload, dict):
        items = payload.get("posts") or payload.get("data") or []
    else:
        items = payload
    posts = []
    for item in items:
        metrics = item.get("public_metrics") or item.get("metrics") or {}
        posts.append(
            {
                "id": str(item.get("id") or item.get("post_id") or ""),
                "author": str(item.get("author") or item.get("username") or "unknown"),
                "text": str(item.get("text") or item.get("content") or ""),
                "created_at": str(item.get("created_at") or ""),
                "url": str(item.get("url") or _fallback_url(item)),
                "metrics": {
                    "like_count": int(metrics.get("like_count") or 0),
                    "repost_count": int(
                        metrics.get("repost_count") or metrics.get("retweet_count") or 0
                    ),
                    "reply_count": int(metrics.get("reply_count") or 0),
                },
            }
        )
    return posts


def _fallback_url(item: dict) -> str:
    post_id = item.get("id") or item.get("post_id") or "unknown"
    return f"https://example.com/x/status/{post_id}"


def fetch_recent(
    query: str,
    bearer_token: str | None = None,
    max_results: int = 20,
    timeout: float = 30.0,
) -> list[dict]:
    token = (bearer_token or os.environ.get("X_BEARER_TOKEN") or "").strip()
    if not token:
        raise FetchError(
            "X_BEARER_TOKEN is not set. Pass --input with a JSON file, "
            "or use --demo. This tool never posts."
        )
    params = {
        "query": query,
        "max_results": str(max(10, min(max_results, 100))),
        "tweet.fields": "created_at,public_metrics,lang,author_id",
        "expansions": "author_id",
        "user.fields": "username",
    }
    headers = {"Authorization": f"Bearer {token}"}
    import httpx

    try:
        response = httpx.get(SEARCH_URL, params=params, headers=headers, timeout=timeout)
        response.raise_for_status()
        body = response.json()
    except httpx.HTTPError as exc:
        raise FetchError(f"X API search failed: {exc}") from exc

    users = {
        u["id"]: u.get("username", "unknown")
        for u in (body.get("includes") or {}).get("users") or []
        if "id" in u
    }
    raw = []
    for item in body.get("data") or []:
        username = users.get(item.get("author_id"), "unknown")
        raw.append(
            {
                "id": item.get("id"),
                "author": username,
                "text": item.get("text") or "",
                "created_at": item.get("created_at") or "",
                "url": f"https://x.com/{username}/status/{item.get('id')}",
                "metrics": item.get("public_metrics") or {},
            }
        )
    return posts_from_json(raw)
