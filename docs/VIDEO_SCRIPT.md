# Cartographer — ≤5-min video script (shot-by-shot)

> The recording plan for the submission video. The `/tour` page is the on-screen spine and deep-links every
> beat; this file adds the timings, the exact clicks, and the voiceover (VO). Track: Agents for Business.
> Record at 1440×900, browser zoom 100%. Run the app via `run-local.bat` in HYBRID mode so the LIVE beat is
> real. Total target is 4:45, with a hard cap of 5:00. Keep the voice calm, plain, and confident, and let the
> proof do the work.
>
> Pre-flight: `gcloud auth application-default login` for the live beat, then `run-local.bat`, then wait for
> `http://localhost:8080`. Open `/tour` in one tab to read beats from, and demo in the main tab. Close other
> apps, hide the bookmarks bar, and turn on system Do-Not-Disturb.

---

## 0:00 – 0:18 · Cold open (the hook) · Higgsfield hero clip
**On screen:** the cinematic hero clip (generate on Higgsfield: a dark "map of a codebase" lighting up, one
node pulsing red). Cut to the Cartographer Overview at ~0:12.
**VO:** "Every codebase has a *why* that was never written down, and it usually lives in one person's head.
When they leave, it's gone. Cartographer recovers that *why*, with proof you can click, and refuses to make
it up when it can't."

## 0:18 – 0:48 · What it is (route `/` — Overview)
**On screen:** the Overview. Cursor traces the four tiles: 9 of 52 modules proven, decisions recovered,
bus-factor gaps, 0 fabrications. Then point at the map: teal vs amber nodes.
**VO:** "It maps a real engine: Werkzeug, the WSGI layer under Flask. 52 modules, seven subsystems. Teal
means proven, so we can cite the exact line and the pull request that decided it. Amber means we honestly
don't have the receipts yet. Nine are proven today; everything else is marked, not faked."

## 0:48 – 1:40 · Beat 1: a grounded "why" (route `/ask`, grounded chip)
**On screen:** click the grounded starter ("Why does `Local` wrap a `ContextVar`…"). The trace strip runs
(classify → retrieve → find PR → verify). The answer card lands. Click the citation chip and the code view
scrolls and highlights `local.py:35-103`; point at the PR #1778 link.
**VO:** "Ask why `Local` copies the dict on every write. You get a one-line answer, the exact file and lines,
and the deciding PR. One click and the code view jumps to the cited span. A generic assistant gives you a
paragraph; this gives you the line."

## 1:40 – 2:35 · Beat 2: the differentiator, an honest refusal that becomes a bus-factor gap (refuse chip)
**On screen:** click the refuse starter ("Why does `Local` depend on Redis…"). The verifier turns red;
expand the "checked spans" disclosure to show `Redis ✗ not referenced by real code`. The red BUS-FACTOR GAP
stamp animates into a new row.
**VO:** "Now a false premise: why does it depend on Redis? A helpful assistant would invent a reason, exactly
when you can least afford a wrong one. Cartographer's verdict is a deterministic gate, with no model in the
loop. The token isn't in the code, so it refuses, shows its work, then files the refusal as a bus-factor gap."

## 2:35 – 3:10 · Beat 3: the report, at scale (route `/gaps`)
**On screen:** the full bus-factor report, with sortable rows, pseudonymized sole-keepers, and risk bars.
**VO:** "Every refusal lands here: the modules whose *why* lives in one head, ranked by single-author
concentration, with owners pseudonymized. On Werkzeug, 47 of 52 modules are over 59% single-author, and one's
at 93%. That's a key-person-risk and onboarding map a manager can actually act on."

## 3:10 – 4:05 · Beat 4: real-time, and still honest (LIVE, local)
**On screen:** in the composer, type a question about a non-core module, `Why is EnvironHeaders built this
way?`, then hit Enter. The LIVE · Gemini 2.5 pill shows, and a real answer streams. It resolves to the amber
partial: cited at `datastructures/headers.py`, with "the code checks out, the *why* was never written down."
**VO:** "This isn't a canned demo. Locally it calls Gemini in real time on any of the 52 modules, but the same
deterministic gate still rules. Here the code is grounded at a real line, yet no PR records the rationale, so
it says exactly that: an honest partial rather than a confident guess."

## 4:05 – 4:40 · Beat 5: the honesty proof (terminal)
**On screen:** a terminal running `bash scripts/verify.sh`; scroll the green output: 0 fabrications, refusal
pass^5, eval GREEN, 16 e2e passed.
**VO:** "And you don't take my word for it. The headline metric, zero fabrications, is a deterministic test
with no LLM. Re-run it yourself. The honesty is the product."

## 4:40 – 4:55 · Close
**On screen:** back to the Overview, with a lower-third showing the repo URL and "authenticated Cloud Run ·
ADK + Gemini". Optional 2-sec Higgsfield outro.
**VO:** "Cartographer answers with a citation, refuses with a reason, and turns every gap into a map of where
your knowledge is about to walk out the door. That goes past Copilot with a refusal flag: institutional
memory you can audit."

---

## Capture checklist
- [ ] `run-local.bat` up; `gcloud auth application-default login` done (live beat is real).
- [ ] 1440×900, 100% zoom, motion ON (don't set reduced-motion for the recording; the trace, stamp, and jump are the wow).
- [ ] Deep-links if you prefer scripted runs: `/ask?q=…` for beats 1–2 (the `/tour` buttons do this for you).
- [ ] Beat 4 must be typed live (a non-core module → partial/grounded) to prove real-time.
- [ ] One clean take per beat; cut on the trace-strip starts. Keep cursor movements slow and deliberate.
- [ ] Export 1080p, ≤5:00, upload unlisted/public YouTube, and put the link + repo + COVER-B-v3-FINAL in the Kaggle submission.

## Judge-rubric mapping (say/show at least one per axis)
- Innovation/impact: the honest partial plus the bus-factor gap report (beats 2–4); no incumbent ships both.
- Technical: deterministic AST gate, ADK graph, MCP tools, the live lane (beats 1, 4, 5).
- Communication: this script plus the click-through proof.
- Course concepts: D1 agent graph · D2 MCP · D3 memory · D4 verifier+eval+spotlighting · D5 Cloud Run/Spec-Driven (named in `docs/PITCH.md`).
