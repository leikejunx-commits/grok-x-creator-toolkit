"""Minimal OpenAI-compatible client for the xAI Grok API.

Demo mode never instantiates a live client and never opens a network connection.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Any

DEFAULT_BASE_URL = "https://api.x.ai/v1"
DEFAULT_MODEL = "grok-4"


class GrokError(RuntimeError):
    """Raised when the live API is missing, unreachable, or returns bad JSON."""


@dataclass
class GrokConfig:
    api_key: str
    base_url: str = DEFAULT_BASE_URL
    model: str = DEFAULT_MODEL
    timeout: float = 60.0

    @classmethod
    def from_env(cls, model: str | None = None) -> "GrokConfig":
        api_key = os.environ.get("XAI_API_KEY", "").strip()
        if not api_key:
            raise GrokError(
                "XAI_API_KEY is not set. Export it to use live mode, "
                "or pass --demo to run offline with bundled samples."
            )
        return cls(
            api_key=api_key,
            base_url=os.environ.get("XAI_API_BASE", DEFAULT_BASE_URL).rstrip("/"),
            model=model or os.environ.get("XAI_MODEL", DEFAULT_MODEL),
        )


class GrokClient:
    """Live chat-completions client. Returns parsed JSON objects."""

    def __init__(self, config: GrokConfig):
        self.config = config

    def complete_json(self, system: str, user: str) -> Any:
        payload = {
            "model": self.config.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.3,
        }
        url = f"{self.config.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }
        import httpx

        try:
            response = httpx.post(
                url, headers=headers, json=payload, timeout=self.config.timeout
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise GrokError(f"Grok API request failed: {exc}") from exc

        try:
            body = response.json()
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, ValueError) as exc:
            raise GrokError(f"Unexpected Grok API response shape: {exc}") from exc

        return parse_json_content(content)


def parse_json_content(content: str) -> Any:
    """Parse a JSON object or array, including when wrapped in a markdown fence."""
    text = content.strip()
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fenced:
        text = fenced.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start_obj, end_obj = text.find("{"), text.rfind("}")
        start_arr, end_arr = text.find("["), text.rfind("]")
        candidates = []
        if start_obj != -1 and end_obj > start_obj:
            candidates.append(text[start_obj : end_obj + 1])
        if start_arr != -1 and end_arr > start_arr:
            candidates.append(text[start_arr : end_arr + 1])
        for chunk in candidates:
            try:
                return json.loads(chunk)
            except json.JSONDecodeError:
                continue
        raise GrokError("Model reply was not valid JSON.")
