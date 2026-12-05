"""Local heuristic flags for the originality self-check.

These are conservative reminders for the creator, not a verdict and not a
way to sneak reused material past a platform review.
"""

from __future__ import annotations

import re

# Phrases that often mark a draft as a relay of someone else's post or clip.
REPOST_MARKERS = (
    "转自",
    "转发自",
    "搬运",
    "来源：",
    "来源:",
    "原文在这里",
    "看到一条视频",
    "刷到",
    "截的别人",
    "不是我写的",
)

# Source-note words that mean the media did not originate with the creator.
UNATTRIBUTED_MEDIA = (
    "unknown source",
    "来源不明",
    "不知道哪来的",
    "网上找的",
    "下载的别人",
    "别人的视频",
    "别人的图",
    "截图别人",
    "随机图",
)


def flag_repost_markers(draft: str) -> list[str]:
    flags = []
    for marker in REPOST_MARKERS:
        if marker in (draft or ""):
            flags.append(
                f"The draft contains “{marker}”, which often means the joke "
                "or clip is being relayed rather than told first-hand. "
                "If you still want to discuss it, add clear attribution "
                "and your own take."
            )
    return flags


def flag_source_notes(source_notes: str) -> list[str]:
    notes = source_notes or ""
    flags = []
    lowered = notes.lower()
    for marker in UNATTRIBUTED_MEDIA:
        if marker.lower() in lowered or marker in notes:
            flags.append(
                "The source notes say the image or video may not be yours "
                f"(matched “{marker}”). Use your own media, get permission, "
                "or drop the media and write the story yourself."
            )
            break
    return flags


_URL_RE = re.compile(r"https?://[^\s]+", re.I)


def flag_bare_link(draft: str) -> list[str]:
    urls = _URL_RE.findall(draft or "")
    text_without_urls = _URL_RE.sub("", draft or "").strip()
    if urls and len(text_without_urls) < 20:
        return [
            "The draft is mostly a link with little of your own writing. "
            "Add a personal angle, or do not post it as original work."
        ]
    return []


def collect_flags(draft: str, source_notes: str = "") -> list[str]:
    flags: list[str] = []
    flags.extend(flag_repost_markers(draft))
    flags.extend(flag_source_notes(source_notes))
    flags.extend(flag_bare_link(draft))
    return flags
