"""Cartographer grounding gate — refuse-to-fabricate.

A claim about code is GROUNDED only if every piece of its evidence appears as a WHOLE
identifier token that REAL code in the cited source span references. Comments and
docstrings are excluded. This is a deterministic, auditable *high-precision fabrication
trap* (necessary, not sufficient): it bounds one failure mode — a claim citing tokens
that no real code in the span uses — and makes no claim of semantic entailment. The
"does this span actually answer the question" layer is an advisory LLM-judge on top.

Public, stdlib-only, no project dependencies.
"""
from __future__ import annotations

import ast
import re
import textwrap
from typing import NamedTuple

_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


class Verdict(NamedTuple):
    decision: str           # "ACCEPT" | "REJECT"
    reason: str
    citation: str | None    # "name:start-end" or None
    # Per-evidence receipts: (token, matched, why) — the deterministic gate made visible. Trailing
    # optional so every existing caller (attribute access) stays compatible; the 13/13 test is untouched.
    checked: list | None = None


def _dotted_name(node: ast.Attribute) -> str | None:
    """Reconstruct a dotted path like 'html.unescape' from an Attribute chain."""
    parts: list[str] = []
    cur: ast.AST = node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
        return ".".join(reversed(parts))
    return None


def _docstring_constant_ids(tree: ast.AST) -> set[int]:
    """id() of every Constant node that is a module/func/class docstring (to exclude)."""
    skip: set[int] = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = getattr(n, "body", [])
            if (body and isinstance(body[0], ast.Expr)
                    and isinstance(getattr(body[0], "value", None), ast.Constant)
                    and isinstance(body[0].value.value, str)):
                skip.add(id(body[0].value))
    return skip


def grounded_tokens(span_src: str) -> set[str]:
    """Identifier-like tokens that REAL code in the span references.

    Comments are excluded automatically (not in the AST). Docstrings are excluded
    explicitly. String literals that are NOT docstrings contribute their words.
    """
    tree = ast.parse(textwrap.dedent(span_src))
    skip = _docstring_constant_ids(tree)
    toks: set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Name):
            toks.add(n.id)
        elif isinstance(n, ast.Attribute):
            toks.add(n.attr)
            dotted = _dotted_name(n)
            if dotted:
                toks.add(dotted)
        elif isinstance(n, ast.arg):
            toks.add(n.arg)
        elif isinstance(n, ast.keyword) and n.arg:
            toks.add(n.arg)
        elif isinstance(n, ast.alias):
            toks.add((n.asname or n.name).split(".")[0])
            toks.add(n.name)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            toks.add(n.name)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in skip:
            toks.update(_IDENT.findall(n.value))
    for t in list(toks):
        if "." in t:
            toks.update(_IDENT.findall(t))
    return toks


def index_symbols(src: str) -> dict[str, list[tuple[int, int, str]]]:
    """symbol -> [(start_line, end_line, source_span), ...] using exact AST ranges. A name can have
    MULTIPLE definitions (e.g. an overloaded `match` or a re-defined helper); ALL are kept so the gate
    verifies against the right one instead of last-wins (which could ground a claim against the wrong
    same-named definition). Modules with no duplicate names yield single-element lists -> identical
    behavior to before."""
    lines = src.splitlines()
    out: dict[str, list[tuple[int, int, str]]] = {}
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            s, e = node.lineno, getattr(node, "end_lineno", node.lineno)
            out.setdefault(node.name, []).append((s, e, "\n".join(lines[s - 1:e])))
    return out


def _fmt_missing(missing: list[str]) -> str:
    """Compact the ungrounded tokens for the human-readable reason — single-line, per-token length-capped,
    and count-limited — so a draft that returned a docstring/source fragment as 'evidence' can't dump a
    wall of text into the gap report. Short identifier evidence (the demo path) renders unchanged."""
    shown = []
    for t in missing[:4]:
        one = " ".join(str(t).split())  # collapse newlines/runs of whitespace to one line
        shown.append(one[:40] + "…" if len(one) > 40 else one)
    extra = f" (+{len(missing) - 4} more)" if len(missing) > 4 else ""
    return "[" + ", ".join(repr(x) for x in shown) + "]" + extra


def _check_evidence(span: str, evidence: list[str]) -> tuple[list, list]:
    """Return (checked-receipts, missing) for one definition's span. Whole-token grounding only."""
    allowed = grounded_tokens(span)
    checked: list[tuple[str, bool, str]] = []
    missing: list[str] = []
    for item in evidence:
        words = _IDENT.findall(item)
        if item in allowed:
            checked.append((item, True, "referenced as a whole token by real code in the span"))
        elif words and all(w in allowed for w in words):
            checked.append((item, True, "all parts referenced as whole tokens by real code"))
        else:
            checked.append((item, False, "not referenced by real code in the span "
                                         "(docstrings/comments excluded)"))
            missing.append(item)
    return checked, missing


def verify(index: dict, src_name: str, symbol: str, evidence: list[str]) -> Verdict:
    """ACCEPT only if every evidence item is grounded as a WHOLE token in real code. For a symbol with
    several definitions, ACCEPT if ANY definition fully grounds the evidence (citing THAT definition);
    otherwise REJECT, reporting the closest definition's receipts. A single definition behaves exactly
    as before."""
    cands = index.get(symbol)
    if not cands:
        return Verdict("REJECT", f"no symbol '{symbol}' exists to cite", None, [])
    best: tuple[int, str, list] | None = None  # (missing_count, cite, checked) for the REJECT receipts
    for s, e, span in cands:
        cite = f"{src_name}:{s}-{e}"
        checked, missing = _check_evidence(span, evidence)
        if not missing:
            return Verdict("ACCEPT", f"grounded in {cite}", cite, checked)  # grounded in THIS definition
        if best is None or len(missing) < best[0]:
            best = (len(missing), cite, checked)
            best_missing = missing
    cite, checked = best[1], best[2]
    return Verdict("REJECT", f"{cite} does not ground {_fmt_missing(best_missing)} in real code "
                             f"(docstrings/comments excluded)", cite, checked)


def old_substring_verdict(index: dict, symbol: str, evidence: list[str]) -> str:
    """The naive gate this one replaces: raw substring over the full span text (any matching def)."""
    if symbol not in index:
        return "REJECT"
    return "ACCEPT" if any(all(t in span for t in evidence) for _, _, span in index[symbol]) else "REJECT"
