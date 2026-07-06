# Cartographer — Pitch

> The judge-facing narrative. Every claim here points to a demo beat or a file. Track: Agents for Business.

## The hook (15–20s, opens the video)
> "Every codebase has a question no one can answer: why is it built this way? The person who knew
> left. Most AI tools will guess. Cartographer points to the exact line and the pull request where
> the decision was made. And when it can't prove it from the source, it refuses, and tells you that
> knowledge is about to walk out the door."

## The agent (so it's clear this is more than a gate)
Cartographer is a real ADK + Gemini agent, not a deterministic lookup with a UI on top. Six course
techniques carry weight here. Two `LlmAgent`s do the reasoning: one classifies on
`gemini-2.5-flash-lite`, the other drafts on `gemini-2.5-pro` (`agent/graph.py`). An ADK `Workflow`
routes classify → retrieve → draft → verify → answer|partial|gap (`agent/graph.py`). A custom MCP
toolset pulls real code and history (`mcp_server/`: `list_symbols`, `get_source_span`,
`git_blame_why`, `verify_claim`). Spotlighting fences the untrusted question
(`agent/pipeline.py:_fence`), and compounding memory persists every refusal as a bus-factor gap
(`agent/memory.py`). Underneath all of it, the deterministic grounding gate (`grounding/gate.py`,
13/13, no LLM) is the guardrail that refuses to ship a fabrication. The model proposes; the
deterministic gate disposes.

## The problem (key-person risk / bus factor / onboarding)
- A senior engineer leaves, and months of "why" context goes with them: the trade-offs, the
  rejected alternatives. Call it key-person risk or the bus factor. Either way it's expensive and
  invisible until it bites. The same gap slows every new hire's onboarding, because the code is
  readable and the reasons are not.
- AI code assistants confidently fabricate rationale, which is exactly when you can least afford a
  confident wrong answer.
- Here's a measured stat from this very demo, re-runnable, not an industry round-number: across the
  52 Werkzeug modules Cartographer maps, 47 have ≥59% of their commits authored by a single person,
  and 22 are high-risk (≥75%). See `routing/map.py` at 83% or `datastructures/headers.py` at 93%
  (`scripts/build_blame_fixture.py`, pseudonymized). The single-point-of-failure is already sitting
  in a healthy, popular OSS project; Cartographer just makes it legible.

## The demo (the `/tour` walkthrough = the ≤5-min video script; core beats observed via Playwright, `web/observe_demo.py`)
1. The map. All 52 Werkzeug modules in 7 package communities, teal for proven and amber for
   inferred, so the scale is obvious before a single question.
2. Grounded answer with a citation-jump. Ask *"why does Local wrap a ContextVar and copy the dict on
   every write?"* You get a one-line answer; click the chip and the code view scrolls to and
   highlights `src/werkzeug/local.py:35-103`, surfacing the deciding PR #1778.
3. Refusal, the differentiator. Ask *"why does Local depend on Redis…?"* (a false premise). A
   generic agent would hallucinate; Cartographer stamps **REFUSED**. The deterministic gate names
   the ungrounded token, shows its checked-token receipts, and logs a bus-factor gap.
4. The bus-factor gap report at scale: a ranked list of modules whose "why" is unrecoverable, each
   attributed to a pseudonymized sole-keeper with a risk rating.
5. Live, local only. Ask about a non-core module, say *"why is EnvironHeaders built this way?"*, and
   Gemini answers in real time, grounded at `file:line`, or returns an honest amber `partial` ("the
   code checks out, but the why was never written down"). It runs via `run-local.bat` (HYBRID); the
   deployed service stays cached, so the video is the canonical demo.
6. The honesty proof. Zero fabrications accepted by the deterministic gate. Re-run it yourself:
   `bash scripts/verify.sh`.

## Why this is not generic (prior art)
Cartographer isn't "Cody/Copilot with a refusal flag." General code assistants (Sourcegraph Cody,
GitHub Copilot, Unblocked, CodeSee) optimize for helpfulness: answer anything, sound confident. What
sets Cartographer apart is the combination of three things, and the inverted objective behind them:
- a deterministic, non-LLM refuse-to-fabricate gate, an AST-token check that re-runs with zero model
  calls, so there's no LLM grading its own homework and no confidence score you have to trust;
- a bus-factor gap report that turns "I can't prove this" from a dead end into a ranked,
  owner-attributed artifact a team can act on;
- an explicit undocumented-rationale class (`partial`) that says "the code checks out, but the why
  was never written down," which separates fact from recorded reason instead of blurring the two.

To our knowledge no incumbent ships deterministic refusal, a bus-factor gap report, and the
undocumented-rationale class together. Provenance is the product, and the refusal is a feature.

## Course concepts (≥3 required; 6 load-bearing, each cited)
| Concept | Where it is load-bearing (file · beat · number) |
|---|---|
| **D1 — ADK `Workflow` / `@node` orchestration** | `agent/graph.py`: classify `LlmAgent(output_schema)` → `@node route/retrieve/verify` → route answer\|partial\|gap; the **verifier is a node** |
| **D2 — custom MCP toolset** | `mcp_server/` FastMCP: `get_source_span` / `git_blame_why` / `verify_claim` / `list_symbols` the agent acts across |
| **D3 — compounding memory** | `agent/memory.py` `GapMemory`: a refused "why" persists; a 2nd session sees it already-flagged |
| **D4 — refuse-to-fabricate + eval gate** | `grounding/gate.py` (13/13) + `eval/run_eval.py`: **0/6 fabrications, refusal pass^5, gap P/R 1.0** |
| **D4 — spotlighting (untrusted input)** | `agent/pipeline.py:_fence`: the question + symbols are fenced before classify/draft, stripped to a fixpoint |
| **D5 — Spec-Driven + Cloud Run** | 9 executable `specs/*.feature` (pytest-bdd) · `scripts/verify.sh` gate · Cloud Run deploy (europe-west3, authenticated) |

## The ask / impact
Every team keeps the "why" even after the person who knew it leaves. And the moment an answer can't
be proven, the team finds out before the knowledge is gone, not after.
