#!/usr/bin/env python3
"""Build the hermetic Werkzeug fixture (run once, with `gh` authed + network).

Captures, at a PINNED Werkzeug SHA, into committed JSON under `agent/fixtures/`:
  - golden_threads.json   : the golden "why" PR/issue threads (title + body + comments) with the
                            deterministic decision-vs-chore verdict from `agent/why.py`.
  - werkzeug_sources.json  : verbatim source of the cited modules at the pinned SHA.
After this runs, the agent + eval are NETWORK-FREE (they read the JSON). Re-run to refresh.

Usage:  cartographer/.venv/Scripts/python.exe cartographer/scripts/build_werkzeug_fixtures.py
"""
from __future__ import annotations

import base64
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.why import assess_rationale  # noqa: E402

REPO = "pallets/werkzeug"
PINNED_SHA = "c1a26b45fb06d5e086b4d6be820c3302f588d815"  # tag 3.1.8

# Golden set seeded by GATE B (the grounding spike). expected = ground-truth label.
GOLDEN = [
    {"ref": 1778, "expected": "decision", "topic": "locals on ContextVars"},
    {"ref": 2017, "expected": "decision", "topic": "Sans-IO multipart parsing"},
    {"ref": 1281, "expected": "decision", "topic": "bytecode URL builder"},
    {"ref": 3005, "expected": "decision", "topic": "subdomain_matching param"},
    {"ref": 3099, "expected": "chore", "topic": "remove deprecated code (negative case)"},
]

# All src/werkzeug/**/*.py modules at the pinned SHA are captured into werkzeug_sources.json (via
# list_modules() below) so the index can ground a live answer about ANY module (overhaul Phase 1).
# The 5 modules with a deciding golden thread (the citable "answer" core) are a subset — the source
# of truth for that subset is agent.index.MODULE_DECISIONS.

FIX = Path(__file__).resolve().parents[1] / "agent" / "fixtures"


def gh(*args: str) -> str:
    out = subprocess.run(["gh", "api", *args], capture_output=True, text=True, check=True)
    return out.stdout


def fetch_thread(ref: int) -> dict:
    # The issues endpoint serves both PRs and issues (a PR IS an issue) — uniform title/body/comments.
    issue = json.loads(gh(f"repos/{REPO}/issues/{ref}"))
    comments = json.loads(gh(f"repos/{REPO}/issues/{ref}/comments?per_page=100"))
    body = issue.get("body") or ""
    title = issue.get("title") or ""
    comment_text = "\n\n".join(c.get("body") or "" for c in comments)
    thread_text = f"{body}\n\n{comment_text}".strip()
    verdict = assess_rationale(title, thread_text)
    return {
        "ref": ref,
        "type": "pr" if issue.get("pull_request") else "issue",
        "title": title,
        "url": issue.get("html_url"),
        "n_comments": len(comments),
        "thread_text": thread_text,
        "markers": verdict.markers,
        "is_decision": verdict.is_decision,
        "chore_title": verdict.chore_title,
    }


def fetch_source(path: str) -> str:
    raw = json.loads(gh(f"repos/{REPO}/contents/{path}?ref={PINNED_SHA}"))
    return base64.b64decode(raw["content"]).decode("utf-8")


def list_modules() -> list[str]:
    """Every src/werkzeug/**/*.py module at the pinned SHA, sorted (deterministic)."""
    tree = json.loads(gh(f"repos/{REPO}/git/trees/{PINNED_SHA}?recursive=1"))["tree"]
    return sorted(e["path"] for e in tree
                  if e["path"].startswith("src/werkzeug/") and e["path"].endswith(".py"))


def main() -> int:
    FIX.mkdir(parents=True, exist_ok=True)

    threads = []
    print("== golden threads ==")
    for g in GOLDEN:
        t = fetch_thread(g["ref"])
        t["expected"] = g["expected"]
        t["topic"] = g["topic"]
        threads.append(t)
        ok = (t["is_decision"] and g["expected"] == "decision") or (
            not t["is_decision"] and g["expected"] == "chore")
        print(f"  [{'OK ' if ok else 'XX '}] #{t['ref']:<5} decision={t['is_decision']!s:5} "
              f"expected={g['expected']:8} markers={t['markers']}")

    (FIX / "golden_threads.json").write_text(
        json.dumps({"repo": REPO, "pinned_sha": PINNED_SHA, "threads": threads}, indent=2) + "\n",
        encoding="utf-8")

    print("== sources (all modules) ==")
    sources = {}
    for path in list_modules():
        src = fetch_source(path)
        sources[path] = src
        print(f"  {path}: {len(src)} chars")
    (FIX / "werkzeug_sources.json").write_text(
        json.dumps({"repo": REPO, "pinned_sha": PINNED_SHA, "files": sources}, indent=2) + "\n",
        encoding="utf-8")

    matches = sum(
        (t["is_decision"] and t["expected"] == "decision")
        or (not t["is_decision"] and t["expected"] == "chore")
        for t in threads)
    print(f"\nGATE B reproduction: {matches}/{len(threads)} labels match (decision-vs-chore screen)")
    return 0 if matches == len(threads) else 1


if __name__ == "__main__":
    raise SystemExit(main())
