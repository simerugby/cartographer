import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig, devices } from "@playwright/test";

// Functional e2e gate for the served SPA. We assume web/dist is already built (scripts/verify.sh
// builds it first); this config only BOOTS the same-origin FastAPI host that serves it. The server
// is started exactly as observe_demo.py does — uvicorn from the cartographer root in cached mode, so
// the judged path takes no live LLM calls and the run is hermetic (no creds).
const WEB_DIR = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(WEB_DIR, ".."); // cartographer/ — where api.main lives

// Prefer the repo's venv interpreter (matches observe_demo.py + verify.sh); fall back to PATH `python`
// in CI/ubuntu. Use an ABSOLUTE, OS-native path so the shell that runs webServer.command resolves it
// regardless of cwd (a relative "../.venv/..." with forward slashes is mis-parsed by cmd.exe).
const VENV_WIN = path.join(ROOT, ".venv", "Scripts", "python.exe");
const VENV_NIX = path.join(ROOT, ".venv", "bin", "python");
const PY = existsSync(VENV_WIN) ? VENV_WIN : existsSync(VENV_NIX) ? VENV_NIX : "python";
const PORT = 8123;
const BASE = `http://127.0.0.1:${PORT}`;

export default defineConfig({
  testDir: "tests/e2e",
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: 1,
  reporter: process.env.CI ? [["github"], ["list"]] : "list",
  timeout: 30_000,
  expect: { timeout: 10_000 },

  use: {
    baseURL: BASE,
    trace: "on-first-retry",
  },

  webServer: {
    command: `"${PY}" -m uvicorn api.main:app --port ${PORT} --log-level warning`,
    cwd: ROOT,
    url: `${BASE}/api/health`,
    reuseExistingServer: !process.env.CI,
    timeout: 60_000,
    env: { CARTOGRAPHER_LLM_MODE: "cached" },
  },

  projects: [
    {
      name: "chromium",
      use: {
        ...devices["Desktop Chrome"],
        viewport: { width: 1440, height: 900 },
        // Freeze CSS-driven motion so the deterministic still-state renders (matches the app's
        // prefers-reduced-motion path; also stabilizes the opt-in visual baselines). reducedMotion is
        // a browser-context option, so it is set via contextOptions (not a top-level use field).
        contextOptions: { reducedMotion: "reduce" },
      },
    },
  ],
});
