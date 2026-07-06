#!/usr/bin/env python3
"""Drive the served SPA with Playwright and OBSERVE the 3-beat demo (SPEC §8).

Starts uvicorn serving the built SPA + the cached API, then a headless Chromium clicks through:
  beat 1 — the clickable provenance map renders,
  beat 2 — a grounded "why" -> answer + citation chip -> click -> code view scrolls & highlights the line,
  beat 3 — an unprovable "why" -> REFUSED -> a bus-factor gap row appears.
Screenshots land in web/tests/screenshots/. Exit 0 only if every beat is observed.

Prereq: `npm --prefix web run build` (web/dist) + `python -m playwright install chromium`.
Run:    cartographer/.venv/Scripts/python.exe web/observe_demo.py
"""
from __future__ import annotations

import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # cartographer/
PY = sys.executable  # portable: the venv python on Windows, system python in CI
PORT = 8123


def _wait_port(port: int, timeout: float = 30) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), 0.5):
                return True
        except OSError:
            time.sleep(0.4)
    return False


def main() -> int:
    if not (ROOT / "web" / "dist" / "index.html").exists():
        print("web/dist missing — run `npm --prefix web run build` first")
        return 2
    from playwright.sync_api import sync_playwright

    shots = ROOT / "web" / "tests" / "screenshots"
    shots.mkdir(parents=True, exist_ok=True)
    srv = subprocess.Popen(
        [str(PY), "-m", "uvicorn", "api.main:app", "--port", str(PORT), "--log-level", "warning"],
        cwd=str(ROOT),
    )
    try:
        if not _wait_port(PORT):
            print("server did not start")
            return 1
        time.sleep(1.0)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.goto(f"http://127.0.0.1:{PORT}/ask")  # the cockpit route (/ is the Overview dashboard)

            page.wait_for_selector("[data-testid=graph] canvas", timeout=15000)
            page.screenshot(path=str(shots / "beat1-map.png"))
            print("[beat 1] provenance map rendered")

            page.click("[data-testid=chip-grounded]")
            page.wait_for_selector("[data-testid=answer-card][data-route=answer]", timeout=15000)
            page.wait_for_selector("[data-testid=cite]", timeout=5000)
            page.click("[data-testid=cite]")
            page.wait_for_selector("[data-testid=codeview] .cm-cited", timeout=15000)
            page.wait_for_timeout(500)
            page.screenshot(path=str(shots / "beat2-citation-jump.png"))
            print("[beat 2] grounded answer + citation-jump highlight")

            page.click("[data-testid=chip-refuse]")
            page.wait_for_selector("[data-testid=answer-card][data-route=gap]", timeout=15000)
            page.wait_for_selector("[data-testid=gap-report] [data-testid=gap-row]", timeout=15000)
            page.wait_for_timeout(600)
            page.screenshot(path=str(shots / "beat3-gap-stamp.png"))
            print("[beat 3] refusal -> bus-factor gap row")

            browser.close()
        print("\n3-BEAT DEMO OBSERVED: all beats passed")
        return 0
    finally:
        srv.terminate()


if __name__ == "__main__":
    raise SystemExit(main())
