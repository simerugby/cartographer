"""The advisory LLM-judge (D4 — the two-layer verifier's second layer). ADVISORY ONLY: it gives a
second opinion on a gate-ACCEPTED answer but NEVER changes the deterministic verdict, and it is kept
separate from the authoritative gate (which alone decides ACCEPT/REJECT)."""
from __future__ import annotations

import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.index import WerkzeugIndex  # noqa: E402
from agent.judge import advisory_judge  # noqa: E402
from agent.llm import get_provider  # noqa: E402
from agent.pipeline import answer_why, judge_answer  # noqa: E402

GROUNDED_Q = "Why does werkzeug.local use ContextVars instead of thread-local storage?"
REFUSE_Q = "Why does werkzeug.local depend on Redis for storage?"


def test_judge_is_advisory_on_a_grounded_answer():
    """The cached grounded answer gets a second opinion (agrees) — the gate's verdict stays unchanged."""
    index = WerkzeugIndex.load()
    a = answer_why(GROUNDED_Q, index, get_provider())  # cached
    assert a.route == "answer" and a.citation  # the deterministic gate's AUTHORITATIVE verdict
    v = judge_answer(a, index, get_provider())
    assert v is not None and isinstance(v["agrees"], bool) and isinstance(v["note"], str)
    assert a.route == "answer" and a.citation  # the advisory layer did not (cannot) change it


def test_judge_returns_none_for_a_refusal():
    """The advisory judge never runs on a refusal — it can only caution an accept, never upgrade a gap."""
    index = WerkzeugIndex.load()
    a = answer_why(REFUSE_Q, index, get_provider())
    assert a.route == "gap"
    assert judge_answer(a, index, get_provider()) is None


def test_judge_never_imports_the_authoritative_gate():
    """The advisory LLM layer must stay separate from the deterministic gate (the firewall)."""
    tree = ast.parse((Path(__file__).resolve().parents[1] / "agent" / "judge.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            assert "gate" not in mod and "grounding" not in mod, f"forbidden import-from {mod}"
        if isinstance(node, ast.Import):
            for n in node.names:
                assert "gate" not in n.name and "grounding" not in n.name, f"forbidden import {n.name}"


def test_malformed_judge_response_is_a_noop_agreement():
    """A non-object advisory response degrades to a no-op agreement — it never blocks a real answer."""
    class _Bad:
        def generate(self, model: str, prompt: str) -> str:
            return "[1, 2, 3]"  # valid JSON, not an object

    assert advisory_judge("claim", "sym", "span", _Bad()) == {"agrees": True, "note": ""}
