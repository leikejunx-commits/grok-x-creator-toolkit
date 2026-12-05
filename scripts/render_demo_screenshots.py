#!/usr/bin/env python3
"""Render demo command output as terminal-style PNG screenshots for the README."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "images"
FONT_PATH = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
MONO_CANDIDATES = [
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"),
]


def load_fonts(size: int) -> tuple[ImageFont.FreeTypeFont, ImageFont.FreeTypeFont]:
    cjk = ImageFont.truetype(str(FONT_PATH), size=size, index=0)
    mono = cjk
    for path in MONO_CANDIDATES:
        if path.exists():
            mono = ImageFont.truetype(str(path), size=size)
            break
    return mono, cjk


def run_demo(command: str) -> str:
    env = {k: v for k, v in os.environ.items() if k not in {"XAI_API_KEY", "X_BEARER_TOKEN"}}
    result = subprocess.run(
        [sys.executable, "-m", "toolkit", command, "--demo"],
        cwd=ROOT,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        env=env,
    )
    return result.stdout


def pick_body(command: str, stdout: str, max_lines: int) -> list[str]:
    raw_lines = stdout.splitlines()
    if command == "radar":
        kept: list[str] = []
        pick_count = 0
        for line in raw_lines:
            if line.startswith("### "):
                pick_count += 1
                if pick_count > 2:
                    kept.append("…")
                    break
            if line.startswith("## All scores"):
                kept.append("…")
                break
            kept.append(line)
        return kept[:max_lines]
    if command == "originality":
        out: list[str] = []
        in_table = False
        for line in raw_lines:
            if line.startswith("| Similarity"):
                in_table = True
                out.append("Closest matches (excerpted for the screenshot):")
                continue
            if in_table:
                if line.startswith("|") and "---" not in line and "Similarity" not in line:
                    cells = [c.strip() for c in line.strip("|").split("|")]
                    if len(cells) >= 3:
                        excerpt = cells[2]
                        if len(excerpt) > 28:
                            excerpt = excerpt[:28] + "…"
                        out.append(f"- {cells[0]}  {cells[1]}  {excerpt}")
                    continue
                if line.startswith("|"):
                    continue
                in_table = False
            if line.startswith("## Flags"):
                out.append(line)
                continue
            out.append(line)
        return out[:max_lines]
    return raw_lines[:max_lines]


def text_width(text: str, font: ImageFont.FreeTypeFont) -> int:
    if not text:
        return 0
    return int(font.getlength(text))


def wrap_line(text: str, font: ImageFont.FreeTypeFont, max_px: int) -> list[str]:
    if text_width(text, font) <= max_px:
        return [text]
    lines: list[str] = []
    current = ""
    for ch in text:
        trial = current + ch
        if current and text_width(trial, font) > max_px:
            idx = current.rfind(" ")
            if idx >= max(1, len(current) // 3):
                lines.append(current[:idx])
                current = current[idx + 1 :] + ch
            else:
                lines.append(current)
                current = ch
        else:
            current = trial
    if current or not lines:
        lines.append(current)
    return lines


def color_for(row: str, index: int) -> tuple[int, int, int]:
    if index == 0:
        return (63, 185, 80)
    if row.startswith("#"):
        return (121, 192, 255)
    if row.startswith("Risk:"):
        return (248, 81, 73) if "HIGH" in row else (210, 168, 83)
    if row.startswith("- ") or row == "…":
        return (139, 148, 158) if row.startswith("- Link") or row.startswith("- Author") else (201, 209, 217)
    return (201, 209, 217)


def render(command: str, stdout: str, dest: Path) -> None:
    prompt = f"$ python -m toolkit {command} --demo"
    body_src = pick_body(command, stdout, max_lines=40)
    mono, cjk = load_fonts(15)
    title_font, _ = load_fonts(13)

    def font_for(row: str, is_prompt: bool = False) -> ImageFont.FreeTypeFont:
        if is_prompt:
            return mono
        return cjk if any(ord(ch) > 127 for ch in row) else mono

    inner_w = 1000
    pad_x, pad_y = 22, 16
    chrome_h = 40
    line_h = 22
    max_text_px = inner_w - pad_x * 2

    rows = [prompt, ""]
    fonts_for_rows: list[ImageFont.FreeTypeFont] = [mono, mono]
    for line in body_src:
        font = font_for(line)
        wrapped = wrap_line(line, font, max_text_px)
        rows.extend(wrapped)
        fonts_for_rows.extend([font] * len(wrapped))

    width = inner_w
    height = chrome_h + pad_y + line_h * len(rows) + pad_y + 8
    bg = (13, 17, 23)
    chrome = (22, 27, 34)
    border = (48, 54, 61)
    img = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(img)
    draw.rectangle((0, 0, width, chrome_h), fill=chrome)
    for i, color in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        x = 16 + i * 18
        draw.ellipse((x, 13, x + 12, 25), fill=color)
    draw.text(
        (width // 2, 10),
        "grok-x-creator-toolkit — demo",
        font=title_font,
        fill=(139, 148, 158),
        anchor="mt",
    )

    y = chrome_h + pad_y
    for index, (row, font) in enumerate(zip(rows, fonts_for_rows)):
        draw.text((pad_x, y), row, font=font, fill=color_for(row, index))
        y += line_h

    draw.rectangle((0, 0, width - 1, height - 1), outline=border)
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest, "PNG")
    print(f"wrote {dest} ({width}x{height})")


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    mapping = {
        "radar": OUT_DIR / "radar-demo.png",
        "originality": OUT_DIR / "originality-demo.png",
        "rewrite": OUT_DIR / "rewrite-demo.png",
    }
    for command, dest in mapping.items():
        render(command, run_demo(command), dest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
