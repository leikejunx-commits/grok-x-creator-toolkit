import os

import pytest

from toolkit.cli import main


def test_demo_does_not_need_api_keys(monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    monkeypatch.delenv("X_BEARER_TOKEN", raising=False)
    for command in ("radar", "originality", "rewrite"):
        assert main([command, "--demo"]) == 0


def test_radar_demo_output(capsys, monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    assert main(["radar", "--demo"]) == 0
    out = capsys.readouterr().out
    assert "Daily topic brief (sample)" in out
    assert "example.com/x/status/sample-1001" in out
    assert "sample-author-a" in out
    assert "Posts scored: 8" in out
    assert "8.7" in out


def test_originality_demo_output(capsys, monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    assert main(["originality", "--demo"]) == 0
    out = capsys.readouterr().out
    assert "Originality self-check" in out
    assert "Risk: HIGH" in out
    assert "sample-past-03" in out
    assert "detector-evasion" not in out.lower() or "not a detector-evasion" in out.lower()


def test_rewrite_demo_output(capsys, monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    assert main(["rewrite", "--demo"]) == 0
    out = capsys.readouterr().out
    assert "Rewrite drafts" in out
    assert "我有个朋友" in out
    assert "Variants" in out
    assert out.count("### ") >= 3


def test_missing_input_returns_usage_error():
    assert main(["radar"]) == 2
    assert main(["originality"]) == 2
    assert main(["rewrite"]) == 2
