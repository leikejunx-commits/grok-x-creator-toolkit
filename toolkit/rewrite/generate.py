"""Turn a dictated story into short spoken-Chinese joke drafts."""

from __future__ import annotations

from typing import Any

from toolkit.grok import GrokClient
from toolkit.rewrite.style import style_as_prompt

SYSTEM_PROMPT = """You rewrite a dictated story into short, casual spoken-Chinese
joke posts for the creator to edit by hand.

Rules:
- Follow the style guide exactly.
- Write in first person or start with “我有个朋友…”.
- Produce distinct hook variants of the SAME story, not new plots.
- Do not invent private facts. Do not mention other creators. Do not add source
  links. Do not tell the user to auto-post.
- Each variant should be able to stand alone as a short post.

Return a JSON object:
{
  "variants": [
    {"hook": "short hook label", "pov": "first_person" or "a_friend_of_mine", "text": "..."}
  ]
}
"""


def build_user_prompt(story: str, guide: dict, variants: int) -> str:
    return (
        f"{style_as_prompt(guide)}\n\n"
        f"Write {variants} hook variants of this dictated story:\n\n"
        f"{story.strip()}\n"
    )


def render_variants(
    story: str,
    variants: list[dict],
    *,
    source_label: str,
    guide_name: str,
) -> str:
    lines = [
        "# Rewrite drafts",
        f"Source: {source_label}",
        f"Style guide: {guide_name}",
        "",
        "These are drafts. A human should edit and, if they want to, post them.",
        "This tool never publishes anything.",
        "",
        "## Dictated story",
        "",
        story.strip() or "(empty)",
        "",
        "## Variants",
        "",
    ]
    for index, item in enumerate(variants, start=1):
        hook = item.get("hook") or f"variant {index}"
        pov = item.get("pov") or ""
        text = (item.get("text") or "").strip()
        header = f"### {index}. {hook}"
        if pov:
            header += f" ({pov})"
        lines.extend([header, "", text, ""])
    return "\n".join(lines)


def rewrite_story(
    story: str,
    guide: dict,
    client: GrokClient | None = None,
    canned_variants: list[dict] | None = None,
    variant_count: int = 3,
    source_label: str = "local story",
) -> dict[str, Any]:
    if canned_variants is not None:
        variants = list(canned_variants)
    elif client is not None:
        raw = client.complete_json(
            SYSTEM_PROMPT, build_user_prompt(story, guide, variant_count)
        )
        if isinstance(raw, dict):
            variants = raw.get("variants") or []
        elif isinstance(raw, list):
            variants = raw
        else:
            raise ValueError("Grok rewrite result must be a JSON object or array.")
    else:
        raise ValueError("Pass a Grok client or canned variants.")

    cleaned = []
    for item in variants[:variant_count] if canned_variants is None else variants:
        if not isinstance(item, dict):
            continue
        text = str(item.get("text") or "").strip()
        if not text:
            continue
        cleaned.append(
            {
                "hook": str(item.get("hook") or "").strip() or "variant",
                "pov": str(item.get("pov") or "").strip(),
                "text": text,
            }
        )
    report = render_variants(
        story,
        cleaned,
        source_label=source_label,
        guide_name=str(guide.get("name") or "custom"),
    )
    return {"variants": cleaned, "report": report}
