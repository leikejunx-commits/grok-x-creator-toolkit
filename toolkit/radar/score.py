"""Score posts for joke / relatability / originality-headroom potential."""

from __future__ import annotations

from typing import Any

from toolkit.grok import GrokClient

RUBRIC = """
Score each post from 0 to 10 on three axes, then compute overall as their average:

1. joke_potential — Does it already have a turn, a misunderstanding, or a
   punchline a short-form creator could retell?
2. relatability — Would a general Chinese-speaking audience recognize this
   everyday situation (work, family, errands, commuting, small talk)?
3. originality_headroom — Is there still room to tell it in a personal voice
   without copying the wording? A perfect, already-finished joke with no
   leftover angle scores lower here.

Guidelines:
- 0–3 weak or off-topic; 4–6 usable with work; 7–8 strong; 9–10 rare.
- Prefer specific, concrete moments over vague rants or news commentary.
- Do not reward insults, private information, or posts that only work if
  you copy them verbatim.
"""

SYSTEM_PROMPT = f"""You are helping a Chinese short-form creator pick daily topics.
You only score and suggest angles. You never write a finished post that copies
the source wording, and you never recommend auto-posting.

{RUBRIC}

Return a JSON array, one object per input post, with keys:
id, joke_potential, relatability, originality_headroom, overall,
reason (one or two sentences, can be Chinese),
angle (a short original-angle suggestion, or empty if overall < 6).
Do not include any other keys. Do not wrap the array in an object.
"""


def build_user_prompt(posts: list[dict]) -> str:
    lines = ["Score these posts. Each item is already anonymized or public:\n"]
    for post in posts:
        metrics = post.get("metrics") or {}
        lines.append(
            f"- id={post.get('id')}\n"
            f"  author={post.get('author')}\n"
            f"  created_at={post.get('created_at')}\n"
            f"  likes={metrics.get('like_count', 0)} "
            f"reposts={metrics.get('repost_count', 0)} "
            f"replies={metrics.get('reply_count', 0)}\n"
            f"  url={post.get('url')}\n"
            f"  text={post.get('text')}\n"
        )
    return "\n".join(lines)


def _as_score(value: Any) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, min(10.0, number))


def merge_scores(posts: list[dict], scored: list[dict]) -> list[dict]:
    by_id = {str(item.get("id")): item for item in scored if isinstance(item, dict)}
    merged = []
    for post in posts:
        raw = by_id.get(str(post.get("id")), {})
        joke = _as_score(raw.get("joke_potential"))
        rel = _as_score(raw.get("relatability"))
        head = _as_score(raw.get("originality_headroom"))
        overall = raw.get("overall")
        overall_n = _as_score(overall) if overall is not None else round((joke + rel + head) / 3, 2)
        merged.append(
            {
                **post,
                "joke_potential": joke,
                "relatability": rel,
                "originality_headroom": head,
                "overall": overall_n,
                "reason": str(raw.get("reason") or "").strip(),
                "angle": str(raw.get("angle") or "").strip(),
            }
        )
    merged.sort(key=lambda p: p["overall"], reverse=True)
    return merged


def score_posts(posts: list[dict], client: GrokClient) -> list[dict]:
    result = client.complete_json(SYSTEM_PROMPT, build_user_prompt(posts))
    if isinstance(result, dict):
        result = result.get("posts") or result.get("scores") or [result]
    if not isinstance(result, list):
        raise ValueError("Grok scoring result must be a JSON array.")
    return merge_scores(posts, result)
