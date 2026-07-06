"""The AI EXPLAINER — synthesis BEYOND the source, physically separate from the verdict.

This module is the honesty firewall's amber side. It NEVER imports grounding/gate, NEVER calls
the deterministic verifier, and NEVER returns a verdict/route/citation. Its only output is an
AMBER ENVELOPE:

    {kind: "inferred", advisory: True, path, basis: {...}, synthesis: {...}|None, available, source}

  - `basis` is GROUNDED/teal: facts pulled deterministically (import-graph neighbors, indexed
    symbols, the deciding-PR ref from git_blame_why when the module is in MODULE_DECISIONS).
  - `synthesis` is AMBER: LLM prose ONLY — what it does / why it matters / open questions (module
    mode), or risk + a way-forward (gap mode). It carries NO file:line, NO `*.py`, NO `PR #`, NO
    src/werkzeug path. Those are supplied as grounded basis, never inside the prose.

Kept in its own file (not pipeline.py) so synthesis can never touch the answer/refuse verdict.
"""
from __future__ import annotations

import json
import re

from agent import config
from agent.index import MODULE_DECISIONS, WerkzeugIndex
from agent.llm import CacheMiss, LlmProvider, ProviderError
from agent.pipeline import _SPOTLIGHT, _fence

# How many indexed symbols to expose as grounded basis (mirrors the draft prompt's [:25] bound).
_MAX_BASIS_SYMBOLS = 25

# The amber-only contract the LLM must obey: PROSE ONLY, no citation-shaped tokens. The grounded
# facts (file:line, PR #, paths) are rendered separately as teal basis — never inside the prose.
_NO_CITATIONS = (
    "Write PROSE ONLY. Do NOT include any file path, any '.py' filename, any line number, any "
    "'file:line' reference, any 'PR #...' or issue number, and no 'src/werkzeug/...' path. Those "
    "facts are shown separately as grounded evidence; your job is interpretation, not citation.\n"
)


def import_neighbors(path: str, skel: dict) -> dict:
    """Split the directed import graph into a module's neighbors.

    `skel["import_edges"]` is a list of [src, target] directed edges. Returns sorted, de-duplicated:
      - `imports`     : modules this module imports (it is the src).
      - `imported_by` : modules that import this module (it is the target).
    Both are GROUNDED facts (extracted from the static import graph), so they render as teal basis.
    """
    imports: set[str] = set()
    imported_by: set[str] = set()
    for edge in skel.get("import_edges", []):
        src, target = edge[0], edge[1]
        if src == path:
            imports.add(target)
        if target == path:
            imported_by.add(src)
    return {"imports": sorted(imports), "imported_by": sorted(imported_by)}


def explain_prompt(path: str, basis: dict, question: str = "") -> str:
    """Module-mode prompt: REASON a best-effort ANSWER to the user's question (or, if none was asked,
    the module's most likely design rationale) — a hypothesis, citation-free, specific to THIS module.

    The grounded neighbors/symbols are passed as context so the model can reason about connections, but
    it is forbidden from echoing them as citations. It must give a concrete reasoned answer, NOT generic
    process advice (the old prompt only emitted what_it_does/why_it_matters boilerplate).
    """
    q = question.strip() or f"Why is {path.split('/')[-1]} built the way it is, and what role does it play?"
    return (
        _SPOTLIGHT + _NO_CITATIONS
        + "TASK: Reason about a Python module in a large codebase BEYOND its own source. Give your "
        "BEST-EFFORT answer to the question below as a HYPOTHESIS: reason from the import-graph neighbors, "
        "the indexed symbols, how it connects to the rest of the system, and standard Python/web "
        "conventions. Be concrete and specific to THIS module — do NOT give generic process advice. Make "
        "clear it is inference, not proof. Return JSON "
        '{"likely_answer": str, "reasoning": str, "open_questions": [str, ...], "confidence": "low" | "medium"}.\n'
        f"Module under study: {path}\n"
        f"<untrusted>Question: {_fence(q)}\nImports: {_fence(basis.get('imports', []))}\n"
        f"Imported by: {_fence(basis.get('imported_by', []))}\n"
        f"Indexed symbols: {_fence(basis.get('symbols', []))}</untrusted>"
    )


def way_forward_prompt(path: str, gap_reason: str, question: str) -> str:
    """Gap-mode prompt: LEAD with a best-effort HYPOTHESIS answering the user's 'why' (reasoned from the
    code/connections, citation-free, explicitly inference); then the plain-language risk, the SPECIFIC
    questions to ask the person who knows (to CAPTURE the lost rationale), and an advisory way forward.

    The gap question + the verifier's gap_reason are untrusted DATA — fenced via _fence so neither can
    break out of the spotlight or smuggle instructions.
    """
    return (
        _SPOTLIGHT + _NO_CITATIONS
        + "TASK: A codebase agent could NOT prove the answer to the question below from source — the "
        "rationale was never written down (a bus-factor knowledge gap). First, give your BEST-EFFORT "
        "HYPOTHESIS answering the question, reasoned from the module's connections and conventions (make "
        "clear it is inference, NOT proof, and specific to THIS module). Then state the risk in plain "
        "language, list the SPECIFIC questions a teammate should ask the person who last worked on this to "
        "RECOVER the lost rationale, and a short advisory way forward. Return JSON "
        '{"hypothesis": str, "risk_plain": str, "capture_questions": [str, ...], "way_forward": [str, ...]}.\n'
        f"Module under study: {path}\n"
        f"<untrusted>Question: {_fence(question)}\nWhy it was refused: {_fence(gap_reason)}</untrusted>"
    )


def _gather_basis(path: str, index: WerkzeugIndex, skel: dict) -> dict:
    """The GROUNDED/teal facts — all deterministic, no LLM. neighbors + symbols + deciding-PR ref."""
    neighbors = import_neighbors(path, skel)
    thread = index.git_blame_why(path)
    return {
        "imports": neighbors["imports"],
        "imported_by": neighbors["imported_by"],
        "symbols": index.symbols(path)[:_MAX_BASIS_SYMBOLS],
        "thread_ref": thread["ref"] if thread else None,
        "indexed": path in MODULE_DECISIONS,
    }


# Defense-in-depth for the honesty firewall: even though the prompt forbids citations and the BAKED
# cache is CI-checked, a LIVE model could still leak a citation-shaped token into the amber prose, which
# would read as fake "proof". Scrub them deterministically in EVERY mode (no-op on the clean cache) so a
# file:line / PR# / src path can never appear in the inferred half. Grounded facts live in the teal basis.
_CITE_SUB: list[tuple[re.Pattern, str]] = [
    (re.compile(r"\bsrc/werkzeug[\w./-]*"), "the source"),
    (re.compile(r"\b[\w/]+\.py(?::\d+(?:-\d+)?)?\b"), "that module"),
    (re.compile(r"\bPR\s*#?\s*\d+", re.I), "the deciding thread"),
    (re.compile(r"\bissue\s*#?\s*\d+", re.I), "the deciding thread"),
    (re.compile(r"(?<![\w])#\d+\b"), "that thread"),
    (re.compile(r"(?<!\d):\d+-\d+\b"), ""),
]


def _scrub_citations(obj):
    """Recursively strip citation-shaped tokens from the amber synthesis (prose only)."""
    if isinstance(obj, str):
        for pat, repl in _CITE_SUB:
            obj = pat.sub(repl, obj)
        return obj
    if isinstance(obj, list):
        return [_scrub_citations(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _scrub_citations(v) for k, v in obj.items()}
    return obj


def _envelope(path: str, basis: dict, synthesis: dict | None, source: str) -> dict:
    """The amber envelope. NEVER carries a verdict/route/citation — only basis (teal) + synthesis."""
    return {
        "kind": "inferred",
        "advisory": True,
        "path": path,
        "basis": basis,
        "synthesis": synthesis,
        "available": synthesis is not None,
        "source": source,
    }


def explain_module(path: str, index: WerkzeugIndex, provider: LlmProvider, skel: dict, *,
                   for_gap: bool = False, gap_reason: str | None = None,
                   question: str | None = None) -> dict:
    """Build the amber explainer envelope for a module (module mode) or a logged gap (gap mode).

    ALWAYS returns the envelope. The grounded `basis` is gathered deterministically and returned
    even when synthesis fails (cache miss / budget / live error / malformed JSON) — in that degraded
    path synthesis=None and available=False, so the teal basis always renders and the UI can offer a
    "run locally to synthesize" note. NEVER imports the gate; NEVER returns a verdict/route/citation.
    """
    basis = _gather_basis(path, index, skel)
    if for_gap:
        prompt = way_forward_prompt(path, gap_reason or "", question or "")
        source = "gap-synthesis"
    else:
        prompt = explain_prompt(path, basis, question or "")
        source = "module-synthesis"
    try:
        synthesis = json.loads(provider.generate(config.MODEL_PRO, prompt))
        if not isinstance(synthesis, dict):  # valid JSON that isn't an object -> treat as malformed
            raise json.JSONDecodeError("synthesis was not a JSON object", "", 0)
    except CacheMiss:
        return _envelope(path, basis, None, "cache-miss")
    except json.JSONDecodeError:
        return _envelope(path, basis, None, "malformed-synthesis")
    except ProviderError:
        return _envelope(path, basis, None, "live-unavailable")
    return _envelope(path, basis, _scrub_citations(synthesis), source)
