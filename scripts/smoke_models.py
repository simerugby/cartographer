#!/usr/bin/env python3
"""Model gate (SPEC §13): confirm the configured Gemini model strings resolve on Vertex.

DAY-1 FINDING (2026-06-22, re-runnable below). SPEC §4 pinned `gemini-3.1-pro` (reason/draft) and
`gemini-3.1-flash-lite` (classify/judge/screen). Live Vertex smoke-test in project
`your-gcp-project` showed:
  - `gemini-3.1-pro`        -> 404 NOT_FOUND on us-central1 AND global (model unavailable).
  - `gemini-3.1-flash-lite` -> 404 on us-central1, PASS only on the `global` endpoint.
  - `gemini-2.5-pro` / `gemini-2.5-flash-lite` -> PASS in EU regions.
CONSTRAINT (user, 2026-06-22): EU locations only (data residency) — overrides us-central1.
EU region scan: both models PASS in europe-west1/west4/west9/southwest1/north1; 404 in
europe-west2/west3 and the `eu` multi-region.
DECISION (decision-log.md): lock `gemini-2.5-pro` + `gemini-2.5-flash-lite` in `europe-west1`
(Belgium) — verified live, full Cloud Run+Vertex support, single region == deploy region. The
reasoning tier had to drop 3.1->2.5 regardless (no 3.1 pro exists anywhere). This script stays the
ongoing re-runnable gate; if a model regresses it goes RED.

Auth: keyless Vertex ADC. Defaults below match the locked deploy config.
Run:  cartographer/.venv/Scripts/python.exe cartographer/scripts/smoke_models.py
"""
from __future__ import annotations

import os

# LOCKED, live-verified model ids (europe-west1). See the day-1 finding above + decision-log.md.
# (The original SPEC §4 strings gemini-3.1-pro / gemini-3.1-flash-lite 404 on Vertex — see docstring.)
LOCKED_MODELS = ["gemini-2.5-pro", "gemini-2.5-flash-lite"]


def _client():
    os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "TRUE")
    os.environ.setdefault("GOOGLE_CLOUD_PROJECT", "your-gcp-project")
    os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "europe-west1")
    from google import genai
    return genai.Client(
        vertexai=True,
        project=os.environ["GOOGLE_CLOUD_PROJECT"],
        location=os.environ["GOOGLE_CLOUD_LOCATION"],
    )


def _probe(client, model: str) -> tuple[bool, str]:
    try:
        resp = client.models.generate_content(model=model, contents="Reply with the single word: pong")
        text = (resp.text or "").strip().replace("\n", " ")
        return True, text[:60]
    except Exception as e:  # noqa: BLE001 — report any failure verbatim
        return False, f"{type(e).__name__}: {str(e)[:160]}"


def main() -> int:
    client = _client()
    proj = os.environ["GOOGLE_CLOUD_PROJECT"]
    loc = os.environ["GOOGLE_CLOUD_LOCATION"]
    print(f"Vertex ADC · project={proj} · location={loc}\n")

    print("== Locked models (must pass) ==")
    ok_all = True
    for m in LOCKED_MODELS:
        ok, detail = _probe(client, m)
        ok_all &= ok
        print(f"  [{'PASS' if ok else 'FAIL'}] {m:24} -> {detail}")

    print(f"\nMODEL GATE: {'GREEN — locked models verified' if ok_all else 'RED — a locked model regressed; find a replacement and update decision-log.md'}")
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
