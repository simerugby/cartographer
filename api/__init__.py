"""Cartographer FastAPI app (D5) — same-origin API + SPA host.

Serves the pipeline's CACHED answers (no live LLM on the judged path — denial-of-wallet), the
bus-factor gap report, the pre-baked repo graph, and cited source for the citation-jump. A plain
FastAPI app (not ADK's get_fast_api_app), so the `web=False` route-shadowing gotcha does not apply.
"""
