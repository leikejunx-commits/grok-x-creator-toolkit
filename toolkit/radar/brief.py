"""Render a ranked Markdown brief from scored posts."""

from __future__ import annotations

from datetime import date

def _fmt(score: float) -> str:
    return f"{score:.1f}".rstrip("0").rstrip(".")


def render_brief(
    scored: list[dict],
    *,
    title: str = "Daily topic brief",
    source_label: str = "local JSON input",
    as_of: str | None = None,
    top_n: int = 5,
    min_overall: float = 6.0,
) -> str:
    day = as_of or date.today().isoformat()
    picks = [p for p in scored if p.get("overall", 0) >= min_overall][:top_n]
    lines = [
        f"# {title}",
        f"Date: {day}",
        f"Source: {source_label}",
        f"Posts scored: {len(scored)}",
        "",
        "This brief is a starting point. It does not post anything. "
        "The creator decides what, if anything, to write.",
        "",
    ]
    if not picks:
        lines.append("## Top picks")
        lines.append("")
        lines.append("No posts reached the minimum overall score of "
                     f"{_fmt(min_overall)}.")
        lines.append("")
    else:
        lines.append("## Top picks")
        lines.append("")
        for index, post in enumerate(picks, start=1):
            text = (post.get("text") or "").replace("\n", " ").strip()
            if len(text) > 80:
                text = text[:77] + "..."
            lines.extend(
                [
                    f"### {index}. {_fmt(post['overall'])}/10 — {text}",
                    f"- Link: {post.get('url') or '(no link)'}",
                    f"- Author: {post.get('author') or 'unknown'} (do not copy their wording)",
                    (
                        f"- Scores: joke {_fmt(post['joke_potential'])} · "
                        f"relatability {_fmt(post['relatability'])} · "
                        f"headroom {_fmt(post['originality_headroom'])}"
                    ),
                    f"- Why: {post.get('reason') or '—'}",
                ]
            )
            if post.get("angle"):
                lines.append(f"- Possible angle: {post['angle']}")
            lines.append("")

    lines.append("## All scores")
    lines.append("")
    lines.append("| Overall | Joke | Relatable | Headroom | Author | Link |")
    lines.append("| ---: | ---: | ---: | ---: | --- | --- |")
    for post in scored:
        lines.append(
            f"| {_fmt(post['overall'])} "
            f"| {_fmt(post['joke_potential'])} "
            f"| {_fmt(post['relatability'])} "
            f"| {_fmt(post['originality_headroom'])} "
            f"| {post.get('author') or ''} "
            f"| {post.get('url') or ''} |"
        )
    lines.append("")
    return "\n".join(lines)
