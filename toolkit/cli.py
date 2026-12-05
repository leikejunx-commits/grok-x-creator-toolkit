"""Command-line entry: python -m toolkit radar|originality|rewrite ..."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from toolkit import __version__
from toolkit.grok import GrokClient, GrokConfig, GrokError
from toolkit.originality.check import check_originality
from toolkit.paths import example
from toolkit.radar.brief import render_brief
from toolkit.radar.fetch import FetchError, fetch_recent, posts_from_json
from toolkit.radar.score import score_posts
from toolkit.rewrite.generate import rewrite_story
from toolkit.rewrite.style import load_style_guide


def _read_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_or_print(text: str, output: str | None) -> int:
    if output:
        out = Path(output)
        out.write_text(text, encoding="utf-8")
        print(f"Wrote {out}", file=sys.stderr)
    print(text, end="" if text.endswith("\n") else "\n")
    return 0


def _live_client(model: str | None) -> GrokClient:
    return GrokClient(GrokConfig.from_env(model=model))


def cmd_radar(args: argparse.Namespace) -> int:
    if args.demo:
        posts = posts_from_json(_read_json(example("radar", "sample_posts.json")))
        canned = _read_json(example("radar", "canned_scores.json"))
        if not isinstance(canned, list):
            raise SystemExit("examples/radar/canned_scores.json must be a list.")
        from toolkit.radar.score import merge_scores

        scored = merge_scores(posts, canned)
        brief = render_brief(
            scored,
            title="Daily topic brief (sample)",
            source_label="bundled sample posts (not live X data)",
            as_of="2026-12-05",
        )
        return _write_or_print(brief, args.output)

    if args.live:
        posts = fetch_recent(args.query or "lang:zh -is:retweet", max_results=args.max_results)
        source_label = f"X API recent search: {args.query or 'lang:zh -is:retweet'}"
    elif args.input:
        posts = posts_from_json(_read_json(Path(args.input)))
        source_label = f"local file {args.input}"
    else:
        print("Provide --demo, --input FILE, or --live.", file=sys.stderr)
        return 2

    if not posts:
        print("No posts to score.", file=sys.stderr)
        return 1

    scored = score_posts(posts, _live_client(args.model))
    brief = render_brief(scored, source_label=source_label)
    return _write_or_print(brief, args.output)


def cmd_originality(args: argparse.Namespace) -> int:
    if args.demo:
        draft = example("originality", "sample_draft.txt").read_text(encoding="utf-8")
        archive = _read_json(example("originality", "sample_archive.json"))
        notes = example("originality", "sample_source_notes.txt").read_text(encoding="utf-8")
        canned = _read_json(example("originality", "canned_judgment.json"))
        if not isinstance(archive, list) or not isinstance(canned, dict):
            raise SystemExit("Demo originality files are missing or the wrong shape.")
        result = check_originality(
            draft,
            archive,
            source_notes=notes,
            canned_judgment=canned,
            source_label="bundled sample draft (invented, not a real post)",
        )
        return _write_or_print(result["report"], args.output)

    if not args.draft:
        print("Provide --demo or --draft FILE.", file=sys.stderr)
        return 2
    draft = Path(args.draft).read_text(encoding="utf-8")
    archive: list = []
    if args.archive:
        payload = _read_json(Path(args.archive))
        archive = payload if isinstance(payload, list) else payload.get("posts") or []
    notes = ""
    if args.source_notes:
        notes_path = Path(args.source_notes)
        notes = notes_path.read_text(encoding="utf-8") if notes_path.exists() else args.source_notes

    result = check_originality(
        draft,
        archive,
        source_notes=notes,
        client=None if args.local_only else _live_client(args.model),
        source_label=f"local draft {args.draft}",
    )
    return _write_or_print(result["report"], args.output)


def cmd_rewrite(args: argparse.Namespace) -> int:
    if args.demo:
        guide = load_style_guide(args.style)
        story = example("rewrite", "sample_story.txt").read_text(encoding="utf-8")
        canned = _read_json(example("rewrite", "canned_variants.json"))
        variants = canned.get("variants") if isinstance(canned, dict) else canned
        if not isinstance(variants, list):
            raise SystemExit("examples/rewrite/canned_variants.json must list variants.")
        result = rewrite_story(
            story,
            guide,
            canned_variants=variants,
            source_label="bundled sample story (invented, not a real post)",
        )
        return _write_or_print(result["report"], args.output)

    if not args.story:
        print("Provide --demo or --story FILE.", file=sys.stderr)
        return 2
    guide = load_style_guide(args.style)
    story = Path(args.story).read_text(encoding="utf-8")
    result = rewrite_story(
        story,
        guide,
        client=_live_client(args.model),
        variant_count=args.variants,
        source_label=f"local story {args.story}",
    )
    return _write_or_print(result["report"], args.output)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m toolkit",
        description=(
            "Read-only, draft-only Grok toolkit: daily topic radar, "
            "originality self-check, and spoken-Chinese rewrite drafts. "
            "Never posts."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    radar = sub.add_parser("radar", help="Score posts and write a Markdown topic brief.")
    radar.add_argument("--demo", action="store_true", help="Run offline with bundled samples.")
    radar.add_argument("--input", help="JSON file of posts (list or {\"posts\": [...]}).")
    radar.add_argument("--live", action="store_true", help="Fetch recent posts via the X API (read-only).")
    radar.add_argument("--query", help="X recent-search query for --live.")
    radar.add_argument("--max-results", type=int, default=20)
    radar.add_argument("--model", help="Override XAI_MODEL for live scoring.")
    radar.add_argument("-o", "--output", help="Write the brief to a file as well as stdout.")
    radar.set_defaults(func=cmd_radar)

    orig = sub.add_parser("originality", help="Pre-post originality / reused-content self-check.")
    orig.add_argument("--demo", action="store_true", help="Run offline with bundled samples.")
    orig.add_argument("--draft", help="Path to the draft text file.")
    orig.add_argument("--archive", help="JSON list of your own past posts.")
    orig.add_argument("--source-notes", help="Path or inline notes about image/video sources.")
    orig.add_argument("--local-only", action="store_true", help="Skip the Grok judgment; use local checks only.")
    orig.add_argument("--model", help="Override XAI_MODEL for live judgment.")
    orig.add_argument("-o", "--output", help="Write the report to a file as well as stdout.")
    orig.set_defaults(func=cmd_originality)

    rewrite = sub.add_parser("rewrite", help="Rewrite a dictated story into spoken-Chinese drafts.")
    rewrite.add_argument("--demo", action="store_true", help="Run offline with bundled samples.")
    rewrite.add_argument("--story", help="Path to the dictated story.")
    rewrite.add_argument("--style", help="YAML or Markdown style guide (default: built-in).")
    rewrite.add_argument("--variants", type=int, default=3, help="Number of hook variants in live mode.")
    rewrite.add_argument("--model", help="Override XAI_MODEL for live rewrites.")
    rewrite.add_argument("-o", "--output", help="Write the drafts to a file as well as stdout.")
    rewrite.set_defaults(func=cmd_rewrite)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (GrokError, FetchError, OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
