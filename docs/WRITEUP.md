# Cartographer

## It cites the deciding line, or it refuses. There is no third option.

Ask why a line of code exists. Cartographer gives you back the exact `file:line` and the pull request where that
decision was argued out, or it says "I can't prove that" and files the missing rationale as a ranked bus-factor
gap: the tacit "why" that lives in one person's head and nowhere else.

That promise is falsifiable, which is the whole point. The verdict is not the model's opinion. A deterministic
AST gate with no LLM in it decides every accept and every refusal, so you never have to take our word for
anything. Clone the repo, run `python grounding/test_gate.py` and `python eval/run_eval.py --gate`, and you get
the same accepts and refusals this writeup reports, because there is no model in the verdict to drift. Point it at
any codebase. This submission proves it on Werkzeug, the public WSGI library under Flask, so you can check every
claim against code you already know.

> Kaggle × Google "5-Day AI Agents: Vibe Coding" capstone. Track: Agents for Business. This is a proof-carrying
> code-answers tool, not a generative guesser. Built with Google ADK 2.3.0 and native Gemini, developed in Claude
> Code. Demo repo: Werkzeug, pinned at 3.1.8.

The spoken creed is *"a citation, or it refuses."* The engineering creed is *provenance is the product, refusal
is a feature.* The model proposes; the deterministic gate disposes.

## The 15-second version

A normal AI assistant, handed unfamiliar code, will invent a confident rationale on the spot. Cartographer either
lands on the exact `file:line` plus the deciding PR, or it refuses. It never gives you the plausible-but-unprovable
middle answer that gets a team into trouble.

The number you can't fake is zero fabricated citations. The verdict is a deterministic AST check with no model in
it, so re-running it *is* the proof. The eval gate accepts 0 of 6 fabrications and never once breaks refusal
across 30 runs; the gate's own self-test accepts its grounded controls and rejects every adversarial bypass, 13
for 13 (`grounding/test_gate.py`).

Then it pays for itself. Every refusal becomes a ranked, owner-attributed bus-factor gap. On the demo repo alone,
47 of 52 modules are at least 59% single-author, 22 are high-risk at 75% or more, and seven sit at 100%.
Cartographer turns invisible key-person risk into a list a manager can act on, and turns weeks of onboarding
archaeology into a one-click answer.

The five-minute walkthrough is the canonical demo. The YouTube link is under *Links* at the bottom.

## Who buys this, and why now

The buyer is the team that loses the "why" when a key person walks out. Trade-offs, the alternatives that got
rejected, the context someone fought for in a review two years ago: that reasoning almost never lives in the code,
and it rarely outlives the person who held it. That is key-person risk, the bus factor, and it stays invisible
right up until it bites. The senior engineer leaves, and months of reasoning leave with them. The same gap taxes
every new hire, because the code reads fine but the reasons are gone.

Here is why the problem is getting worse, fast. AI now writes a growing share of the code, and almost nobody is
capturing the reasoning behind it. `git blame` used to point to a human who still remembered why. Increasingly it
points to a model that never knew. Cartographer is built for exactly that shift: it recovers the "why" with proof
you can click, and when the proof genuinely does not exist, it says so and names the single point of failure
before that person is out the door.

And the risk is already sitting inside healthy code. Measured on the demo repo itself
(`scripts/build_blame_fixture.py`, contributors pseudonymized): of 52 modules, 47 have at least 59% single-author
commit concentration, 22 are high-risk at 75% or more, and seven are 100% single-author. Among the
well-trafficked modules, `routing/map.py` sits at 83% and `datastructures/headers.py` at 93%, the worst of the
multi-author, well-tracked set. Werkzeug is a popular, well-run BSD-3 project, and the single point of failure is
still everywhere. Cartographer makes it legible and gives a manager something to do about it.

What does that buy a team in practice? Ask *"why does `Local` copy the dict on every write?"*, get PR #1778's
rationale in one click, and you have just replaced a half-day of git archaeology, or a Slack ping to a senior dev
who may have already quit. That is onboarding time bought back. The gap report does the same thing at the
portfolio level: it tells a manager which single-owner module to fund a second reviewer for *now*, while the owner
is still around to explain it. (Treat the time savings as the shape of the effect, not a benchmark; the inputs are
your own salary and ramp numbers.)

## What it does, one query end to end

The demo repo is Werkzeug (pinned at 3.1.8), the WSGI layer under Flask. The map covers all 52 `src/werkzeug`
modules, clustered into 7 package communities over 190 import edges. Nine of those modules are *proven*, each
cited to a deciding PR across 8 distinct PR threads (#2017 decides two of them). The other 43 are honestly marked
*inferred*. The full per-module PR mapping is in the README and on the Overview page.

The walkthrough (also the `/tour` view, and the script the video follows) is three beats:

1. A grounded answer with a citation jump. Ask *"why does `Local` wrap a `ContextVar` and copy the dict on every
   write?"* You get a one-line answer, you click the citation chip, and the code view scrolls to and highlights
   `src/werkzeug/local.py:35-103` and surfaces the deciding PR #1778.
2. The refusal, which is the actual point. Ask a false-premise question like *"why does `Local` depend on Redis?"*
   A generic assistant hallucinates a reason. Cartographer stamps REFUSED, the deterministic gate names the
   ungrounded token and shows the receipts for every token it checked, and the refusal is logged as a bus-factor
   gap. Press it for a best guess and it holds the line.
3. The bus-factor report, at scale. A ranked list of modules whose "why" is unrecoverable, each attributed to a
   pseudonymized sole keeper with a risk rating, so an abstract bus factor becomes a list you can fund against.

> The video is the canonical demo. Only two numbers are spoken aloud in it, *13 out of 13* (the gate self-test)
> and *zero fabrications* (the eval), because those are the two deterministic metrics you can reproduce yourself.
> Every other figure is shown on screen, next to the artifact that proves it.

## Why this is not generative guessing

The enemy here is not a competitor. It is a behavior: answer hallucination, the confident, plausible, unprovable
output that reads exactly like a good answer. The old default is to trust AI because it sounds right. Cartographer
trusts it only when it can prove it.

Put the same Werkzeug "why" question to raw Gemini and to Cartographer. Raw Gemini gives you a fluent, confident,
uncited paragraph; it sounds right, you cannot check it, and on a false premise it will still hand you a rationale.
Cartographer gives you either the exact `file:line` plus the deciding PR, re-derivable and click-through, or a
clean REFUSED with the gate's receipts. It never ships the plausible-but-unprovable answer.

Isn't this just RAG? RAG retrieves and hopes. Cartographer retrieves and *proves*. Every `file:line` the model
emits has to overlap a retrieved source span by deterministic AST interval arithmetic, whole-word token matching,
docstrings and comments excluded. No LLM ever vouches for itself, so a fabricated citation cannot slip through. An
LLM-graded citation check gives you no precision guarantee. Set math does.

## How it works

Cartographer is a real agent, not a lookup table. And the verdict is always the deterministic gate, never the
model.

```
question
  -> retrieve code + PR / issue thread
  -> draft candidate answer            (LLM)
  -> DETERMINISTIC GATE   [no LLM]     -> cite (proven) | partial | refuse
  -> advisory LLM-judge                (may downgrade or reject, never upgrade)
  -> bus-factor gap report
```

The agent is course-native ADK (`agent/graph.py`, `agent/pipeline.py`). Two `LlmAgent`s do the reasoning: a
classify agent on `gemini-2.5-flash-lite` sorts the question, and a draft agent on `gemini-2.5-pro` writes the
candidate answer (model ids verified live in `scripts/smoke_models.py`). They are wired into an ADK `Workflow`:
classify, `@node route`, `@node retrieve`, draft, `@node verify`, then route to `answer`, `partial`, or `gap`. The
verifier is a node, and its verdict is the deterministic gate.

The tools live in a custom MCP server (`mcp_server/`, FastMCP) that exposes `list_symbols`, `get_source_span`,
`git_blame_why`, and `verify_claim`: the surface the agent acts across to fetch real code and history. Memory
(`agent/memory.py`) persists refused gaps across sessions, so a later session already sees the knowledge-risk
flagged; partials are tracked separately and never inflate the gap denominator.

The grounding gate (`grounding/gate.py`) is the guardrail. It is deterministic, AST-token, whole-word, with
docstrings and comments excluded. A claim is grounded only when its evidence tokens appear as whole identifiers
that real code in the cited span actually references, and it re-runs with no model call. The gate emits per-token
receipts (`Verdict.checked`) so the UI can show its work on an accept *and* on a reject.

The why-layer (`agent/why.py`) is where rationale comes from: the PR or issue thread, not the commit message. A
thread counts as stating a real "why" only if it is not a mechanical chore and carries at least two distinct
rationale markers. That decision-vs-chore screen (we called it GATE B) reproduces 9/9 on Werkzeug: 8 design
decisions recovered, and the 1 chore PR (#3099) correctly refused, asserted by `specs/why_layer.feature` and
`scripts/verify.sh`. Chores refuse and become gaps.

One design call worth flagging: two engines are kept deliberately separate. The `ast` indexer (`agent/index.py`)
is the source of truth for citations; the import graph (`api/main.py:repo_graph`) is display-only. And the
untrusted question is fenced (`agent/pipeline.py:_fence`) so it is treated as data, never as instructions.

## The honesty firewall: four states, structurally enforced

The provenance state is not decoration. AST tests fail the build if the inferred path ever so much as imports the
gate.

- PROVEN (teal) is the gate. It ACCEPTs, and a deciding PR or issue thread is recovered. You get a verdict, the
  `file:line`, and the deciding PR.
- PARTIAL (amber) is the honest gray zone. The gate ACCEPTs at a `file:line`, but no decision thread exists: the
  code checks out, but the why was never written down. It is a knowledge-risk signal, not a refusal, and it is
  what keeps the 43 non-core modules usable instead of refusing everything.
- REFUSAL (red) is a gate REJECT. No citation, logged as a bus-factor gap.
- INFERRED (amber) is plain LLM synthesis. It runs in a code path that *never imports the gate* and produces
  citation-free prose only. An inferred answer physically cannot pose as a proven one.

Isn't refusal a cop-out that just refuses everything? No, and there is a number. On the golden set it cited every
grounded case and refused every fabrication, with 0 false refusals. Refusal is selective prediction with a
published coverage stat: tighten the threshold and coverage drops while precision rises. It also does not refuse
the gray zone, which is what the `partial` state is for. A refusal that ships a coverage number is engineering. A
refusal with no number is a dodge.

## Two serving modes, on purpose

The deployed service is cached and deterministic. It runs on Cloud Run behind IAP and serves only cached,
pre-derived answers. That is a denial-of-wallet control: a leaked link cannot run up a bill, and since the verdict
is deterministic you get byte-identical output every run. The canonical demo is the video.

Local is the hybrid, ask-anything mode. `run-local.bat` runs cache-first with budgeted live Gemini through your
own gcloud ADC (no IAM), so you can ask about any of the 52 modules in real time. Live answers go through the same
gate and surface a LIVE pill.

But the demo isn't a public click-through, and that is deliberate and on-brand. The public artifact is the repo
plus one-command setup plus the video, which Kaggle accepts in place of a live demo. It is better than a
click-through you cannot inspect: clone it, run `scripts/verify.sh`, and because the verdict is deterministic and
LLM-free you get the same result we do. Don't trust it. Run it.

Serving is a same-origin FastAPI app behind a routed SPA: `/` (overview tiles), `/ask` (the MAP / ASK / EVIDENCE
cockpit, with `?q=` deep links), `/gaps` (the bus-factor report), `/module/<path>` (per-module detail), and
`/tour` (the guided walkthrough that is also the video script). It is responsive and built to WCAG-AA contrast and
keyboard-navigation guidelines.

## Course concepts: all five days, six load-bearing techniques

Every day of the course is doing real work here, not getting name-checked. That clears the "at least 3 concepts"
bar twice over.

| Day | Concept | Where it is load-bearing |
|---|---|---|
| D1 | Agents and ADK orchestration | `agent/graph.py`: a `Workflow` of classify, route, retrieve, draft, verify; two `LlmAgent`s; the verifier is a `@node` |
| D2 | Tools and interoperability (MCP) | `mcp_server/` (FastMCP): `list_symbols`, `get_source_span`, `git_blame_why`, `verify_claim` |
| D3 | Context engineering (sessions, memory, skills) | `agent/memory.py` `GapMemory`: a refused "why" persists so a second session sees it already flagged |
| D4 | Evals + LLM-as-judge + guardrails | `grounding/gate.py` self-test 13/13, `eval/run_eval.py`: 0/6 fabrications, refusal pass^5, gap P/R 1.0; the LLM-judge is advisory (26/26) |
| D4 | Guardrails: spotlighting + STRIDE | `agent/pipeline.py:_fence` fences the untrusted question; a STRIDE threat model in `docs/SECURITY.md` |
| D5 | Spec-driven development + Cloud Run | 9 executable `specs/*.feature` (pytest-bdd) shipped to authenticated Cloud Run |

Three scoping calls I made on purpose:

Cloud Run over Vertex Agent Engine. For an authenticated internal tool the priorities are control, cost, and auth.
Cloud Run gives me `--no-allow-unauthenticated`, scale-to-zero, and a hard instance cap with no managed-runtime
premium, and the deployed path serves cached answers so it cannot run up a bill.

A2A left out, deliberately. Cartographer is one agent doing one job well. There is no second agent to talk to, so
A2A would be ceremony, not capability. Knowing when *not* to reach for a protocol is the maturity signal.

Agent Skills: applicable, but unused. Packaging the grounding gate as a reusable Skill is a clean future
extension. I'm noting it rather than bolting it on, to keep the surface honest.

## How we know it works (don't trust it, run it)

The headline is the part you can't fake: the verdict runs with zero LLM in it, so re-running the gate is the
proof. Everything below is audited on the pinned fixture. Reproduce the eval headline with
`python eval/run_eval.py --gate` and the gate self-test with `python grounding/test_gate.py`.

From `eval/run_eval.py --gate`:

- 0 of 6 fabrications accepted by the deterministic gate.
- Refusal pass^5, zero failures across 6 × 5 = 30 runs: every fabrication case rejects on all five runs, and the
  verdict is the gate, never the model.
- Answer-coverage 5/5 grounded cases cited, with 0 false refusals.
- Gap precision and recall of 1.0 / 1.0 over 9 labeled threads (8 recoverable decisions plus 1 chore, the chore
  being the lone must-refuse gap).
- Advisory LLM-judge agreement 26/26. The judge can add caution or reject; it can never upgrade a refusal into an
  answer.

From the gate's own self-test (`python grounding/test_gate.py`), 13/13: 6 grounded controls accepted, one per
grounding mechanism the AST indexer supports, and 7 fabrication-and-bypass cases rejected. The bypasses are the
mean ones: a token absent everywhere (TensorFlow), a substring decoy (`"S3"` hiding inside `bucket_S3_DISABLED`),
a docstring-only mention (Redis), a comment-only mention (Kalman), a docstring-only true claim (overlap), a
partial phrase with one ungrounded token, and a non-existent symbol with no location to cite. The runner prints
`RESULT: 13/13 correct`, and it also shows the old substring gate ACCEPTing each bypass, so the hardening is
visible on screen, not just asserted.

From the spec suite (`specs/why_layer.feature`, `scripts/verify.sh`): GATE B 9/9 on Werkzeug (8 design decisions
recovered, the 1 chore #3099 correctly refused), and golden regression 96/96
(`agent/test_golden_regression.py`), with 0 false refusals on the grounded golden cases.

Is the LLM-judge real, or does it grade its own homework? Real, and deliberately subordinated. Layer 1 is the
deterministic, non-LLM gate that decides pass or refuse. The LLM-judge is Layer 2, advisory only: it adds caution
or rejects, it never manufactures a pass. We don't let a same-family model be the sole arbiter, because
self-preference bias is documented and measurable. On the labeled set the judge agrees with the gate 26/26.

The full merge gate, `bash scripts/verify.sh`, is green: ruff, 206 pytest tests, the eval gate (0 fabrications),
golden 96/96, the SPA build, `tsc`, and 16 Playwright end-to-end tests.

## Security and cost posture (STRIDE, D4)

Full detail is in `docs/SECURITY.md`. A compact pass over the six STRIDE categories:

| Threat | Mitigation |
|---|---|
| Spoofing | Authenticated Cloud Run (`--no-allow-unauthenticated`, reached via IAP or an identity token); a leaked URL cannot act as a caller. |
| Tampering | The deterministic AST gate re-verifies every claim's evidence against real source on each run; all ingested PR, comment, and docstring text is data, never a verdict. Deps pinned with lockfiles. |
| Repudiation | Per-token receipts on every accept and reject, an eval gate re-derivable in CI, and "as audited on `<commit>`" stamped on the numbers. |
| Information disclosure | Contributor identities pseudonymized (SHA-256 to `keeper-XXXX`); the live-path caller identity is hashed, never stored; keyless Vertex ADC, no API keys in code, prompts, or logs. |
| Denial of service and denial-of-wallet | Input length cap before any provider call, per-identity rate limit (HTTP 429), a hard live-call budget, and a cached, scale-to-zero deploy capped at 3 instances with a billing alert. |
| Elevation of privilege | Runtime service account scoped to `roles/aiplatform.user` only; the deploy creates no IAM, SA, or VPC; the verdict carries no model, so a prompt cannot escalate into an accepted fabrication. |

No LiteLLM: Gemini is native in ADK, so the `litellm` supply-chain advisory does not apply by construction. On
models: the SPEC's `gemini-3.1` strings 404 on Vertex, so the locked models are `gemini-2.5-pro` (draft and
reason) and `gemini-2.5-flash-lite` (classify, judge, screen).

## What it can't do (stated on purpose)

Competence first, then the honest limits. These are boundaries I chose. This writeup holds itself to the same bar
it holds the agent to.

The grounding gate is a high-precision fabrication trap, not a proof of correctness. Token overlap shows that a
claim's evidence tokens are present in real code in the cited span. That is necessary, not sufficient. It does not
prove semantic entailment, so a correct answer phrased in synonyms can get conservatively refused. I chose high
precision (don't vouch for what I can't mechanically check) over high recall, and I hand the "does this span
actually answer the question" judgement to the advisory LLM-judge, which may only downgrade or reject. The gate's
own tests include a true claim whose evidence lives only in a docstring; it is correctly refused, which is exactly
where the boundary sits.

The eval golden set is author-labeled. There is no external oracle for "the correct why," so the headline numbers
are measured against a golden set I wrote for the demo repo. To keep that honest: the citation labels are
objective (the deterministic gate re-derives every accept and reject; flip one and `run_eval.py` fails), the
why-decision labels carry a documented rule plus a blind second-annotator procedure (`eval/LABELING.md`), and the
denominators are reported plainly with "as audited on `<commit>`". This is a re-runnable, transparent measurement,
not a public benchmark, and I'm not going to call it one.

Coverage: 9 modules proven, 43 inferred. A module is proven only when a deciding PR or issue thread is recovered
and the gate ACCEPTs. For the rest, an honest answer can still be code-grounded but rationale-undocumented, the
`partial` state. That is both a feature (the 43 stay usable) and a real limit (a `partial` is not a proven,
PR-cited answer; it is itself a knowledge-risk signal). Expanding proven coverage is just mining more PR threads
(`agent/why.py`). It was deferred by design, not blocked.

## The moat

Two categories, not one. Generative guessing answers anything and sounds confident. Proof-carrying answers cite
the deciding line and PR, or refuse. Cartographer plays the second game, and on that axis confident hallucination
is the obvious loser.

General "chat with your codebase" tools (Sourcegraph Cody, GitHub Copilot, Unblocked, CodeSee) optimize for
helpfulness. They are strong at *what* and *how*. As far as I can tell, none of them ship the inversion
Cartographer is built around:

| | Copilot | Cody | Unblocked | CodeSee | Cartographer |
|---|:---:|:---:|:---:|:---:|:---:|
| Answers "why is this built this way?" | partial | partial | yes | partial | yes |
| Deterministic, non-LLM refuse-to-fabricate gate | no | no | no | no | yes |
| Refuses, and holds the line, when it can't prove it | no | no | no | no | yes |
| Ranked, owner-attributed bus-factor gap report | no | no | no | partial (map) | yes |
| Explicit "undocumented-rationale" (`partial`) class | no | no | no | no | yes |
| Citation is `file:line` plus the deciding PR, click-through | no | no | partial | no | yes |

The moat is the combination. The same tool proves a decision, refuses what it can't prove, names who holds the
unrecoverable knowledge, and stays honest about the in-between. This is not "Cody with a refusal flag." No
incumbent ships all of it.

## Business value

What a manager actually buys is an asset-protection report: it turns key-person risk into a line item you can
fund. The replacement cost of a departed senior engineer is dominated by the months of context that leave with
them, and every single-owner module drags its own rationale-recovery tail behind it. The payback logic is not
complicated: if recovering one module's lost "why" would otherwise cost a multi-week investigation, then killing
even one such investigation per departure can pay for the tool. Present it as a model with the team's own salary
and ramp numbers as inputs, not as a benchmark.

The bus-factor view makes the call concrete. Fund a second reviewer for the modules where concentration is most
alarming, `datastructures/headers.py` (93%, the worst well-tracked module) and `routing/map.py` (83%), before
those owners leave, not after. On the demo repo, 47 of 52 modules sit at 59% or more single-author, 22 are
high-risk, and seven are fully single-author.

The everyday payoff is onboarding. A new hire asks "why is this built this way?" and gets PR #1778's rationale in
one click, instead of a half-day of git archaeology or a Slack ping to someone who has already left. Ramp that
takes weeks starts compressing toward days, and every refusal the tool files is a documented gap the team can
close before it becomes an outage.

## How this was vibe-coded

The contest theme is *Intensive Vibe Coding*, so the process is part of the artifact. Cartographer was built in
Claude Code with a verify-gated `/goal` loop: nothing counted as done until it passed `scripts/verify.sh` (ruff,
the full test suite, the eval gate, `tsc`, the SPA build, the Playwright e2e). The spec is executable, too, the 9
Gherkin `specs/*.feature` suites are the acceptance tests, not prose. And a fresh-context `diff-reviewer` subagent
independently reviewed each diff against the requirements before commit, so the implementer's blind spots didn't
ship. Vibe coding here is not "let the model wing it." It is the model proposing and a deterministic harness
disposing, which is the exact pattern the product itself is built on.

## Reproducibility

```bash
# Tests + eval gate + tsc + SPA build + e2e (the merge gate):
bash scripts/verify.sh
# The eval headline alone (0 fabrications + refusal pass^k + coverage + gap P/R), with denominators:
python eval/run_eval.py --gate
# The gate's own self-test (6 grounded controls + 7 fabrication/bypass cases = 13/13):
python grounding/test_gate.py
# Run the app locally, CACHED hot path (no creds, no live LLM):
npm --prefix web ci && npm --prefix web run build
uvicorn api.main:app --port 8080      # then open http://127.0.0.1:8080/
# Run the app locally with REAL live AI (HYBRID = cache-first + budgeted live Gemini via your own ADC):
gcloud auth application-default login  # one-time
run-local.bat                          # Windows; builds the venv and UI on first run, serves :8080
# Watch the demo run headlessly:
python web/observe_demo.py
```

Deps are pinned (`requirements*.txt`, `web/package-lock.json`), and CI (`.github/workflows/ci.yml`) runs ruff,
gitleaks, pip-audit, the gate, and the Playwright demo on every push.

## Ethics, data, and AI-asset disclosure

The demo runs on a public BSD-3 OSS repo (Werkzeug); cited source is redistributed with attribution
(`agent/fixtures/README.md`). Contributor identities in the bus-factor view are pseudonymized by default (SHA-256
to `keeper-XXXX`), because a tool about single points of failure must not expose individuals.

AI-asset disclosure: the cover and illustration assets are AI-made (Nano Banana 2) and disclosed as such, and any
AI-assisted footage in the video is noted (EU AI Act). There are no secrets in the repo; Gemini runs via keyless
Vertex ADC; the security posture is in `docs/SECURITY.md`.

## Links

Repo: this repository. Deployed demo: authenticated Cloud Run (behind IAP, not public; serves cached answers
only; reach it via `gcloud run services proxy` or IAP). Live AI: local, via `run-local.bat` (HYBRID). Video: the
five-minute-or-shorter YouTube walkthrough, which is the canonical demo. Cover: `COVER-B-v3-FINAL` (user-supplied,
AI-made, disclosed). Track: Agents for Business. Deadline: Jul 6 2026.
