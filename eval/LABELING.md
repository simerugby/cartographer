# Eval labeling protocol

The eval golden set is author-labeled (WRITEUP §6b). This document exists so anyone can audit that labeling: how each case was labeled, which labels are objective versus judgement, and how a second annotator checks the judgement ones. Everything is pinned to Werkzeug 3.1.8 (`c1a26b45`) and re-derivable with `python eval/run_eval.py`.

## What's labeled, and how

### 1. Citation labels: objective (mechanically re-derivable, no human judgement)
The `grounded_cases` (label `ACCEPT`) and `fabrication_cases` (label `REJECT`) in `eval/golden.json` carry no opinion. The deterministic gate (`grounding/gate.py`) re-computes the verdict from the real AST of the cited span, so a reviewer who re-runs the eval lands on the same labels with zero subjective calls.

- `ACCEPT` iff every evidence token appears as a whole identifier that real code in the cited span references (docstrings and comments excluded). Each grounded case was confirmed live against the fixture.
- `REJECT` iff a token is absent from real code, or the symbol doesn't exist. The fabrication tokens (`Redis`, `TensorFlow`, `S3`, `Kalman`, `MongoDB`) and the unknown symbol `_generated_url_builder` are exotic on purpose: none of them can appear in Werkzeug's local or routing code.

Flip any label and it breaks. `run_eval.py` fails because the gate disagrees. The labels are pinned to the gate.

### 2. Why-layer labels (decision vs chore): judgement, with a documented rule
`agent/fixtures/golden_threads.json` labels each PR or issue thread `decision` or `chore`. The rule lives in `agent/why.py` and reproduces GATE B from the grounding spike: a thread counts as a decision when its title isn't a chore and it carries ≥2 distinct rationale markers (because, rather than, instead, trade-off, rfc, deprecate, and so on). That screen is deterministic, but the ground-truth label, what the thread really is, stays a human judgement. So it gets the second-annotator check below.

- Seeded labels: #1778, #2017, #1281, #3005 = `decision`; #3099 ("remove deprecated code") = `chore`.

## Second-annotator protocol (for the judgement labels)
1. A second annotator, blind to the author's label and to `is_decision`, reads each thread (title, body, and comments in `golden_threads.json`) and independently labels it `decision` or `chore`. They answer one question: does the thread substantively state a rationale (a "why X not Y"), or is it mechanical?
2. Compare against the author labels and compute agreement (Cohen's κ on the subset).
3. Adjudicate disagreements by discussion. If a label changes, update `golden_threads.json` and re-run `python eval/run_eval.py` so the gap precision and recall reflect the corrected labels.
4. Report the agreement number alongside the eval results.

## Denominators (WRITEUP §5)
- Grounded cases: **5** · Fabrication cases: **6** · Pipeline cases: **2** (`eval/golden.json`).
- Golden why-threads: **5** (4 decisions + 1 chore decoy) (`agent/fixtures/golden_threads.json`).

These sets are small and curated. We report them as a re-runnable, transparent measurement rather than a benchmark. The citation labels (§1) are the unfakeable core; the why-labels (§2) are the ones the protocol above guards.