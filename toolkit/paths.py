"""Resolve repo and example paths without depending on the working directory."""

from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_DIR.parent
EXAMPLES_DIR = REPO_ROOT / "examples"
DOCS_DIR = REPO_ROOT / "docs"
DEFAULT_STYLE_GUIDE = PACKAGE_DIR / "rewrite" / "style-guide.yaml"


def example(*parts: str) -> Path:
    return EXAMPLES_DIR.joinpath(*parts)
