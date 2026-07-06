"""Compounding memory (course concept D3) — persisted bus-factor gaps across sessions.

The agent's verifier rejections compound: a gap discovered in one session is persisted, so a LATER
session recognizes the same "why" as already-flagged (SPEC §3 / §5: "ask the same gap in a 2nd session
-> it's already flagged"). This mirrors ADK's Session/Memory concept (Context Engineering, D3); here it
is a small, deterministic, offline-safe store keyed by the normalized question.
"""
from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from agent.gaps import GapRecord, rank


def _key(question: str) -> str:
    return " ".join(question.lower().split())


class GapMemory:
    """A persisted gap store. Construct a new instance to simulate a new session — it reads the
    same file, so prior sessions' gaps are already known.

    Single-process store (read-modify-write, last-write-wins, no file lock) — correct for the
    single-instance Cloud Run demo (uvicorn single-worker). Add a file lock before using --workers.
    """

    def __init__(self, path: str | Path):
        self._path = Path(path)
        self._store: dict[str, dict] = {}
        if self._path.exists():
            self._store = json.loads(self._path.read_text(encoding="utf-8"))

    def is_known(self, question: str) -> bool:
        return _key(question) in self._store

    def record(self, gap: GapRecord) -> bool:
        """Persist a gap. Returns True if newly added, False if it was already known (compounding)."""
        k = _key(gap.question)
        new = k not in self._store
        self._store[k] = asdict(gap)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(self._store, indent=2) + "\n", encoding="utf-8")
        return new

    def capture(self, question: str, answer: str, name: str | None = None,
                identity: str | None = None, questions: list[str] | None = None) -> GapRecord | None:
        """Knowledge-capture loop: attach a recovered rationale to an existing gap, flipping it to
        RECOVERED. `identity` is the VERIFIED pseudonymized caller hash (the real, non-forgeable
        attribution); `name` is an optional SELF-REPORTED display name (rendered as such). Returns the
        updated GapRecord, or None if no gap is known for this question."""
        k = _key(question)
        row = self._store.get(k)
        if row is None:
            return None
        row["captured_answer"] = answer
        row["captured_by"] = identity or "anonymous"   # verified hash, never client-controlled
        row["captured_name"] = name or None            # self-reported, may be absent
        row["captured_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        row["recovered"] = True
        if questions is not None:
            row["capture_questions"] = questions
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(self._store, indent=2) + "\n", encoding="utf-8")
        return GapRecord(**row)

    def gaps(self) -> list[GapRecord]:
        return rank([GapRecord(**v) for v in self._store.values()])
