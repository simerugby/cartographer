"""Locked runtime config — the single source of truth.

Values verified live on 2026-06-22 (see the design/decision notes and
`scripts/smoke_models.py`). The SPEC's `gemini-3.1-*` strings 404 on Vertex; EU-only region.
"""
from __future__ import annotations

import os

# Models (live-verified on Vertex `europe-west1`).
MODEL_PRO = "gemini-2.5-pro"          # reason / draft
MODEL_LITE = "gemini-2.5-flash-lite"  # classify / judge / screen

# Vertex / region (EU-only data-residency constraint).
PROJECT = os.environ.get("GOOGLE_CLOUD_PROJECT", "your-gcp-project")
LOCATION = os.environ.get("GOOGLE_CLOUD_LOCATION", "europe-west1")
USE_VERTEXAI = os.environ.get("GOOGLE_GENAI_USE_VERTEXAI", "TRUE")

# LLM mode: "cached" (default — denial-of-wallet hot path, no live LLM) | "live" | "hybrid".
LLM_MODE = os.environ.get("CARTOGRAPHER_LLM_MODE", "cached")
# Hybrid live-call budget per instance (denial-of-wallet cap on cache-miss -> live fallback).
# NOTE: per-process + resets on cold start -> a per-INSTANCE backstop, NOT a real per-user cap. The
# real wallet circuit-breaker is the GCP billing budget (a required precondition for any deployed-live).
MAX_LIVE_CALLS = int(os.environ.get("CARTOGRAPHER_MAX_LIVE_CALLS", "40"))
# Live-path safety caps (denial-of-wallet + prompt-injection bounds).
MAX_QUESTION_CHARS = int(os.environ.get("CARTOGRAPHER_MAX_QUESTION_CHARS", "2000"))   # reject before any spend
# gemini-2.5 "thinking" tokens are charged against max_output_tokens, so a tight cap (1024) let the
# model think (~1200 tokens) and then TRUNCATE the JSON mid-string -> "malformed draft"/empty advisory.
# Give thinking + a full JSON answer room (verified: ~1300 think + ~450 JSON fits well under this).
MAX_OUTPUT_TOKENS = int(os.environ.get("CARTOGRAPHER_MAX_OUTPUT_TOKENS", "4096"))     # cap live output
LIVE_RATE_LIMIT = int(os.environ.get("CARTOGRAPHER_LIVE_RATE_LIMIT", "10"))           # live asks / window / identity
LIVE_RATE_WINDOW_S = int(os.environ.get("CARTOGRAPHER_LIVE_RATE_WINDOW_S", "600"))
