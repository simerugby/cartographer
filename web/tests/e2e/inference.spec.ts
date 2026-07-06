import { expect, test } from "./fixtures";

// PASS 8: the AI-inference redesign + knowledge-capture loop. Covers the dead-button removal (concern 4),
// the module-explain error state (concern 5), the gaps-page AI affordance (concern 6), and the capture
// loop flipping a gap to Recovered (concern 7). The explain/capture network is stubbed so these run
// deterministically on the cached e2e host without mutating the real gap store.

const GAP = {
  question: "why does Local depend on Redis for cross-process context sharing?",
  why_unrecoverable: "src/werkzeug/local.py:35-103 does not ground ['Redis'] in real code",
  module: "src/werkzeug/local.py",
  sole_keeper: "keeper-6d4085",
  concentration: 0.68,
  last_touched: "2025-06-08",
  risk: 2,
  kind: "refused",
  captured_answer: null,
  captured_by: null,
  captured_at: null,
  recovered: false,
};
const RECOVERED = {
  ...GAP,
  recovered: true,
  captured_answer: "It does not use Redis — state is isolated per task in-process via context vars.",
  captured_by: "Ana",
  captured_at: "2026-06-26T10:00:00+00:00",
};

// Concern 4: the refusal card no longer shows the dead "Log as bus-factor gap" button (gaps auto-log).
test("refusal shows a 'logged' confirmation, not the dead log button", async ({ page }) => {
  await page.goto("/ask");
  await page.getByTestId("chip-refuse").click();
  await expect(page.getByTestId("view-gap")).toBeVisible({ timeout: 15000 });
  await expect(page.getByText(/Logged to the bus-factor report/i)).toBeVisible();
  await expect(page.getByTestId("log-gap")).toHaveCount(0); // the dead button is gone
});

// Concern 5: the per-module AI explainer surfaces an error (with Retry) instead of silently showing nothing.
test("module explainer surfaces an error instead of swallowing it", async ({ page }) => {
  await page.route("**/api/explain*", (route) => route.fulfill({ status: 500, body: "boom" }));
  await page.goto("/module/src/werkzeug/datastructures/headers.py");
  await page.getByTestId("explain-button").click();
  await expect(page.getByTestId("explain-error")).toBeVisible({ timeout: 15000 });
  await expect(page.getByRole("button", { name: /retry/i })).toBeVisible();
});

// Concerns 6 + 7: the /gaps page row reveals the AI way-forward + capture loop, and capture -> Recovered.
test("/gaps row reveals AI way-forward + capture loop, and capture flips it to recovered", async ({ page }) => {
  let recovered = false;
  await page.route("**/api/gaps", (route) =>
    route.fulfill({ json: { gaps: [recovered ? RECOVERED : GAP] } }));
  await page.route("**/api/capture", (route) => {
    recovered = true;
    route.fulfill({ json: { gap: RECOVERED } });
  });

  await page.goto("/gaps");
  await page.getByTestId("gap-row").first().click(); // expand the row (concern 6: had no AI affordance)
  await expect(page.getByTestId("gap-detail")).toBeVisible();
  await expect(page.getByTestId("way-forward-button")).toBeVisible();

  // The capture loop (concern 7): record the recovered rationale + who.
  await expect(page.getByTestId("capture-form")).toBeVisible();
  await page.getByTestId("capture-input").fill(RECOVERED.captured_answer);
  await page.getByTestId("capture-name").fill("Ana");
  await page.getByTestId("capture-save").click();

  await expect(page.getByTestId("recovered-badge").first()).toBeVisible();
});
