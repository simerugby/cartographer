"""Bus-factor gap report. A credible gap is the INTERSECTION (SPEC §3):
  (a) a real "why" question, (b) the verifier provably REFUSED it, (c) single-owner / high blame
  concentration. Owners are PSEUDONYMIZED (a tool about single-points-of-failure must never expose
  individuals — SPEC §8). Rows rank by bus-factor risk so the riskiest unrecoverable knowledge surfaces first.

Two kinds of row (SPEC §3): kind="refused" is a true gap (the verifier REJECTED — condition (b) met);
kind="undocumented" is the milder knowledge-risk from a `partial` answer (the verifier ACCEPTED a
file:line mechanism but no commit/PR records the *why*). Only "refused" rows are §3 gaps; "undocumented"
rows are shown alongside but MUST NOT be counted as gaps in the eval precision/recall denominator.
"""
from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.pipeline import Answer  # noqa: E402

_BLAME = Path(__file__).resolve().parent / "fixtures" / "blame.json"


def _blame() -> dict:
    data = json.loads(_BLAME.read_text(encoding="utf-8"))
    return data["modules"]


def risk_bars(concentration: float) -> int:
    """1–3 bars: the more one keeper owns, the higher the bus-factor risk."""
    return 3 if concentration >= 0.75 else 2 if concentration >= 0.5 else 1


@dataclass
class GapRecord:
    question: str
    why_unrecoverable: str   # the verifier's verdict reason
    module: str | None
    sole_keeper: str         # pseudonymized
    concentration: float     # share of commits by the top author (0..1)
    last_touched: str
    risk: int                # 1..3 bars
    kind: str = "refused"    # "refused" = a §3 gap (verifier REJECTED) | "undocumented" = a `partial`
    # Knowledge-capture loop: once a teammate records the lost rationale, the gap is RECOVERED. New
    # fields have defaults so old gaps.json rows load (GapRecord(**v)) and positional ctors still work.
    captured_answer: str | None = None
    captured_by: str | None = None          # the VERIFIED pseudonymized identity hash (not forgeable)
    captured_name: str | None = None        # an optional SELF-REPORTED display name (shown as such)
    captured_at: str | None = None          # ISO-8601 UTC
    recovered: bool = False
    capture_questions: list = field(default_factory=list)  # AI-proposed questions to ask the keeper


def build_gap(answer: Answer, blame: dict | None = None) -> GapRecord | None:
    """Turn a REFUSED ('gap') or grounded-but-undocumented ('partial') answer into a ranked,
    owner-attributed bus-factor row (or None if it fully answered / has no owner data).

    kind="refused" is a true SPEC §3 gap (the verifier provably rejected). kind="undocumented" is the
    milder knowledge-risk of a `partial` (mechanism grounded at a file:line, but the *why* was never
    written down). Both need owner/blame data (condition (c)); a row without it is hollow -> None.
    """
    if answer.route not in ("gap", "partial"):
        return None
    blame = _blame() if blame is None else blame
    b = blame.get(answer.module or "", {})
    if not b:
        return None  # condition (c) fails: no owner/blame data => not a credible bus-factor row
    conc = float(b.get("concentration", 0.0))
    return GapRecord(
        question=answer.question,
        why_unrecoverable=answer.reason,
        module=answer.module,
        sole_keeper=b.get("sole_keeper", "unknown"),
        concentration=conc,
        last_touched=b.get("last_touched", "?"),
        risk=risk_bars(conc),
        kind="refused" if answer.route == "gap" else "undocumented",
    )


def rank(gaps: list[GapRecord]) -> list[GapRecord]:
    """Riskiest first (highest blame concentration)."""
    return sorted(gaps, key=lambda g: g.concentration, reverse=True)


def to_row(g: GapRecord) -> dict:
    return asdict(g)
