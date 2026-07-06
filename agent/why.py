"""Git-"why" layer: a deterministic decision-vs-chore screen over a PR/issue thread.

Reproduces the proven GATE B method (the grounding spike): rationale lives in
the PR/issue THREAD (body + comments), not the commit message. A thread substantively states a
*why* only when BOTH hold:
  1. it is not a mechanical chore by title (remove/bump/rename/reformat/merge/release/…), and
  2. it carries >= MIN_DISTINCT_MARKERS distinct rationale markers (because / rather than /
     instead / trade-off / rfc / deprecate / backward / incompat / in order to / so that / …).
Otherwise REFUSE -> the question becomes a bus-factor gap. This is a high-precision screen
(necessary, not sufficient); the Gemini LLM-judge is advisory on top (SPEC §2). Markers are matched
case-insensitively at a word start (prefix/stem — see the `RATIONALE_MARKERS` comment), deliberately
looser than the AST gate's strict whole-token rule because these are prose, not identifiers.
"""
from __future__ import annotations

import re
from typing import NamedTuple

# Rationale discourse markers (stems — matched at a word start, so "deprecate" catches
# "deprecated"/"deprecating", "incompat" catches "incompatible", "backward" catches "backwards").
# This is prose-marker matching, deliberately looser than the AST gate's strict whole-token rule.
RATIONALE_MARKERS: tuple[str, ...] = (
    "because", "since", "in order to", "so that", "to avoid", "avoid",
    "instead", "rather than", "as opposed to", "trade-off", "tradeoff",
    "the reason", "we chose", "we decided", "this allows", "this lets",
    "prefer", "due to", "rfc", "deprecat", "backward",
    "incompat", "otherwise",
)
MIN_DISTINCT_MARKERS = 2

# Conventional chore titles — mechanical, never a design decision regardless of stray markers.
_CHORE_TITLE = re.compile(
    r"^\s*(remove|delete|drop|bump|upgrade|update|pin|reformat|rename|cleanup|clean up|"
    r"merge|revert|typo|lint|format|style|chore|release|changelog|docs?)\b",
    re.IGNORECASE,
)


class RationaleVerdict(NamedTuple):
    is_decision: bool
    markers: list[str]   # distinct rationale markers found, in declared order
    chore_title: bool


def find_markers(text: str) -> list[str]:
    """Distinct rationale markers present, matched at a word start (prefix/stem matching)."""
    low = text.lower()
    found: list[str] = []
    for m in RATIONALE_MARKERS:
        if re.search(rf"(?<!\w){re.escape(m)}", low):
            found.append(m)
    return found


def assess_rationale(title: str, thread_text: str) -> RationaleVerdict:
    """Decision iff (not a chore by title) AND (>= MIN_DISTINCT_MARKERS rationale markers)."""
    chore = bool(_CHORE_TITLE.search(title or ""))
    markers = find_markers(f"{title}\n{thread_text}")
    is_decision = (not chore) and len(markers) >= MIN_DISTINCT_MARKERS
    return RationaleVerdict(is_decision=is_decision, markers=markers, chore_title=chore)
