"""Originality / reused-content self-check for a draft post.

The goal is to help a creator publish original work and follow platform
rules. It is not a tool for evading detection or for laundering reused
material into a "new" post.
"""

from __future__ import annotations

from typing import Any

from toolkit.grok import GrokClient
from toolkit.originality.signals import collect_flags
from toolkit.similarity import similarity

NEAR_DUPLICATE = 0.72
SIMILAR = 0.45

SYSTEM_PROMPT = """You are a pre-publish quality editor for a Chinese short-form creator.
Your job is to help them post original work and respect platform rules against
reused or unattributed content.

You are not helping anyone hide, rewrite-to-evade, or disguise copied material.
If a draft is too close to an earlier post or to someone else's wording, say so
plainly and recommend starting over or adding a genuinely new personal angle.

Return a JSON object with keys:
- risk: one of "low", "medium", "high"
- summary: two or three sentences
- reasons: array of short strings
- tips: array of concrete rewrite or process tips (quality and attribution,
  never "how to get this past a filter")
"""


def compare_with_archive(draft: str, archive: list[dict]) -> list[dict]:
    comparisons = []
    for item in archive:
        text = item.get("text") or item.get("content") or ""
        score = similarity(draft, text)
        comparisons.append(
            {
                "id": str(item.get("id") or ""),
                "text": text,
                "similarity": score,
            }
        )
    comparisons.sort(key=lambda row: row["similarity"], reverse=True)
    return comparisons


def _local_risk(comparisons: list[dict], flags: list[str]) -> str:
    top = comparisons[0]["similarity"] if comparisons else 0.0
    if top >= 0.9 or (top >= NEAR_DUPLICATE and flags):
        return "high"
    if top >= NEAR_DUPLICATE or flags:
        return "medium"
    if top >= SIMILAR:
        return "medium"
    return "low"


RISK_ORDER = {"low": 0, "medium": 1, "high": 2}


def _raise_to(current: str, candidate: str) -> str:
    if RISK_ORDER.get(candidate, 0) > RISK_ORDER.get(current, 0):
        return candidate
    return current


def build_user_prompt(
    draft: str,
    source_notes: str,
    comparisons: list[dict],
    flags: list[str],
) -> str:
    closest = comparisons[:3]
    lines = [
        "Draft to review:\n",
        draft.strip() or "(empty draft)",
        "\n\nMedia / source notes:\n",
        source_notes.strip() or "(none provided)",
        "\n\nClosest matches in the creator's own past posts:",
    ]
    if not closest:
        lines.append("(no archive provided)")
    for row in closest:
        snippet = row["text"].replace("\n", " ")
        if len(snippet) > 80:
            snippet = snippet[:77] + "..."
        lines.append(f"- id={row['id']} similarity={row['similarity']:.2f} text={snippet}")
    lines.append("\nLocal heuristic flags:")
    if flags:
        lines.extend(f"- {flag}" for flag in flags)
    else:
        lines.append("- none")
    return "\n".join(lines)


def render_report(
    draft: str,
    *,
    risk: str,
    summary: str,
    reasons: list[str],
    tips: list[str],
    comparisons: list[dict],
    flags: list[str],
    source_label: str,
) -> str:
    lines = [
        "# Originality self-check",
        f"Source: {source_label}",
        f"Risk: {risk.upper()}",
        "",
        "This is a quality and compliance check for the creator. "
        "It is not a detector-evasion tool and it does not publish anything.",
        "",
        "## Draft",
        "",
        draft.strip() or "(empty)",
        "",
        "## Summary",
        "",
        summary.strip() or "—",
        "",
        "## Local similarity",
        "",
    ]
    if not comparisons:
        lines.append("No past-post archive was provided.")
        lines.append("")
    else:
        top = comparisons[0]
        lines.append(
            f"Closest past post: {top['similarity']:.2f} similar "
            f"(id: {top['id'] or 'unspecified'})."
        )
        lines.append("")
        lines.append("| Similarity | Id | Excerpt |")
        lines.append("| ---: | --- | --- |")
        for row in comparisons[:5]:
            excerpt = row["text"].replace("|", " ").replace("\n", " ")
            if len(excerpt) > 60:
                excerpt = excerpt[:57] + "..."
            lines.append(f"| {row['similarity']:.2f} | {row['id']} | {excerpt} |")
        lines.append("")

    lines.append("## Flags")
    lines.append("")
    if flags:
        for flag in flags:
            lines.append(f"- {flag}")
    else:
        lines.append("- No local heuristic flags.")
    lines.append("")

    lines.append("## Reasons")
    lines.append("")
    for reason in reasons or ["—"]:
        lines.append(f"- {reason}")
    lines.append("")
    lines.append("## Tips")
    lines.append("")
    for tip in tips or ["—"]:
        lines.append(f"- {tip}")
    lines.append("")
    return "\n".join(lines)


def check_originality(
    draft: str,
    archive: list[dict],
    source_notes: str = "",
    client: GrokClient | None = None,
    canned_judgment: dict | None = None,
    source_label: str = "local draft",
) -> dict[str, Any]:
    comparisons = compare_with_archive(draft, archive)
    flags = collect_flags(draft, source_notes)
    baseline = _local_risk(comparisons, flags)

    judgment: dict[str, Any]
    if canned_judgment is not None:
        judgment = dict(canned_judgment)
    elif client is not None:
        raw = client.complete_json(
            SYSTEM_PROMPT,
            build_user_prompt(draft, source_notes, comparisons, flags),
        )
        if not isinstance(raw, dict):
            raise ValueError("Grok originality result must be a JSON object.")
        judgment = raw
    else:
        judgment = {
            "risk": baseline,
            "summary": "Local checks only (no Grok judgment was requested).",
            "reasons": flags or ["No local flags; similarity is in the report above."],
            "tips": [
                "If this is close to an earlier post, tell a new moment instead of reusing the same lines.",
                "If you used someone else's media, replace it or credit the source clearly.",
            ],
        }

    risk = str(judgment.get("risk") or baseline).strip().lower()
    if risk not in RISK_ORDER:
        risk = baseline
    # Never let a model talk a clearly risky draft down below the local baseline.
    risk = _raise_to(risk, baseline)

    reasons = [str(x) for x in (judgment.get("reasons") or []) if str(x).strip()]
    tips = [str(x) for x in (judgment.get("tips") or []) if str(x).strip()]
    summary = str(judgment.get("summary") or "").strip()
    report = render_report(
        draft,
        risk=risk,
        summary=summary,
        reasons=reasons,
        tips=tips,
        comparisons=comparisons,
        flags=flags,
        source_label=source_label,
    )
    return {
        "risk": risk,
        "summary": summary,
        "reasons": reasons,
        "tips": tips,
        "comparisons": comparisons,
        "flags": flags,
        "report": report,
    }
