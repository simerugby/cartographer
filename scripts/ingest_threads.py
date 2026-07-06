#!/usr/bin/env python3
"""Phase 9 (thread expansion): ingest more deciding Werkzeug PR/issue threads (run once, `gh` authed).

Moves several non-core modules from the amber `partial` state to a fully grounded `answer` by
recording the REAL deciding issue/PR thread for each — WITHOUT weakening the gate. Mirrors
`build_werkzeug_fixtures.fetch_thread` EXACTLY (same fields, same `assess_rationale` screen), then:

  1. Fetches each P9 thread (body + comments) at the live tip and runs the decision-vs-chore screen
     (`agent/why.py`). It HARD-FAILS if any thread is not `is_decision` (a non-decision recorded as a
     decision would create a false gap and break eval gap precision) — so the fixture can only ever
     contain real decisions.
  2. APPENDS the kept threads to `agent/fixtures/golden_threads.json`, preserving the existing 5
     (the frozen seed set) untouched and de-duplicating by ref (idempotent re-runs).

The module -> ref mapping (which module each thread decided) is committed in
`agent/index.MODULE_DECISIONS`; this script only writes the thread fixture (the source of truth for
the "why" text + the decision verdict). After it runs the agent + eval stay NETWORK-FREE.

Each thread's module was resolved from the deciding PR's changed `src/werkzeug/**/*.py` files (the
single primary file by churn) and verified to be one of the 52 indexed modules and not already in
MODULE_DECISIONS; an issue's module is the module its closing PR changed. See P9_PROVENANCE below.

Usage:  cartographer/.venv/Scripts/python.exe cartographer/scripts/ingest_threads.py
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.why import assess_rationale  # noqa: E402

REPO = "pallets/werkzeug"
PINNED_SHA = "c1a26b45fb06d5e086b4d6be820c3302f588d815"  # tag 3.1.8 (matches the source fixture)

# P9 threads. `module` = the module this thread decided (resolved from the deciding PR's changed
# src/werkzeug file, primary by churn). `via` = the PR whose files resolved the module (an issue's
# "where" comes from its closing PR). `topic` = a short label. All are issues whose threads carry the
# rationale; the screen below proves each is a decision before it is written.
P9 = [
    {"ref": 2968, "module": "src/werkzeug/datastructures/structures.py",
     "via": 2975, "topic": "deprecate OrderedMultiDict (MultiDict already ordered)"},
    {"ref": 2964, "module": "src/werkzeug/wrappers/request.py",
     "via": 2965, "topic": "default max_form_memory_size (safe config default)"},
    {"ref": 2926, "module": "src/werkzeug/serving.py",
     "via": 2941, "topic": "dev-server SSL chunked write for large static files"},
    # NOTE: issue #2916 (debugger PIN race) was DROPPED on review — it only clears the keyword screen on
    # incidental markers ("because" in a bug description, "instead" in a number) and states no design
    # rationale. For an honesty-branded tool, a "proven" module must carry a real recorded decision.
    {"ref": 2828, "module": "src/werkzeug/urls.py",
     "via": 2894, "topic": "normalize relative redirects (iri_to_uri bypass)"},
]

FIX = Path(__file__).resolve().parents[1] / "agent" / "fixtures"
GOLDEN_PATH = FIX / "golden_threads.json"


def gh(*args: str) -> str:
    # encoding="utf-8": gh emits UTF-8; the default Windows console codec (cp1252) chokes on some
    # thread bytes. Forcing utf-8 keeps this deterministic across machines.
    out = subprocess.run(["gh", "api", *args], capture_output=True, text=True,
                         encoding="utf-8", check=True)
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


def main() -> int:
    doc = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    threads: list[dict] = doc["threads"]
    have = {t["ref"] for t in threads}

    print("== P9 thread ingest ==")
    failed = []
    for spec in P9:
        ref = spec["ref"]
        t = fetch_thread(ref)
        t["expected"] = "decision"
        t["topic"] = spec["topic"]
        ok = t["is_decision"]
        print(f"  [{'OK ' if ok else 'XX '}] #{ref:<5} {t['type']:5} decision={t['is_decision']!s:5} "
              f"-> {spec['module']:42} markers={t['markers']}")
        if not ok:
            failed.append(ref)
            continue
        if ref in have:
            # idempotent: replace in place so a re-run refreshes text without duplicating.
            threads[:] = [x for x in threads if x["ref"] != ref]
        threads.append(t)

    if failed:
        print(f"\nABORT: {failed} did not pass the decision screen — refusing to record non-decisions "
              f"as decisions (would break eval gap precision). Fixture NOT written.")
        return 1

    GOLDEN_PATH.write_text(
        json.dumps({"repo": REPO, "pinned_sha": PINNED_SHA, "threads": threads}, indent=2) + "\n",
        encoding="utf-8")
    print(f"\nWrote {len(threads)} threads ({len(P9)} P9 + existing). "
          f"Add these to agent/index.MODULE_DECISIONS:")
    for spec in P9:
        print(f'    "{spec["module"]}": {spec["ref"]},')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
