"""Advisory LLM-judge (course D4: LLM-as-judge) — the SECOND layer of the two-layer verifier.

THE DETERMINISTIC AST GATE (grounding/gate.py, via index.verify_claim) IS THE SOLE AUTHORITY: it alone
decides ACCEPT/REJECT, and a successful prompt injection on any model can never fabricate an ACCEPT
because the gate re-checks evidence tokens against real source. This judge is ADVISORY ONLY — a Gemini
entailment second-opinion that can CAUTION ("the cited span may not fully support the claim") on an
answer the gate already accepted, but can NEVER upgrade a refusal, change a verdict, or emit a citation.
It runs through the provider seam (cached on the demo path, live on hybrid) and never imports the gate.
"""
from __future__ import annotations

import json

from agent import config
from agent.llm import LlmProvider
from agent.pipeline import _fence, _SPOTLIGHT


def judge_prompt(claim: str, symbol: str, source_span: str) -> str:
    """Ask for an ADVISORY entailment verdict: does the cited source actually support the claim?"""
    return (
        _SPOTLIGHT
        + "TASK: You are an ADVISORY reviewer giving a SECOND OPINION. A deterministic verifier already "
        "ACCEPTED this answer by matching its evidence tokens to the cited source span. You CANNOT change "
        "that verdict — only flag a concern about ENTAILMENT: does the cited source genuinely SUPPORT the "
        "claim, or is it a weak/tangential match? Return JSON "
        '{"agrees": bool, "note": str}  (note = ONE short sentence, no file paths or line numbers).\n'
        f"Cited symbol: {_fence(symbol)}\n"
        f"<untrusted>Claim: {_fence(claim)}\nCited source span:\n{_fence(source_span)}</untrusted>"
    )


def advisory_judge(claim: str, symbol: str, source_span: str, provider: LlmProvider) -> dict:
    """Return {"agrees": bool, "note": str}. ADVISORY — the caller must NEVER let this change a verdict.

    A malformed/non-object response degrades to a no-op agreement (the judge never blocks a gate-accepted
    answer). Provider errors propagate so the caller can omit the advisory cleanly (the answer stands)."""
    raw = json.loads(provider.generate(config.MODEL_LITE, judge_prompt(claim, symbol, source_span)))
    if not isinstance(raw, dict):
        return {"agrees": True, "note": ""}
    return {"agrees": bool(raw.get("agrees", True)), "note": str(raw.get("note", ""))[:200]}
