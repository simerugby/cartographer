#!/usr/bin/env python3
"""Seed the demo LLM cache (the denial-of-wallet hot path) for the golden questions + the explainer.

Two halves:
  1. The pipeline's classify + draft responses (the verdict path) for the GOLDEN demo questions,
     keyed by the EXACT prompts the pipeline builds, so `answer_why(q, CachedProvider)` runs with no
     live LLM. The verdict is still the deterministic gate at runtime — caching only fixes the LLM's
     prose/claim, not the accept/refuse decision.
  2. The AI EXPLAINER's amber synthesis (module mode + gap/way-forward mode) for the 9
     MODULE_DECISIONS modules, keyed by cache_key(MODEL_PRO, explain/way_forward prompt). This is the
     SEPARATE-prompt path (separate cache keys) — it never touches the 32 cached /ask answers.

BUILD-TIME HONESTY CHECK (half 2): before writing, every baked module's grounded basis is verified
the way the gate verifies a claim — each import-graph neighbor referenced in basis must be a real
edge, and each cited deciding PR must be a real golden thread. The hand-authored synthesis prose is
asserted CITATION-FREE (no file:line / *.py / PR # / src/werkzeug path).

Re-run after changing prompts. Hand-authored responses are our curated demo data.

Usage:  cartographer/.venv/Scripts/python.exe cartographer/scripts/seed_demo_cache.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent import config  # noqa: E402
from agent.explain import explain_prompt, import_neighbors, way_forward_prompt  # noqa: E402
from agent.index import MODULE_DECISIONS, WerkzeugIndex  # noqa: E402
from agent.judge import judge_prompt  # noqa: E402
from agent.llm import CachedProvider, cache_key, default_cache_path  # noqa: E402
from agent.pipeline import answer_why, classify_prompt, draft_prompt, retrieve  # noqa: E402

_ROOT = Path(__file__).resolve().parents[1]

# Golden demo questions. The grounded claim cites a symbol whose span REALLY uses the evidence
# (honesty is enforced by the gate at runtime); the refusal cites an ungrounded token on purpose.
GOLDEN = [
    {
        "q": "Why does werkzeug.local use ContextVars instead of thread-local storage?",
        "category": "why-decision",
        "draft": {
            "answer": "Werkzeug's locals are built on ContextVars so coroutines sharing one thread "
                      "get isolated state; PR #1778 switched off thread/greenlet locals for asyncio.",
            "path": "src/werkzeug/local.py", "symbol": "Local", "evidence": ["ContextVar"],
        },
    },
    {
        "q": "Why does werkzeug.local depend on Redis for storage?",
        "category": "why-decision",
        "draft": {
            "answer": "It does not. No code in werkzeug.local references Redis, so this cannot be "
                      "grounded in the source.",
            "path": "src/werkzeug/local.py", "symbol": "Local", "evidence": ["Redis"],
        },
    },
    {
        # The third honesty class: gate-ACCEPT (the mechanism IS in the code) but NO PR/issue thread
        # records the rationale -> an honest amber PARTIAL, not a confident guess. headers.py has no
        # deciding thread (see test_partial_route_for_grounded_but_threadless_module).
        "q": "Why is EnvironHeaders built this way?",
        "category": "why-decision",
        "draft": {
            "answer": "EnvironHeaders adapts a WSGI environ to the Headers read interface.",
            "path": "src/werkzeug/datastructures/headers.py", "symbol": "EnvironHeaders",
            "evidence": ["BadRequestKeyError", "EnvironHeaders", "Headers"],
        },
    },
]

# AI EXPLAINER demo synthesis — module mode. Hand-authored, CITATION-FREE prose for each of the 9
# MODULE_DECISIONS modules. Keyed below by cache_key(MODEL_PRO, explain_prompt(path, basis)). Each
# entry is a reasoned HYPOTHESIS answering "why is this module built this way / what role does it
# play" (likely_answer + supporting reasoning + open questions + confidence) — inference, NOT proof.
# The prose names NO file/line/PR/path; those facts live in the teal basis, rendered separately.
EXPLAIN: dict[str, dict] = {
    "src/werkzeug/local.py": {
        "likely_answer": "Most likely it exists to give each in-flight request and each async task "
                         "its own copy of 'global' state, because the rest of the stack wants to "
                         "read ambient context like the current request without threading it "
                         "through every call. It reads as the isolation seam the framework leans "
                         "on, built to keep concurrent requests from leaking state into each other.",
        "reasoning": "It is imported by the core plumbing and sits beneath the request and response "
                     "objects, which only makes sense if its job is per-request, per-task isolation "
                     "rather than ordinary shared storage.",
        "open_questions": [
            "Which downstream frameworks still rely on the legacy fallback path, and can it be "
            "removed safely?",
            "How is correct isolation validated under green-thread and async runtimes in CI?",
        ],
        "confidence": "medium",
    },
    "src/werkzeug/formparser.py": {
        "likely_answer": "Most likely it is the untrusted-input gateway that turns raw request "
                         "bodies into structured form fields and uploaded files, because everything "
                         "above it expects ready-to-use values rather than raw bytes. Its memory "
                         "and field limits read like deliberate denial-of-service guards, so its "
                         "real role is to absorb hostile or oversized uploads safely before they "
                         "reach application code.",
        "reasoning": "It sits directly on the network-input boundary and feeds the request wrapper, "
                     "which is exactly where size and count limits have to live to protect the "
                     "whole stack.",
        "open_questions": [
            "What are the chosen default limits tuned against, and who owns revisiting them?",
            "How does it degrade when a client streams a body far larger than configured limits?",
        ],
        "confidence": "medium",
    },
    "src/werkzeug/sansio/multipart.py": {
        "likely_answer": "Most likely it is kept as a pure, I/O-free state machine so both the "
                         "synchronous server and async frameworks can share one audited multipart "
                         "decoder instead of each maintaining its own. Separating parsing from "
                         "reading lets the same battle-tested logic be driven by very different "
                         "callers.",
        "reasoning": "It owns no sockets or files and is consumed by the higher form parser, which "
                     "is the standard shape of a sans-I/O protocol core meant to be reused across "
                     "runtimes.",
        "open_questions": [
            "Which edge cases of the historical encoding behavior are intentionally unsupported?",
            "How is parity with the streaming caller kept as the state machine evolves?",
        ],
        "confidence": "medium",
    },
    "src/werkzeug/routing/rules.py": {
        "likely_answer": "Most likely each URL rule is compiled into a specialized builder so that "
                         "turning endpoint arguments back into URLs is fast, because URL building "
                         "runs on essentially every rendered page. The extra compile-time "
                         "complexity is a deliberate trade for per-request speed on a hot path.",
        "reasoning": "It is consumed by the routing map on every match-and-build cycle, so paying "
                     "once to compile a fast builder pays off across millions of later calls.",
        "open_questions": [
            "What is the maintenance cost of the compiled builder versus a simpler approach?",
            "Which converter behaviors are load-bearing for backward compatibility?",
        ],
        "confidence": "medium",
    },
    "src/werkzeug/routing/map.py": {
        "likely_answer": "Most likely it is the routing brain that holds the full rule collection "
                         "and binds it to each request environment to decide which endpoint, host, "
                         "and subdomain handle the traffic. Because the dispatcher consults it on "
                         "every request, its host and subdomain logic is built to settle which "
                         "application even sees a request before any view runs.",
        "reasoning": "It aggregates the individual rules and is the single thing the dispatcher "
                     "calls per request, which is why host and subdomain matching is concentrated "
                     "here rather than in the rules.",
        "open_questions": [
            "How should subdomain and host matching behave for hosts outside the configured name?",
            "Where is the boundary between framework-level and library-level routing config?",
        ],
        "confidence": "medium",
    },
    "src/werkzeug/datastructures/structures.py": {
        "likely_answer": "Most likely these multi-value and immutable mapping types exist so "
                         "headers, form data, and query arguments can model real HTTP semantics "
                         "such as repeated keys and read-only views that a plain dict cannot. "
                         "Because they are returned across the public API, their ordering and "
                         "mutability rules are effectively a contract many applications depend on.",
        "reasoning": "They are returned by the request wrapper and the form parser, so their "
                     "behavior leaks into user code everywhere, which is why the guarantees are "
                     "deliberately conservative.",
        "open_questions": [
            "Which callers still depend on the stricter ordering that was deprecated?",
            "What is the migration path for code relying on the removed ordered variant?",
        ],
        "confidence": "low",
    },
    "src/werkzeug/wrappers/request.py": {
        "likely_answer": "Most likely it is the convenience front door that wraps the raw request "
                         "environment into one object exposing form, args, files, and headers, "
                         "because application code should not parse the environment by hand. Since "
                         "it is the first thing app code touches, its parsing defaults effectively "
                         "set the security posture for everything downstream.",
        "reasoning": "It composes the form parser and the data structures and is imported broadly "
                     "by applications, so its defaults propagate to every app that never tunes them.",
        "open_questions": [
            "Are the safe defaults strict enough for beginner apps that never tune them?",
            "How are limit changes communicated so they don't silently break existing deployments?",
        ],
        "confidence": "medium",
    },
    "src/werkzeug/serving.py": {
        "likely_answer": "Most likely it is a development-only server whose real job is to translate "
                         "platform and runtime quirks into a stable local-iteration experience, "
                         "complete with auto-reload and TLS for testing. Because it wraps the "
                         "standard library so closely, it is intentionally not a production "
                         "server — its value is developer ergonomics, not throughput.",
        "reasoning": "It leans on the standard library's server and adds reload and TLS "
                     "conveniences, which is the shape of a tool meant for local development rather "
                     "than serving real traffic.",
        "open_questions": [
            "Which runtime and TLS combinations are known to misbehave and only handled defensively?",
            "How is it kept clearly out of scope as a production server?",
        ],
        "confidence": "low",
    },
    "src/werkzeug/urls.py": {
        "likely_answer": "Most likely the URL and IRI handling is centralized here precisely "
                         "because subtle encoding mistakes can mislead browsers, so concentrating "
                         "the rules in one place keeps every redirect and location header "
                         "consistently valid and safe. Correctness here has a direct security "
                         "impact on every redirect the framework emits.",
        "reasoning": "It is used wherever a location or redirect target is produced, so "
                     "concentrating the encoding rules in one place keeps every caller consistently "
                     "safe.",
        "open_questions": [
            "Which special URL schemes need bespoke handling, and how is that list maintained?",
            "How is behavior kept consistent across the Python versions still supported?",
        ],
        "confidence": "low",
    },
}

# AI EXPLAINER demo synthesis — gap / way-forward mode. For each module, a best-effort HYPOTHESIS
# answering the likely refuse-question, the bus-factor risk in plain language, the SPECIFIC questions
# to ask the person who last worked on it (to recover the lost rationale), and an advisory way
# forward. Keyed by the MODULE_DECISIONS paths (all 9 kept so the seed loop never KeyErrors).
# Citation-free; advisory, not proven.
WAY_FORWARD: dict[str, dict] = {
    "src/werkzeug/local.py": {
        "hypothesis": "Most likely it does not use Redis or any external store at all. The locals "
                      "layer appears to share state only within a single process, isolating each "
                      "request or task in memory using context variables, so cross-process sharing "
                      "was probably never its goal — that would belong to a separate cache or "
                      "session layer, not here.",
        "risk_plain": "Why this part isolates state the way it does was never written down, so the "
                      "reasoning lives only with whoever last worked on it. If they leave, the team "
                      "loses the ability to safely change the isolation behavior or explain why no "
                      "external store is involved.",
        "capture_questions": [
            "Was a cross-process or external store ever considered here, and why was in-process "
            "isolation chosen instead?",
            "Which downstream frameworks rely on the current isolation guarantees, and what would "
            "break if they changed?",
            "How is correct per-task isolation meant to be validated under async and green-thread "
            "runtimes?",
        ],
        "way_forward": [
            "Interview the last author and record why in-process isolation was chosen over any "
            "shared store.",
            "Write a short decision note beside the code so the rationale travels with future "
            "changes.",
            "Add a focused test that pins the isolation behavior the missing decision protects.",
            "Assign a second maintainer to the area so ownership is no longer a single point of "
            "failure.",
        ],
    },
    "src/werkzeug/formparser.py": {
        "hypothesis": "Most likely it does not use asynchronous awaiting internally at all. The form "
                      "parser appears to stream uploads using ordinary synchronous reads and "
                      "temporary files, so any async behavior would come from the caller — its "
                      "streaming is probably about bounding memory, not about concurrency.",
        "risk_plain": "Why uploads are streamed and bounded the way they are was never documented, "
                      "so the intent lives only with the last author. If they leave, the team risks "
                      "loosening a limit that quietly protects against oversized or hostile uploads.",
        "capture_questions": [
            "What were the default memory and field limits tuned against, and who owns revisiting "
            "them?",
            "Was asynchronous streaming ever considered here, or is concurrency deliberately left "
            "to the caller?",
            "How is the parser expected to behave when a client streams a body far larger than the "
            "configured limits?",
        ],
        "way_forward": [
            "Interview the last author and capture why the current limits and streaming approach "
            "were chosen.",
            "Record the limit rationale in a decision note next to the code.",
            "Add a test that pins behavior at the boundary where an oversized body is rejected.",
            "Assign a second maintainer so the upload-safety logic is not a single point of failure.",
        ],
    },
    "src/werkzeug/sansio/multipart.py": {
        "hypothesis": "Most likely it takes no lock and makes no thread-safety promise. The decoder "
                      "appears to be a pure state machine with no I/O of its own, so it is probably "
                      "meant to be driven by a single caller at a time; thread-safety would be the "
                      "caller's responsibility, not built in here.",
        "risk_plain": "Why the decoder is kept I/O-free and single-driver was never written down, "
                      "so the design intent lives only with the last author. If they leave, someone "
                      "may wrongly assume it is safe to share across threads.",
        "capture_questions": [
            "Is the decoder intended to be driven by a single caller, or was concurrent use ever a "
            "goal?",
            "Which historical encoding edge cases are intentionally unsupported?",
            "How is parity with the streaming caller meant to be kept as the state machine changes?",
        ],
        "way_forward": [
            "Interview the last author and capture the intended threading and ownership model.",
            "Record whether concurrent use is supported in a short decision note.",
            "Add a test that pins the single-driver state-machine behavior.",
            "Assign a second maintainer so the protocol core is not a single point of failure.",
        ],
    },
    "src/werkzeug/routing/rules.py": {
        "hypothesis": "Most likely it uses no native or external compiler at all. The URL builder "
                      "appears to be generated and compiled within standard Python rather than any "
                      "outside toolchain, so the speedup probably comes from precompiling each rule "
                      "into a specialized Python callable, not from machine-code compilation.",
        "risk_plain": "Why URL building was made fast through code generation was never documented, "
                      "so the reasoning lives only with the last author. If they leave, the team "
                      "may not grasp why a simpler approach was rejected and could regress speed.",
        "capture_questions": [
            "What measured problem justified compiling each rule instead of formatting URLs "
            "directly?",
            "Which converter behaviors are load-bearing for backward compatibility?",
            "What is the maintenance cost of the compiled builder versus a simpler approach?",
        ],
        "way_forward": [
            "Interview the last author and capture the performance case behind the compiled "
            "builder.",
            "Record the trade-off in a decision note beside the code.",
            "Add a benchmark test that pins the speed the design protects.",
            "Assign a second maintainer so the routing fast path is not a single point of failure.",
        ],
    },
    "src/werkzeug/routing/map.py": {
        "hypothesis": "Most likely it uses neither an external cache nor any async or green-thread "
                      "scheduler. The routing map appears to keep its rules in memory and guard "
                      "updates with a simple in-process lock, so subdomain resolution is probably "
                      "computed per request rather than cached elsewhere, and remapping is "
                      "serialized in-process rather than run concurrently.",
        "risk_plain": "Why routing state is held in memory and remapped under a plain lock was "
                      "never written down, so the intent lives only with the last author. If they "
                      "leave, the team may wrongly add external caching or concurrency that breaks "
                      "the current guarantees.",
        "capture_questions": [
            "Was external caching of resolved subdomains ever considered, and why was per-request "
            "computation kept instead?",
            "Why is rule remapping serialized with an in-process lock rather than rebuilt eagerly "
            "or concurrently?",
            "How should subdomain and host matching behave for hosts outside the configured server "
            "name?",
        ],
        "way_forward": [
            "Interview the last author and capture why in-memory rules and a single lock were "
            "chosen.",
            "Record the concurrency and caching decisions in a note beside the code.",
            "Add a test that pins the locking behavior during a remap.",
            "Assign a second maintainer so the routing brain is not a single point of failure.",
        ],
    },
    "src/werkzeug/datastructures/structures.py": {
        "hypothesis": "Most likely these containers exist because HTTP genuinely needs multi-value "
                      "and read-only mappings that a plain dict cannot express, such as repeated "
                      "header or query keys. Given how widely they are returned, their ordering and "
                      "immutability are probably deliberate guarantees rather than incidental "
                      "behavior.",
        "risk_plain": "Why these types guarantee particular ordering and mutability was never "
                      "documented, so the contract lives only with the last author. If they leave, "
                      "a well-meaning change could silently break applications that depend on those "
                      "guarantees.",
        "capture_questions": [
            "Which callers depend on the stricter ordering that was later deprecated?",
            "What is the intended migration path for code relying on a removed ordered variant?",
            "Which mutability and ordering guarantees are considered part of the public contract?",
        ],
        "way_forward": [
            "Interview the last author and capture which guarantees are intentional contract versus "
            "implementation detail.",
            "Record those guarantees in a decision note beside the code.",
            "Add tests that pin the ordering and mutability behavior callers rely on.",
            "Assign a second maintainer so these shared containers are not a single point of "
            "failure.",
        ],
    },
    "src/werkzeug/wrappers/request.py": {
        "hypothesis": "Most likely it is a thin, convenient view over the raw request environment "
                      "so applications never parse it by hand, and its parsing defaults are "
                      "probably chosen to be safe out of the box. Because it is the first object "
                      "app code touches, those defaults likely set the security posture for "
                      "everything downstream.",
        "risk_plain": "Why the request wrapper's defaults were set where they are was never written "
                      "down, so the reasoning lives only with the last author. If they leave, the "
                      "team may loosen a default that quietly protects beginner apps.",
        "capture_questions": [
            "Are the safe defaults strict enough for beginner apps that never tune them?",
            "How were the current parsing limits chosen, and who owns revisiting them?",
            "How are limit changes meant to be communicated so they do not silently break "
            "deployments?",
        ],
        "way_forward": [
            "Interview the last author and capture the reasoning behind the current safe defaults.",
            "Record the default-setting rationale in a decision note beside the code.",
            "Add a test that pins the security-relevant defaults.",
            "Assign a second maintainer so the request front door is not a single point of failure.",
        ],
    },
    "src/werkzeug/serving.py": {
        "hypothesis": "Most likely it is a development-only server whose defensive handling exists "
                      "to smooth over platform and runtime quirks for local iteration, not to serve "
                      "production traffic. Given how thinly it wraps the standard library, its "
                      "odd-looking special cases are probably workarounds for specific runtime and "
                      "TLS combinations rather than performance features.",
        "risk_plain": "Why particular runtime and TLS cases are handled defensively was never "
                      "documented, so the intent lives only with the last author. If they leave, "
                      "someone may remove a workaround that quietly prevents a platform-specific "
                      "failure.",
        "capture_questions": [
            "Which runtime and TLS combinations are known to misbehave and only handled "
            "defensively?",
            "How is this server meant to stay clearly out of scope as a production server?",
            "Which special cases are workarounds that must not be removed without testing?",
        ],
        "way_forward": [
            "Interview the last author and capture which special cases are deliberate workarounds.",
            "Record the platform-quirk rationale in a decision note beside the code.",
            "Add a test or note that pins the behavior each workaround protects.",
            "Assign a second maintainer so the dev server is not a single point of failure.",
        ],
    },
    "src/werkzeug/urls.py": {
        "hypothesis": "Most likely the URL and IRI handling is centralized here precisely because "
                      "subtle encoding mistakes can mislead browsers, so concentrating the rules in "
                      "one place keeps every redirect consistently safe. Given how many callers "
                      "emit locations, correctness here probably has an outsized security impact for "
                      "its size.",
        "risk_plain": "Why specific encoding and normalization choices were made was never written "
                      "down, so the reasoning lives only with the last author. If they leave, a "
                      "change could reintroduce an encoding mistake with security consequences.",
        "capture_questions": [
            "Which special URL schemes need bespoke handling, and how is that list maintained?",
            "How is behavior meant to stay consistent across the supported language versions?",
            "Which encoding choices exist specifically to prevent misleading a browser?",
        ],
        "way_forward": [
            "Interview the last author and capture the security reasoning behind the encoding "
            "choices.",
            "Record the normalization rationale in a decision note beside the code.",
            "Add tests that pin the encoding behavior that prevents unsafe redirects.",
            "Assign a second maintainer so URL handling is not a single point of failure.",
        ],
    },
}

# Citation-shaped tokens forbidden in any baked synthesis prose (mirrors the firewall contract).
_CITE_TOKENS = [
    re.compile(r"\bPR\s*#\d+", re.I),
    re.compile(r"#\d+"),
    re.compile(r"\bissue\s*#?\d+", re.I),
    re.compile(r"\.py\b"),
    re.compile(r"src/werkzeug"),
    re.compile(r"\b\w[\w/]*\.py:\d+"),     # file:line
    re.compile(r":\d+-\d+\b"),              # span ref
]


def _assert_citation_free(label: str, payload: dict) -> None:
    """Fail the build if any baked prose value carries a citation-shaped token."""
    blobs: list[str] = []
    for v in payload.values():
        if isinstance(v, str):
            blobs.append(v)
        elif isinstance(v, list):
            blobs.extend(str(x) for x in v)
    for blob in blobs:
        for pat in _CITE_TOKENS:
            if pat.search(blob):
                raise SystemExit(
                    f"HONESTY CHECK FAILED: baked {label} synthesis contains a citation-shaped "
                    f"token {pat.pattern!r}: {blob!r}")


def _assert_basis_honest(path: str, index: WerkzeugIndex, skel: dict, threads: set[int]) -> dict:
    """Verify the grounded basis the way the gate verifies a claim, then return it.

    Every neighbor in basis must be a real import edge; the cited deciding PR (if any) must be a real
    golden thread. This mirrors how grounding/gate.py refuses anything it cannot prove from real data.
    """
    neighbors = import_neighbors(path, skel)
    edges = {(s, t) for s, t in skel["import_edges"]}
    for n in neighbors["imports"]:
        if (path, n) not in edges:
            raise SystemExit(f"HONESTY CHECK FAILED: {path} imports {n} is not a real edge")
    for n in neighbors["imported_by"]:
        if (n, path) not in edges:
            raise SystemExit(f"HONESTY CHECK FAILED: {n} -> {path} is not a real edge")
    thread = index.git_blame_why(path)
    ref = thread["ref"] if thread else None
    if ref is not None and ref not in threads:
        raise SystemExit(f"HONESTY CHECK FAILED: {path} cites PR/issue {ref} not in golden_threads")
    return {
        "imports": neighbors["imports"], "imported_by": neighbors["imported_by"],
        "symbols": index.symbols(path)[:25], "thread_ref": ref, "indexed": path in MODULE_DECISIONS,
    }


def main() -> int:
    index = WerkzeugIndex.load()
    skel = json.loads((_ROOT / "agent/fixtures/werkzeug_skeleton.json").read_text(encoding="utf-8"))
    threads = {t["ref"]
               for t in json.loads(
                   (_ROOT / "agent/fixtures/golden_threads.json").read_text(encoding="utf-8"))["threads"]}
    golden_questions = json.loads(
        (_ROOT / "agent/fixtures/golden_questions.json").read_text(encoding="utf-8"))["questions"]
    cache: dict[str, str] = {}
    path = default_cache_path()
    if path.exists():
        cache.update(json.loads(path.read_text(encoding="utf-8")))

    # --- 1. The pipeline (verdict-path) classify + draft for the golden demo questions. ----------
    for g in GOLDEN:
        q = g["q"]
        cache[cache_key(config.MODEL_LITE, classify_prompt(q))] = json.dumps({"category": g["category"]})
        ctx = retrieve(q, index)
        cache[cache_key(config.MODEL_PRO, draft_prompt(q, ctx))] = json.dumps(g["draft"])
        print(f"  seeded classify+draft for: {q!r}  (module {ctx['path']})")

    # --- 2. The AI EXPLAINER amber synthesis (module + gap mode) for the 9 decision modules. -----
    for mpath in MODULE_DECISIONS:
        basis = _assert_basis_honest(mpath, index, skel, threads)  # build-time honesty gate
        module_syn = EXPLAIN[mpath]
        _assert_citation_free(f"module:{mpath}", module_syn)
        cache[cache_key(config.MODEL_PRO, explain_prompt(mpath, basis))] = json.dumps(module_syn)

        print(f"  seeded explain for: {mpath}")

    # Gap / way-forward mode: bake the advisory steps for each REAL golden refuse (module, question)
    # pair, keyed exactly as the UI calls it — api.explain(module, {for:"gap", question}) sends the
    # gap row's question, and the endpoint passes it as both gap_reason and question. A non-baked gap
    # still degrades to available=false (the teal basis renders), per the firewall contract.
    refuse_qs = [q for q in golden_questions if q.get("type") == "refuse"]
    seen: set[tuple[str, str]] = set()
    for q in refuse_qs:
        mpath, question = q.get("path"), q["question"]
        if not mpath or mpath not in WAY_FORWARD or (mpath, question) in seen:
            continue
        seen.add((mpath, question))
        _assert_basis_honest(mpath, index, skel, threads)  # basis must be honest for gap mode too
        gap_syn = WAY_FORWARD[mpath]
        _assert_citation_free(f"gap:{mpath}", gap_syn)
        key = cache_key(config.MODEL_PRO, way_forward_prompt(mpath, question, question))
        cache[key] = json.dumps(gap_syn)
        print(f"  seeded way-forward for: {mpath}  ({question[:48]!r})")

    # --- 3. The ADVISORY LLM-judge (D4, the two-layer verifier's second layer): seed a second-opinion
    # for each cached GROUNDED golden answer. The deterministic gate already verified the evidence tokens
    # appear in the cited span, so the curated advisory AGREES; live/hybrid gives a real per-answer note.
    judged = 0
    cp = CachedProvider(cache)  # the cache we've built so far holds the classify+draft for the golden set
    # Seed for BOTH the golden_questions.json grounded set AND the demo GOLDEN list (whose classify+draft
    # were baked above) so every grounded answer the UI/eval can produce carries a cached advisory.
    judge_questions = [q["question"] for q in golden_questions if q.get("type") == "grounded"]
    judge_questions += [g["q"] for g in GOLDEN]
    seen_judge: set[str] = set()
    for question in judge_questions:
        if question in seen_judge:
            continue
        seen_judge.add(question)
        try:
            a = answer_why(question, index, cp)
        except Exception:  # noqa: BLE001 — a non-cached question is simply skipped
            continue
        if a.route not in ("answer", "partial") or not a.citation:
            continue
        mm = re.match(r"^(.*):(\d+)-(\d+)$", a.citation)
        if not mm:
            continue
        src = index.source(mm.group(1))
        if not src:
            continue
        span = "\n".join(src.splitlines()[int(mm.group(2)) - 1 : int(mm.group(3))])
        jp = judge_prompt(a.text, a.attempted_symbol or "", span)
        cache[cache_key(config.MODEL_LITE, jp)] = json.dumps(
            {"agrees": True, "note": "The cited code directly implements the mechanism the answer describes."})
        judged += 1
    print(f"  seeded advisory judge for {judged} grounded answer(s)")

    path.write_text(json.dumps(cache, indent=2) + "\n", encoding="utf-8")
    print(f"\nWrote {len(cache)} cache entries to {path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
