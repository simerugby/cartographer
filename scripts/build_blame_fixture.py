#!/usr/bin/env python3
"""Capture per-module ownership for the bus-factor gap report (run once, gh authed + network).

For each cited module, counts commit authors via `gh api` and records the dominant author —
**PSEUDONYMIZED** (a tool about single-points-of-failure must never expose real individuals; SPEC §8) —
plus the blame concentration (bus-factor) and last-touched date, into committed `agent/fixtures/blame.json`.
After this runs, the gap report is NETWORK-FREE. Re-run to refresh.

Usage:  cartographer/.venv/Scripts/python.exe cartographer/scripts/build_blame_fixture.py
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

REPO = "pallets/werkzeug"
PINNED_SHA = "c1a26b45fb06d5e086b4d6be820c3302f588d815"  # tag 3.1.8 — pin history so re-runs are deterministic
FIX = Path(__file__).resolve().parents[1] / "agent" / "fixtures"


def gh(*args: str) -> str:
    return subprocess.run(["gh", "api", *args], capture_output=True, text=True, check=True).stdout


def pseudonym(login: str) -> str:
    """Stable, non-reversible pseudonym — never the real login."""
    return "keeper-" + hashlib.sha256(login.encode()).hexdigest()[:6]


def main() -> int:
    # Ownership for ALL captured modules (not just the cited core) so every module that can yield a
    # PARTIAL has a pseudonymized sole-keeper -> a credible knowledge-risk row.
    modules = sorted(json.loads((FIX / "werkzeug_sources.json").read_text(encoding="utf-8"))["files"])
    blame: dict[str, dict] = {}
    for path in modules:
        commits = json.loads(gh(f"repos/{REPO}/commits?path={path}&sha={PINNED_SHA}&per_page=100"))
        logins = [c["author"]["login"] for c in commits
                  if c.get("author") and c["author"].get("login")]
        if not logins:
            continue
        counts = Counter(logins)
        top_login, top_n = counts.most_common(1)[0]
        last_touched = commits[0]["commit"]["author"]["date"][:10]  # newest first
        concentration = round(top_n / len(logins), 2)
        blame[path] = {
            "sole_keeper": pseudonym(top_login),
            "concentration": concentration,           # share of commits by the top author
            "contributors": len(counts),
            "commits_sampled": len(logins),
            "last_touched": last_touched,
        }
        print(f"  {path}: keeper={blame[path]['sole_keeper']} "
              f"concentration={concentration} contributors={len(counts)} last={last_touched}")

    (FIX / "blame.json").write_text(
        json.dumps({"repo": REPO, "note": "owners pseudonymized; commit data is public", "modules": blame},
                   indent=2) + "\n", encoding="utf-8")
    print(f"\nWrote ownership for {len(blame)} modules (pseudonymized) to blame.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
