"""LLM provider seam: cached, live Vertex Gemini, or HYBRID (cache-first + live fallback).

Three modes (CARTOGRAPHER_LLM_MODE):
  - "cached": serve pre-baked answers only; a miss REFUSES (the denial-of-wallet / offline-test path).
  - "live":   always call Vertex Gemini (needs ADC / a Vertex-capable runtime SA).
  - "hybrid": cache-first; on a miss, call live Gemini within a HARD per-process call budget, and
              write the result back to the in-memory cache. This is the "ask anything" path.
The deterministic gate verifies EVERY answer (cached or live), so live answers are grounded-or-refused
exactly like cached ones — the seam never fabricates a verdict.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Protocol

from . import config


def cache_key(model: str, prompt: str) -> str:
    """Deterministic key for a (model, prompt) pair."""
    digest = hashlib.sha256(f"{model}\x00{prompt}".encode()).hexdigest()[:16]
    return f"{model}:{digest}"


def _extract_json(text: str) -> str:
    """Defensively unwrap a JSON payload from a model's text.

    Every prompt in this codebase asks the model for JSON, but Gemini sometimes wraps it in a
    ```json ... ``` markdown fence (or adds stray prose), which makes `json.loads` fail — surfacing
    as a "malformed draft" / an empty advisory. We force `response_mime_type=application/json` on the
    live call (so this is usually a no-op), and strip a fence / slice to the outermost {...} here as a
    belt-and-suspenders fallback. Returns the original text unchanged if no JSON object is found.
    """
    s = text.strip()
    if s.startswith("```"):
        s = s[3:]
        if s[:4].lower() == "json":
            s = s[4:]
        end = s.rfind("```")
        if end != -1:
            s = s[:end]
        s = s.strip()
    # Slice to the outermost {...} so leading AND trailing prose are both dropped. If there is no
    # object at all, return the text unchanged so the caller's json.loads still raises (not silently
    # "fixed") — a truly malformed response must still degrade to a graceful refusal.
    start, stop = s.find("{"), s.rfind("}")
    if start != -1 and stop > start:
        s = s[start : stop + 1]
    return s


class LlmProvider(Protocol):
    def generate(self, model: str, prompt: str) -> str: ...


class ProviderError(Exception):
    """Base for seam errors the serving layer turns into a graceful refusal (never a 500)."""


class CacheMiss(ProviderError, KeyError):
    """Raised when the cached provider has no pre-baked answer (it never fabricates)."""


class BudgetExceeded(ProviderError):
    """Raised when the hybrid live-call budget is exhausted (denial-of-wallet cap)."""


class LiveError(ProviderError):
    """Raised when a live Vertex call fails (auth/network/quota) — surfaced as a refusal."""


class CachedProvider:
    """Serves pre-baked responses keyed by (model, prompt). No network. Refuses on miss."""

    def __init__(self, cache: dict[str, str]):
        self._cache = cache

    @classmethod
    def from_file(cls, path: str | Path) -> CachedProvider:
        p = Path(path)
        data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        return cls(data)

    def generate(self, model: str, prompt: str) -> str:
        key = cache_key(model, prompt)
        if key not in self._cache:
            raise CacheMiss(f"no cached response for {key}; cached mode serves pre-baked answers only")
        return self._cache[key]


class LiveProvider:
    """Calls Vertex Gemini via google-genai + keyless ADC. Constructed lazily (needs creds)."""

    def __init__(self) -> None:
        from google import genai

        # vertexai=True forces Vertex mode explicitly (keyless ADC); no env juggling needed.
        self._client = genai.Client(vertexai=True, project=config.PROJECT, location=config.LOCATION)

    def generate(self, model: str, prompt: str) -> str:
        from google.genai import types
        try:
            resp = self._client.models.generate_content(
                model=model, contents=prompt,
                config=types.GenerateContentConfig(
                    # Every prompt asks for JSON -> force JSON output so the model can't wrap it in a
                    # ```json fence (which made json.loads fail -> "malformed draft" + empty advisory).
                    response_mime_type="application/json",
                    max_output_tokens=config.MAX_OUTPUT_TOKENS, temperature=0))  # bounded spend, deterministic
            return _extract_json(resp.text or "")  # defensive: strip any stray fence/prose anyway
        except Exception as e:  # noqa: BLE001 — surface any live failure as a graceful refusal
            raise LiveError(f"live Gemini call failed: {type(e).__name__}: {str(e)[:200]}") from e


class HybridProvider:
    """Cache-first; on a miss, call live Gemini within a hard per-process budget, then cache it.

    The budget is the denial-of-wallet cap (default config.MAX_LIVE_CALLS). `live` is injectable for
    testing; in production it lazily constructs a LiveProvider (so cache hits never need creds).
    """

    def __init__(self, cache: dict[str, str], max_live_calls: int, live: LlmProvider | None = None):
        self._cache = cache
        self._max = max_live_calls
        self._used = 0
        self._live = live

    @classmethod
    def from_file(cls, path: str | Path, max_live_calls: int) -> HybridProvider:
        p = Path(path)
        data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        return cls(data, max_live_calls)

    def generate(self, model: str, prompt: str) -> str:
        key = cache_key(model, prompt)
        if key in self._cache:
            return self._cache[key]
        if self._used >= self._max:
            raise BudgetExceeded(f"live-call budget ({self._max}) reached for this instance")
        if self._live is None:
            self._live = LiveProvider()
        self._used += 1
        resp = self._live.generate(model, prompt)
        self._cache[key] = resp  # write-through: repeats within this instance are free
        return resp


def default_cache_path() -> Path:
    return Path(__file__).resolve().parent / "llm_cache.json"


def get_provider(mode: str | None = None, cache_path: str | Path | None = None) -> LlmProvider:
    """Factory by mode: 'live' -> Vertex; 'hybrid' -> cache + live fallback; else -> the pre-baked cache."""
    mode = mode or config.LLM_MODE
    if mode == "live":
        return LiveProvider()
    if mode == "hybrid":
        return HybridProvider.from_file(cache_path or default_cache_path(), config.MAX_LIVE_CALLS)
    return CachedProvider.from_file(cache_path or default_cache_path())
