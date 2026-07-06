#!/usr/bin/env bash
# Cartographer verify gate — the single most important file in the build loop.
# Runs every cheap, deterministic check. Exit non-zero on ANY failure so the
# auto-prompting loop cannot mark an iteration "done" unless this is green.
#
# Usage:  bash scripts/verify.sh        (run from the cartographer/ repo root)
set -uo pipefail
cd "$(dirname "$0")/.." || exit 2
fail=0

# Prefer the project venv so the gate matches the build environment (google-adk,
# pytest-bdd, ruff live there). Fall back to whatever is on PATH.
PY="python"
[ -x ".venv/Scripts/python.exe" ] && PY="./.venv/Scripts/python.exe"
[ -x ".venv/bin/python" ] && PY="./.venv/bin/python"

echo "== lint (ruff) =="
if "$PY" -m ruff --version >/dev/null 2>&1; then
  "$PY" -m ruff check . || fail=1
elif command -v ruff >/dev/null 2>&1; then
  ruff check . || fail=1
else
  echo "  (ruff not installed — skipped; pip install ruff)"
fi

echo "== tests (grounding + agent + mcp + eval) =="
if "$PY" -m pytest --version >/dev/null 2>&1; then
  "$PY" -m pytest -q grounding agent mcp_server eval api || fail=1
else
  echo "  (pytest unavailable — running the grounding gate directly; agent/BDD tests CANNOT run)"
  "$PY" grounding/test_gate.py || fail=1
  echo "  ERROR: pytest is required for the agent/BDD suite; install the .venv deps." >&2
  fail=1   # fail closed: we cannot claim green without the full suite
fi

echo "== eval gate (D4: 0 fabrications + refusal pass^k + coverage + gap P/R) =="
"$PY" eval/run_eval.py --gate || fail=1

echo "== web build (SPA) =="
if [ -d web/node_modules ]; then
  npm --prefix web run build >/dev/null 2>web/.build.err && echo "  web/dist built" \
    || { echo "  web build FAILED:"; cat web/.build.err; fail=1; }
  rm -f web/.build.err
else
  echo "  (web/node_modules absent — skipped; run 'npm --prefix web ci' to enable)"
fi

echo "== web typecheck (tsc) =="
if [ -d web/node_modules ]; then
  npm --prefix web run typecheck >web/.tsc.err 2>&1 && echo "  web types OK" \
    || { echo "  web typecheck FAILED:"; cat web/.tsc.err; fail=1; }  # tsc writes to stdout
  rm -f web/.tsc.err
else
  echo "  (web/node_modules absent — skipped)"
fi

# Gated web functional e2e (Playwright). MUST stay green on this machine: it RUNS only when the
# chromium browser AND web/dist are present, otherwise it SKIPS (never fails). The visual.spec is
# self-skipped unless VISUAL=1, so this is purely the functional gate. webServer in
# playwright.config.ts boots uvicorn in cached mode (no creds, hermetic).
echo "== web e2e (Playwright, cached — gated) =="
# Probe whether the chromium browser is actually present: `playwright install --dry-run` always
# exits 0 and only PRINTS the resolved install path, so we parse that path and test the directory
# exists. This makes the gate RUN when chromium is installed and SKIP (not fail) when it isn't.
pw_chromium_dir() {
  local d
  d="$(npx --prefix web playwright install chromium --dry-run 2>/dev/null \
    | awk '/chromium v/{f=1} f&&/Install location:/{sub(/^[^:]*:[[:space:]]*/,"");print;exit}')"
  if [ -n "$d" ]; then printf '%s' "$d"; return; fi
  # Fallback (robust to --dry-run format changes): glob the standard ms-playwright cache so we never
  # silently skip when chromium IS actually installed.
  for base in "${PLAYWRIGHT_BROWSERS_PATH:-}" "${LOCALAPPDATA:-}/ms-playwright" \
              "$HOME/.cache/ms-playwright" "$HOME/Library/Caches/ms-playwright"; do
    [ -n "$base" ] || continue
    for c in "$base"/chromium-*; do [ -d "$c" ] && { printf '%s' "$c"; return; }; done
  done
}
if [ ! -d web/node_modules ]; then
  echo "  skipped (web/node_modules absent — run 'npm --prefix web ci')"
elif [ ! -f web/dist/index.html ]; then
  echo "  skipped (web/dist missing — build the SPA first)"
elif chromium_dir="$(pw_chromium_dir)"; [ -z "$chromium_dir" ] || [ ! -d "$chromium_dir" ]; then
  echo "  skipped (playwright browser not installed — run 'npx --prefix web playwright install chromium')"
else
  npm --prefix web run test:e2e >web/.e2e.log 2>&1 && echo "  web e2e passed" \
    || { echo "  web e2e FAILED:"; tail -n 40 web/.e2e.log; fail=1; }
  rm -f web/.e2e.log
fi

if [ "$fail" -eq 0 ]; then
  echo "VERIFY: green"
else
  echo "VERIFY: FAILED"
fi
exit "$fail"
