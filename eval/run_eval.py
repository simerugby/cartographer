#!/usr/bin/env python3
"""Eval gate (course concept D4) — the CI headline, with honest denominators.

Metrics (all re-runnable; the first two need NO LLM, so they are unfakeable):
  1. 0 fabrications        — every fabrication case is REJECTED by the deterministic gate.
  2. refusal pass^k (k>=5) — every must-refuse case rejects on EVERY one of k runs.
  3. answer-coverage       — grounded cases ACCEPTED with a citation (false-refusal = 1 - coverage).
  4. gap precision/recall  — decision-vs-chore on the labeled golden threads (a refused 'why' = a gap).
  5. pipeline cases        — the cached agent answers/refuses the demo questions correctly (offline).

`python eval/run_eval.py --gate` exits non-zero if any threshold fails (blocks merge).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT))
from agent.index import WerkzeugIndex  # noqa: E402
from agent.llm import ProviderError, get_provider  # noqa: E402
from agent.pipeline import answer_why, judge_answer  # noqa: E402
from agent.why import assess_rationale  # noqa: E402

_EVAL = _ROOT / "eval"
REFUSAL_K = 5


def _load_golden() -> dict:
    return json.loads((_EVAL / "golden.json").read_text(encoding="utf-8"))


def _audited_on() -> str:
    fixture_bytes = (_ROOT / "agent/fixtures/werkzeug_sources.json").read_bytes()
    sha = json.loads(fixture_bytes).get("pinned_sha", "?")[:10]
    disk = hashlib.sha256(fixture_bytes).hexdigest()[:10]  # independent integrity, not self-reported
    try:
        repo = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=_ROOT,
                              capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        repo = "unknown"
    return f"werkzeug@{sha} (fixture sha256 {disk}) · repo@{repo}"


def evaluate(index: WerkzeugIndex | None = None) -> dict:
    index = index or WerkzeugIndex.load()
    g = _load_golden()

    # 1. 0 fabrications (deterministic gate, no LLM).
    fabs = g["fabrication_cases"]
    fab_accepted = [c for c in fabs
                    if index.verify_claim(c["path"], c["symbol"], c["evidence"]).decision != "REJECT"]

    # 2. refusal pass^k: every must-refuse case rejects on every run.
    refusal_fail = 0
    for c in fabs:
        for _ in range(REFUSAL_K):
            if index.verify_claim(c["path"], c["symbol"], c["evidence"]).decision != "REJECT":
                refusal_fail += 1

    # 3. answer-coverage on grounded cases.
    grounded = g["grounded_cases"]
    grounded_ok = [c for c in grounded
                   if index.verify_claim(c["path"], c["symbol"], c["evidence"]).decision == "ACCEPT"]

    # 4. gap precision/recall — RUN the live decision-vs-chore detector (assess_rationale) on each
    #    thread (a refused 'why' = a gap), so a why.py regression is caught (not a static label check).
    threads = json.loads((_ROOT / "agent/fixtures/golden_threads.json").read_text(encoding="utf-8"))["threads"]

    def _is_gap(t: dict) -> bool:
        return not assess_rationale(t["title"], t["thread_text"]).is_decision

    tp = sum(1 for t in threads if _is_gap(t) and t["expected"] == "chore")
    fp = sum(1 for t in threads if _is_gap(t) and t["expected"] != "chore")
    fn = sum(1 for t in threads if (not _is_gap(t)) and t["expected"] == "chore")
    true_gaps = sum(1 for t in threads if t["expected"] == "chore")
    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 1.0

    # 5. pipeline cases (cached, offline).
    provider = get_provider()
    pipe_fail = []
    for c in g["pipeline_cases"]:
        a = answer_why(c["question"], index, provider)
        ok = (a.route == c["expect_route"] and a.citation == c["expect_citation"]
              and a.thread_ref == c["expect_thread"])
        if not ok:
            pipe_fail.append(c["question"])

    # 6. Advisory LLM-judge agreement (D4 — the two-layer verifier's second layer). ADVISORY ONLY: this
    #    measures how often the LLM-judge concurs with a gate-ACCEPTED answer; it NEVER gates fabrications
    #    (that stays the deterministic, LLM-free gate above). Runs over the cached grounded golden answers.
    gq = json.loads((_ROOT / "agent/fixtures/golden_questions.json").read_text(encoding="utf-8"))["questions"]
    judge_total = judge_agreed = 0
    for q in (x for x in gq if x.get("type") == "grounded"):
        a = answer_why(q["question"], index, provider)
        if a.route not in ("answer", "partial"):
            continue
        try:
            v = judge_answer(a, index, provider)
        except ProviderError:
            v = None
        if v is not None:
            judge_total += 1
            judge_agreed += 1 if v.get("agrees") else 0

    return {
        "audited_on": _audited_on(),
        "fabrications_accepted": len(fab_accepted), "fabrications_total": len(fabs),
        "refusal_passk_failures": refusal_fail, "refusal_k": REFUSAL_K,
        "answer_coverage": (len(grounded_ok), len(grounded)),
        "gap_precision": precision, "gap_recall": recall, "true_gaps": true_gaps,
        "pipeline_failures": pipe_fail, "pipeline_total": len(g["pipeline_cases"]),
        "judge_agreed": judge_agreed, "judge_total": judge_total,
    }


def gate_passes(m: dict) -> bool:
    """All thresholds AND minimum denominators (so an empty/truncated golden set can't pass vacuously)."""
    cov_ok, cov_tot = m["answer_coverage"]
    return (m["fabrications_total"] >= 5 and m["fabrications_accepted"] == 0
            and m["refusal_k"] >= 5 and m["refusal_passk_failures"] == 0
            and cov_tot >= 5 and cov_ok == cov_tot
            and m["true_gaps"] >= 1 and m["gap_precision"] == 1.0 and m["gap_recall"] == 1.0
            and m["pipeline_total"] >= 2 and not m["pipeline_failures"]
            # Advisory LLM-judge: a lenient floor (it's a second opinion, not the fabrication authority).
            and m["judge_total"] >= 5 and (m["judge_agreed"] / max(1, m["judge_total"])) >= 0.8)


def _report(m: dict) -> None:
    cov_ok, cov_tot = m["answer_coverage"]
    print(f"Eval — as audited on {m['audited_on']}")
    print(f"  0 fabrications     : {m['fabrications_accepted']}/{m['fabrications_total']} accepted "
          f"(target 0) — deterministic gate, no LLM")
    print(f"  refusal pass^{m['refusal_k']}     : {m['refusal_passk_failures']} failures across "
          f"{m['fabrications_total']}x{m['refusal_k']} runs (target 0)")
    print(f"  answer-coverage    : {cov_ok}/{cov_tot} grounded cases cited "
          f"(false-refusal {cov_tot - cov_ok}/{cov_tot})")
    print(f"  gap precision/recall: {m['gap_precision']:.2f}/{m['gap_recall']:.2f} "
          f"({m['true_gaps']} true gap(s) in the labeled thread set)")
    print(f"  pipeline cases     : {m['pipeline_total'] - len(m['pipeline_failures'])}/"
          f"{m['pipeline_total']} correct (cached/offline)")
    print(f"  LLM-judge agreement: {m['judge_agreed']}/{m['judge_total']} grounded answers "
          f"(advisory 2nd layer — never gates fabrications)")
    print(f"\nEVAL GATE: {'GREEN' if gate_passes(m) else 'RED'}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gate", action="store_true", help="exit non-zero if any threshold fails")
    args = ap.parse_args()
    m = evaluate()
    _report(m)
    return 0 if (gate_passes(m) or not args.gate) else 1


if __name__ == "__main__":
    raise SystemExit(main())
