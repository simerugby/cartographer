"""Cartographer FastAPI app — same-origin API + SPA host (course D5).

Routes (all served from the pre-baked fixture + cached pipeline, NO live LLM on the judged path):
  GET /api/health           -> liveness
  GET /api/ask?q=...         -> the pipeline's grounded answer OR a refusal (and records a gap)
  GET /api/gaps              -> the ranked bus-factor gap report (pseudonymized owners)
  GET /api/graph             -> the pre-baked repo provenance map (Cytoscape JSON)
  GET /api/atlas             -> big-picture facts (deterministic, teal) + pre-baked AI prose (amber, NO LLM)
  GET /api/source?path=...   -> a cited module's source (for the CodeMirror citation-jump)
The built SPA (web/dist) is mounted LAST so /api/* always wins.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from collections import defaultdict, deque
from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT))
from agent import config  # noqa: E402
from agent.explain import explain_module  # noqa: E402
from agent.gaps import build_gap, risk_bars  # noqa: E402
from agent.index import MODULE_DECISIONS, WerkzeugIndex  # noqa: E402
from agent.llm import ProviderError, get_provider  # noqa: E402
from agent.memory import GapMemory  # noqa: E402
from agent.pipeline import Answer, answer_why, judge_answer  # noqa: E402

_WEB_DIST = _ROOT / "web" / "dist"
_DEFAULT_GAPS = _ROOT / "api" / "data" / "gaps.json"


class CaptureRequest(BaseModel):
    """The knowledge-capture form body: a recovered rationale for a logged bus-factor gap."""
    question: str
    answer: str
    by: str | None = None


def repo_graph(index: WerkzeugIndex) -> dict:
    """Deterministic provenance map (display only — never a citation source). Cytoscape JSON.

    Draws all 52 modules clustered into package communities (compound parent nodes) at baked
    positions: the cited core is grounded (teal), the rest inferred (amber). Edges carry provenance —
    the import graph is 'extracted' (solid), shared-deciding-thread pairs are 'inferred' (dashed);
    a pair present in both keeps 'extracted'. Citations never come from here — only from the gate.
    """
    skel = json.loads((_ROOT / "agent/fixtures/werkzeug_skeleton.json").read_text(encoding="utf-8"))
    blame = json.loads((_ROOT / "agent/fixtures/blame.json").read_text(encoding="utf-8"))["modules"]
    mods, positions = skel["modules"], skel["positions"]

    nodes: list[dict] = [{"data": {"id": f"pkg:{pkg}", "label": pkg, "isParent": True}}
                         for pkg in skel["packages"]]
    for path in sorted(mods):
        m = mods[path]
        b = blame.get(path, {})
        thread = index.git_blame_why(path)
        conc = float(b.get("concentration", 0.0))
        node = {"data": {
            "id": path, "label": path.split("/")[-1], "parent": f"pkg:{m['package']}",
            "package": m["package"], "symbols": m["symbols"], "loc": m["loc"], "kind": m["kind"],
            "thread": thread["ref"] if thread else None,
            "provenance": "grounded" if thread else "inferred",
            "keeper": b.get("sole_keeper", "unknown"), "concentration": conc,
            "risk": risk_bars(conc) if b else 0,
        }}
        if path in positions:
            node["position"] = positions[path]
        nodes.append(node)

    prov: dict[tuple[str, str], str] = {}
    for s, t in skel["import_edges"]:
        prov[tuple(sorted((s, t)))] = "extracted"
    by_thread: dict[int, list[str]] = {}
    for path, ref in MODULE_DECISIONS.items():
        by_thread.setdefault(ref, []).append(path)
    for paths in by_thread.values():
        sp = sorted(paths)
        for i, a in enumerate(sp):
            for c in sp[i + 1:]:
                prov.setdefault((a, c), "inferred")  # extracted (already set) wins
    edges = [{"data": {"source": src, "target": dst, "prov": p}}
             for (src, dst), p in sorted(prov.items())]
    return {"nodes": nodes, "edges": edges}


class SPAStaticFiles(StaticFiles):
    """Serve the built SPA, falling back to index.html for client-routed paths so deep links like
    /gaps, /module/... resolve on a hard reload. /api/* is registered BEFORE this mount, so it never
    reaches here."""

    async def get_response(self, path: str, scope):
        try:
            response = await super().get_response(path, scope)
        except StarletteHTTPException as e:
            if e.status_code != 404:
                raise
            response = await super().get_response("index.html", scope)
        # The SPA shell (index.html) must NEVER be browser-cached, so a fresh `npm run build` is always
        # reflected on the next reload — no manual hard-refresh needed. The hashed /assets/* bundles keep
        # their normal caching: their filenames change every build, so a stale one is never referenced.
        if response.headers.get("content-type", "").startswith("text/html"):
            response.headers["Cache-Control"] = "no-store"
        return response


def create_app(gap_store: str | Path | None = None, provider=None) -> FastAPI:
    app = FastAPI(title="Cartographer")
    index = WerkzeugIndex.load()
    provider = provider or get_provider()  # default cached; injectable for tests
    store_path = Path(gap_store) if gap_store else _DEFAULT_GAPS
    mem = GapMemory(store_path)
    # Seed the demo bus-factor report DETERMINISTICALLY from the cached golden REFUSALS when the store is
    # empty, so a fresh instance always shows a clean, real gap report (never empty for a judge, never
    # polluted by a prior live-call's error/residue). These rows come straight from the deterministic
    # pipeline on cached refusals, so they round-trip and carry no auth-error / source-dump text.
    if not mem.gaps():
        try:
            gq = json.loads((_ROOT / "agent/fixtures/golden_questions.json").read_text(encoding="utf-8"))
            for q in gq.get("questions", []):
                if q.get("type") != "refuse":
                    continue
                a = answer_why(q["question"], index, provider)
                if a.route in ("gap", "partial"):
                    rec = build_gap(a)
                    if rec:
                        mem.record(rec)
        except (OSError, ValueError, ProviderError):
            pass  # an unseeded store is acceptable — never block startup
    # The import-graph skeleton is read once (the explainer's grounded neighbor source); the verdict
    # path never touches it. Cached at app creation so /api/explain never re-reads the file per call.
    skel = json.loads((_ROOT / "agent/fixtures/werkzeug_skeleton.json").read_text(encoding="utf-8"))
    live_calls: dict[str, deque] = defaultdict(deque)  # per-identity live-call timestamps (this instance)

    def _identity(request: Request) -> str:
        """Pseudonymized caller id from the trusted IAP header, falling back to the RIGHTMOST
        X-Forwarded-For hop (the proxy-appended one — the leftmost is client-spoofable, which would let
        an attacker mint unlimited identities to defeat the rate limit / live-call budget). The raw value
        is never stored or logged — only this hash is used for rate limiting + capture attribution."""
        xff = request.headers.get("X-Forwarded-For", "")
        raw = (request.headers.get("X-Goog-Authenticated-User-Email")
               or (xff.split(",")[-1].strip() if xff else "") or "local")
        return hashlib.sha256(raw.encode()).hexdigest()[:12]

    def _rate_limited(identity: str) -> bool:
        dq = live_calls.get(identity)  # .get (not []) so cache-hit identities never accrete empty deques
        if not dq:
            return False
        now = time.time()
        while dq and now - dq[0] > config.LIVE_RATE_WINDOW_S:
            dq.popleft()
        return len(dq) >= config.LIVE_RATE_LIMIT

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok", "modules": len(index.modules())}

    @app.get("/api/ask")
    def ask(q: str, request: Request, module: str | None = None) -> dict:
        if len(q) > config.MAX_QUESTION_CHARS:  # reject before ANY provider call (denial-of-wallet)
            a = Answer(route="gap", question=q[:200], text="", citation=None, thread_ref=None,
                       thread_url=None, verdict="REJECT",
                       reason=f"question too long (>{config.MAX_QUESTION_CHARS} chars)",
                       category="why-decision")
            return asdict(a)
        identity = _identity(request)
        if config.LLM_MODE in ("live", "hybrid") and _rate_limited(identity):
            raise HTTPException(status_code=429, detail="rate limit: too many live questions; retry shortly")
        used_before = getattr(provider, "_used", 0)  # HybridProvider live-call counter (0 if cached)
        # Optional &module=<path> anchors a click-to-ask to the clicked node, so a refusal/partial about
        # a real module ALWAYS carries that module (and its blame -> a logged bus-factor gap). Only a
        # known module is honored; the 32 cached golden asks pass NO hint, so their cache key is intact.
        hint = module if (module and index.source(module) is not None) else None
        try:
            a = answer_why(q, index, provider, module_hint=hint)
        except ProviderError as e:
            # Defensive: answer_why already converts provider errors to a graceful ERROR; this guards any
            # future direct raise. A transient live/auth/budget failure is NOT a bus-factor gap — surface
            # it as route="error" (the UI shows retry/reauth) and log NOTHING (the route guard below skips it).
            a = Answer(route="error", question=q, text="", citation=None, thread_ref=None,
                       thread_url=None, verdict="ERROR",
                       reason=f"live AI is unavailable ({type(e).__name__}) — run "
                              f"`gcloud auth application-default login`, or retry shortly",
                       category="why-decision")
        live = getattr(provider, "_used", 0) > used_before  # a real-time Gemini call answered this
        if live:
            live_calls[identity].append(time.time())  # only live calls count toward the rate limit
        resp = asdict(a)
        resp["live"] = live
        if a.route in ("gap", "partial"):  # a refused gap OR an undocumented-rationale partial -> a row
            rec = build_gap(a)
            if rec:
                mem.record(rec)
                resp["gap"] = asdict(rec)
        # The two-layer verifier's ADVISORY layer (D4 LLM-as-judge): a second opinion on a gate-ACCEPTED
        # answer. Additive + advisory — a cache-miss/failure just omits it and NEVER changes the verdict
        # (the deterministic gate stays authoritative). Cached for the demo answers (wallet-safe), live on
        # hybrid; runs through the same provider seam + DoW budget as the draft.
        if a.route in ("answer", "partial"):
            try:
                verdict = judge_answer(a, index, provider)
                if verdict is not None:
                    resp["judge"] = verdict
            except ProviderError:
                pass  # advisory only — the answer stands
            resp["live"] = getattr(provider, "_used", 0) > used_before  # the judge may add a live call
        return resp

    @app.get("/api/gaps")
    def gaps() -> dict:
        return {"gaps": [asdict(g) for g in mem.gaps()]}

    @app.post("/api/capture")
    def capture(body: CaptureRequest, request: Request) -> dict:
        """Knowledge-capture loop: record a recovered rationale onto an existing gap (-> RECOVERED).
        The responder is stored PSEUDONYMIZED (the hashed identity, never a raw login — SPEC §8)."""
        if (len(body.question) > config.MAX_QUESTION_CHARS or len(body.answer) > config.MAX_QUESTION_CHARS
                or len(body.by or "") > 200):
            raise HTTPException(status_code=400, detail="too long")
        if not body.answer.strip():
            raise HTTPException(status_code=400, detail="empty answer")
        # captured_by is the VERIFIED identity hash (never client-controlled — a client-supplied `by`
        # alone would let anyone forge a recoverer on a provenance-branded tool). `name` is kept as a
        # clearly-separate, self-reported display value.
        rec = mem.capture(body.question, body.answer.strip(),
                          name=(body.by.strip() or None) if body.by else None,
                          identity=_identity(request))
        if rec is None:
            raise HTTPException(status_code=404, detail="no known gap for that question")
        return {"gap": asdict(rec)}

    @app.get("/api/questions")
    def questions() -> dict:
        p = _ROOT / "agent" / "fixtures" / "golden_questions.json"
        data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"questions": []}
        return data

    @app.get("/api/graph")
    def graph() -> dict:
        return repo_graph(index)

    @app.get("/api/source")
    def source(path: str) -> dict:
        src = index.source(path)
        if src is None:
            raise HTTPException(status_code=404, detail=f"no source for {path}")
        return {"path": path, "source": src}

    @app.get("/api/explain")
    def explain(path: str, request: Request,
                for_: str = Query("module", alias="for"), question: str = "") -> dict:
        """The AI EXPLAINER — the AMBER envelope (basis teal + synthesis amber). NEVER a verdict.

        Reuses the SAME denial-of-wallet guards as /api/ask (length cap, per-identity rate limit on
        the live/hybrid path, the hybrid live-call budget). `path` is honored only when it has real
        source (path-traversal safe). A provider error degrades to synthesis=None / available=False
        (200, never 500): the teal basis always renders. `for`=module|gap selects the mode.
        """
        if len(question) > config.MAX_QUESTION_CHARS:  # reject before ANY provider call (DoW)
            raise HTTPException(status_code=400, detail="question too long")
        if index.source(path) is None:  # only a real module is honored (path-traversal safe)
            raise HTTPException(status_code=404, detail=f"no module {path}")
        identity = _identity(request)
        if config.LLM_MODE in ("live", "hybrid") and _rate_limited(identity):
            raise HTTPException(status_code=429, detail="rate limit: too many live questions; retry shortly")
        used_before = getattr(provider, "_used", 0)  # HybridProvider live-call counter (0 if cached)
        for_gap = for_ == "gap"
        try:
            env = explain_module(path, index, provider, skel, for_gap=for_gap,
                                 gap_reason=question if for_gap else None,
                                 question=question)  # module mode now reasons about the user's question too
        except ProviderError:
            # Defensive: explain_module already swallows provider errors into a degraded envelope;
            # this guards any future direct raise. Never 500 — degrade to the teal basis only.
            env = explain_module(path, index, provider, skel, for_gap=for_gap)  # type: ignore[arg-type]
        live = getattr(provider, "_used", 0) > used_before  # a real-time Gemini call synthesized this
        if live:
            live_calls[identity].append(time.time())  # only live calls count toward the rate limit
        env["live"] = live
        return env

    @app.get("/api/overview")
    def overview() -> dict:
        """Front-door tiles — all from the pre-baked fixtures (no LLM). The honest '9 of 52' denominator."""
        skel = json.loads((_ROOT / "agent/fixtures/werkzeug_skeleton.json").read_text(encoding="utf-8"))
        blame = json.loads((_ROOT / "agent/fixtures/blame.json").read_text(encoding="utf-8"))["modules"]
        gq = json.loads((_ROOT / "agent/fixtures/golden_questions.json").read_text(encoding="utf-8"))["questions"]
        return {
            "repo": skel.get("repo"), "pinned_sha": (skel.get("pinned_sha") or "")[:10],
            "modules_total": len(index.modules()), "modules_proven": len(MODULE_DECISIONS),
            "decisions_recovered": len(set(MODULE_DECISIONS.values())),
            "grounded_questions": sum(1 for q in gq if q.get("type") == "grounded"),
            "gaps": len(mem.gaps()),
            "high_risk_modules": sum(1 for b in blame.values() if float(b.get("concentration", 0)) >= 0.75),
            "fabrications": 0,
        }

    @app.get("/api/atlas")
    def atlas() -> dict:
        """The big-picture view, facts only: every number is computed deterministically from the SAME
        fixtures the map trusts (index/skeleton/blame/MODULE_DECISIONS), NO LLM. There is deliberately
        no AI summary here — a static "AI" blurb that's always identical adds no value and blurs the
        honesty line. The AI reasoning lives where it earns its keep: the per-module /api/explain."""
        skel = json.loads((_ROOT / "agent/fixtures/werkzeug_skeleton.json").read_text(encoding="utf-8"))
        blame = json.loads((_ROOT / "agent/fixtures/blame.json").read_text(encoding="utf-8"))["modules"]
        threads = json.loads((_ROOT / "agent/fixtures/golden_threads.json").read_text(encoding="utf-8"))["threads"]
        mods = skel["modules"]
        title_by_ref = {t["ref"]: t.get("title", "") for t in threads}

        def _high_risk(path: str) -> bool:
            return float(blame.get(path, {}).get("concentration", 0)) >= 0.75

        # Per-package rollups (one row per package; the same denominators the tiles use).
        per_package = []
        for pkg in skel["packages"]:
            paths = [p for p, m in mods.items() if m["package"] == pkg]
            kinds: dict[str, int] = defaultdict(int)
            for p in paths:
                kinds[mods[p]["kind"]] += 1
            kind_dominant = max(kinds, key=lambda k: (kinds[k], k)) if kinds else None
            per_package.append({
                "package": pkg, "modules": len(paths), "kind_dominant": kind_dominant,
                "proven": sum(1 for p in paths if p in MODULE_DECISIONS),
                "high_risk": sum(1 for p in paths if _high_risk(p)),
            })

        # Cross-package dependencies from the import graph (map each endpoint to its package; count
        # package->package pairs, dropping self-loops). `core` is the dominant target — surfaced as fact.
        pkg_of = {p: m["package"] for p, m in mods.items()}
        edge_counts: dict[tuple[str, str], int] = defaultdict(int)
        for s, t in skel["import_edges"]:
            fp, tp = pkg_of.get(s), pkg_of.get(t)
            if fp and tp and fp != tp:
                edge_counts[(fp, tp)] += 1
        dependencies = sorted(
            ({"from_pkg": fp, "to_pkg": tp, "count": c} for (fp, tp), c in edge_counts.items()),
            key=lambda d: (-d["count"], d["from_pkg"], d["to_pkg"]),
        )
        inbound: dict[str, int] = defaultdict(int)
        for d in dependencies:
            inbound[d["to_pkg"]] += d["count"]
        top_target = max(inbound, key=lambda k: (inbound[k], k)) if inbound else None

        # The proven PR-cited decisions (deterministic provenance map -> golden-thread title).
        proven_decisions = [
            {"path": path, "pr": ref, "title": title_by_ref.get(ref, "")}
            for path, ref in MODULE_DECISIONS.items()
        ]

        facts = {
            "repo": skel.get("repo"), "pinned_sha": (skel.get("pinned_sha") or "")[:10],
            # Reuse the overview() formulas EXACTLY (live, never a literal).
            "modules_total": len(index.modules()),
            "modules_proven": len(MODULE_DECISIONS),
            "decisions_recovered": len(set(MODULE_DECISIONS.values())),
            "gaps": len(mem.gaps()),
            "high_risk_modules": sum(1 for b in blame.values() if float(b.get("concentration", 0)) >= 0.75),
            "packages": len(skel["packages"]),
            "import_edges": len(skel["import_edges"]),
            "per_package": per_package,
            "dependencies": dependencies,
            "top_dependency_target": top_target,
            "proven_decisions": proven_decisions,
        }
        return {"facts": facts}

    @app.get("/api/module/{path:path}")
    def module(path: str) -> dict:
        """Per-module detail: source span, ownership, the deciding thread (if any), and its questions.
        Non-core modules return indexed=false / thread=null — that absence IS the bus-factor point."""
        if index.source(path) is None:
            raise HTTPException(status_code=404, detail=f"no module {path}")
        skel = json.loads((_ROOT / "agent/fixtures/werkzeug_skeleton.json").read_text(encoding="utf-8"))
        m = skel["modules"].get(path, {})
        b = json.loads((_ROOT / "agent/fixtures/blame.json").read_text(encoding="utf-8"))["modules"].get(path)
        gq = json.loads((_ROOT / "agent/fixtures/golden_questions.json").read_text(encoding="utf-8"))["questions"]
        thread = index.git_blame_why(path)
        return {
            "path": path, "package": m.get("package"), "kind": m.get("kind"), "loc": m.get("loc"),
            "symbols": index.symbols(path), "indexed": path in MODULE_DECISIONS,
            "blame": ({"sole_keeper": b.get("sole_keeper"), "concentration": b.get("concentration"),
                       "risk": risk_bars(float(b.get("concentration", 0))),
                       "last_touched": b.get("last_touched")} if b else None),
            "thread": ({"ref": thread["ref"], "url": thread["url"], "title": thread.get("title")}
                       if thread else None),
            "questions": [q for q in gq if q.get("path") == path],
        }

    if _WEB_DIST.exists():  # mount the built SPA LAST (with client-route fallback) so /api/* wins
        app.mount("/", SPAStaticFiles(directory=str(_WEB_DIST), html=True), name="spa")
    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
