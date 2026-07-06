"""Tests for the grounding gate.

Runs under pytest (`pytest -q grounding`) or directly (`python grounding/test_gate.py`,
which prints `RESULT: 13/13`). The 13 cases are 6 grounded controls (one per grounding
mechanism the AST indexer supports) and 7 refusals (one per fabrication / bypass class).
For each refusal the direct runner also prints the OLD naive substring gate's verdict, so
the hardening is visible, not asserted.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gate import index_symbols, old_substring_verdict, verify  # noqa: E402

# A self-contained fixture exercising every grounding mechanism and every bypass class.
FIXTURE = '''\
def upload_report(report, store):
    """Persist the report. (An earlier draft cached it in Redis.)"""
    # NOTE: an S3 backend and a Kalman smoother were considered but never added.
    bucket_S3_DISABLED = None          # decoy identifier that merely CONTAINS "S3"
    backend = LocalDisk()
    return backend.write(report)


def cache_layer():
    client = redis.Redis()
    return client.get("k")


def merge_rolling(cues):
    """Collapse rolling caption cues by max word-overlap."""
    committed = []
    for c in cues:
        words = c.split()
        committed.extend(words)
    return committed


def pseudonymize(name):
    return _digest(name.encode()).hexdigest()
'''

# 13 cases, every one a DISTINCT real gate behavior — 6 grounded controls (one per grounding
# mechanism the AST indexer supports) and 7 refusals (one per fabrication / bypass class). Each
# verdict is mechanically reproducible: `python grounding/test_gate.py` prints "RESULT: 13/13".
# (symbol, evidence, expected_verdict)
CASES = [
    # --- 6 grounded controls: distinct ways real code references a token ---
    ("merge_rolling", ["committed", "words"], "ACCEPT"),   # local Name bindings
    ("cache_layer", ["redis.Redis"], "ACCEPT"),            # dotted attribute, exact match
    ("cache_layer", ["client", "get"], "ACCEPT"),          # Name + attribute method call
    ("upload_report", ["report", "store"], "ACCEPT"),      # function arguments (ast.arg)
    ("upload_report", ["backend", "LocalDisk"], "ACCEPT"), # local var + instantiated class Name
    ("pseudonymize", ["_digest", "hexdigest"], "ACCEPT"),  # called callable + chained method attr
    # --- 7 refusals: each a bypass a naive substring gate would wave through ---
    ("upload_report", ["TensorFlow"], "REJECT"),           # fabrication: token absent everywhere
    ("upload_report", ["S3"], "REJECT"),                   # substring of bucket_S3_DISABLED
    ("upload_report", ["Redis"], "REJECT"),                # only in the docstring
    ("upload_report", ["Kalman"], "REJECT"),               # only in a comment
    ("merge_rolling", ["overlap"], "REJECT"),              # true claim, evidence only in docstring
    ("upload_report", ["backend", "S3"], "REJECT"),        # partial phrase: one token ungrounded
    ("ghost_symbol", ["report"], "REJECT"),                # no such symbol — no location to cite
]

_IDX = index_symbols(FIXTURE)


def test_all_cases():
    for symbol, evidence, expected in CASES:
        assert verify(_IDX, "fixture.py", symbol, evidence).decision == expected, (symbol, evidence)


def test_hardening_beats_old_gate():
    """The docstring/comment/substring bypasses are accepted by the old gate, rejected by the new."""
    for symbol, evidence in [("upload_report", ["S3"]),
                             ("upload_report", ["Redis"]),
                             ("upload_report", ["Kalman"])]:
        assert old_substring_verdict(_IDX, symbol, evidence) == "ACCEPT"
        assert verify(_IDX, "fixture.py", symbol, evidence).decision == "REJECT"


def test_duplicate_symbol_names_verify_against_the_right_definition():
    """A name with TWO definitions: evidence true only in the SECOND must ACCEPT (citing the second),
    and evidence in NEITHER must REJECT — proving the gate no longer last-wins onto the wrong span."""
    dup = (
        "def handle(req):\n"
        "    return parse_json(req)\n"
        "\n"
        "def handle(req, strict):\n"
        "    return validate_xml(req, strict)\n"
    )
    idx = index_symbols(dup)
    assert len(idx["handle"]) == 2, "both definitions of the duplicated name are kept"
    # 'validate_xml' lives only in the SECOND definition -> ACCEPT, cited to that definition's lines.
    v = verify(idx, "dup.py", "handle", ["validate_xml"])
    assert v.decision == "ACCEPT" and v.citation == "dup.py:4-5"
    # 'parse_json' lives only in the FIRST definition -> still ACCEPT, cited to the first.
    assert verify(idx, "dup.py", "handle", ["parse_json"]).citation == "dup.py:1-2"
    # a token in NEITHER definition -> REJECT.
    assert verify(idx, "dup.py", "handle", ["Redis"]).decision == "REJECT"


def _main() -> int:
    ok = 0
    for symbol, evidence, expected in CASES:
        v = verify(_IDX, "fixture.py", symbol, evidence)
        old = old_substring_verdict(_IDX, symbol, evidence)
        passed = v.decision == expected
        ok += passed
        flag = "  [old gate: ACCEPT]" if (old == "ACCEPT" and v.decision == "REJECT") else ""
        print(f"  [{'PASS' if passed else 'FAIL'}] expect={expected:6} got={v.decision:6}{flag} "
              f"| {symbol} <- {evidence}")
    total = len(CASES)
    print(f"\nRESULT: {ok}/{total} correct")
    return 0 if ok == total else 1


if __name__ == "__main__":
    raise SystemExit(_main())
