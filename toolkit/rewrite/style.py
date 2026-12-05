"""Load a spoken-style guide from YAML or Markdown."""

from __future__ import annotations

from pathlib import Path

import yaml

from toolkit.paths import DEFAULT_STYLE_GUIDE


def load_style_guide(path: str | Path | None = None) -> dict:
    target = Path(path) if path else DEFAULT_STYLE_GUIDE
    if not target.exists():
        raise FileNotFoundError(f"Style guide not found: {target}")
    text = target.read_text(encoding="utf-8")
    if target.suffix.lower() in {".md", ".markdown"}:
        return {"name": target.stem, "raw": text, "language": "zh-Hans"}
    data = yaml.safe_load(text) or {}
    if not isinstance(data, dict):
        raise ValueError("Style guide YAML must be a mapping.")
    data.setdefault("name", target.stem)
    return data


def style_as_prompt(guide: dict) -> str:
    if guide.get("raw"):
        return str(guide["raw"])
    parts = [f"Style guide: {guide.get('name') or 'custom'}"]
    if guide.get("voice"):
        parts.append(f"Voice: {str(guide['voice']).strip()}")
    length = guide.get("length") or {}
    if length:
        parts.append(
            "Length: target {target} characters (min {min}, max {max}).".format(
                target=length.get("target_chars", 180),
                min=length.get("min_chars", 40),
                max=length.get("max_chars", 280),
            )
        )
    pov = guide.get("pov") or {}
    if pov.get("preferred"):
        parts.append("Point of view: " + ", ".join(str(x) for x in pov["preferred"]))
    for label, key in (("Do", "do"), ("Don't", "dont")):
        items = guide.get(key) or []
        if items:
            parts.append(label + ":\n" + "\n".join(f"- {item}" for item in items))
    hooks = guide.get("hooks_to_try") or []
    if hooks:
        parts.append("Hook ideas:\n" + "\n".join(f"- {item}" for item in hooks))
    return "\n".join(parts)
