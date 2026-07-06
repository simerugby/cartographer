# Werkzeug fixtures (hermetic, pinned)

Derived data captured by `scripts/build_werkzeug_fixtures.py` so the agent and eval run
**network-free**. Provenance is recorded in each file (`repo` + `pinned_sha`).

- **`golden_threads.json`** — the golden "why" PR/issue threads (title + body + comments) with the
  deterministic decision-vs-chore verdict from `agent/why.py`. Seeded from GATE B
  (the grounding spike): #1778, #2017, #1281, #3005 (decisions) + #3099 (chore).
- **`werkzeug_sources.json`** — verbatim source of the cited modules, used as the citation target
  for the demo (so `file:line` jumps resolve offline).

## Attribution

These files contain **verbatim excerpts of [pallets/werkzeug](https://github.com/pallets/werkzeug)
@ `c1a26b45fb06d5e086b4d6be820c3302f588d815` (tag 3.1.8)**, © the Pallets team, redistributed under
the **BSD-3-Clause** license. See the upstream `LICENSE.txt`. Cartographer cites this source; it does
not modify it.
