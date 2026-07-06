import type { Page } from "@playwright/test";
import { expect, test } from "./fixtures";

// Every route must render its expected landmark/testid with NO console error. A console-error guard
// catches the class of bugs (bad import, unguarded null, router mismatch) a screenshot would miss.
function trackConsole(page: Page): string[] {
  const errors: string[] = [];
  page.on("console", (msg) => {
    if (msg.type() === "error") errors.push(msg.text());
  });
  page.on("pageerror", (err) => errors.push(String(err)));
  return errors;
}

test("/ renders the overview with a metric tile", async ({ page }) => {
  const errors = trackConsole(page);
  const resp = await page.goto("/");
  // The SPA shell must be served no-store, so a fresh `npm run build` always shows up on reload (no
  // stale cached bundle — the exact "local didn't update" symptom this guards against).
  expect(resp?.headers()["cache-control"]).toBe("no-store");
  // The OVERVIEW gauge header + at least one starter (grounded) is the landmark for the dashboard.
  await expect(page.getByText(/OVERVIEW · WERKZEUG/i)).toBeVisible();
  await expect(page.getByTestId("starter-grounded").first()).toBeVisible();
  await expect(page.getByTestId("take-the-tour")).toBeVisible();
  expect(errors, errors.join("\n")).toEqual([]);
});

test("/ask renders the cockpit map", async ({ page }) => {
  const errors = trackConsole(page);
  await page.goto("/ask");
  await expect(page.getByTestId("graph")).toBeVisible();
  await expect(page.getByTestId("ask")).toBeVisible();
  // The cytoscape canvas paints inside the graph pane.
  await expect(page.locator("[data-testid=graph] canvas").first()).toBeVisible({ timeout: 15_000 });
  expect(errors, errors.join("\n")).toEqual([]);
});

test("/gaps renders the bus-factor gap table", async ({ page }) => {
  const errors = trackConsole(page);
  await page.goto("/gaps");
  await expect(page.getByRole("heading", { name: /bus-factor gap report/i })).toBeVisible();
  await expect(page.getByTestId("gap-table")).toBeVisible();
  await expect(page.getByTestId("gap-row").first()).toBeVisible();
  expect(errors, errors.join("\n")).toEqual([]);
});

test("/module of an indexed file shows the deciding-thread link", async ({ page }) => {
  const errors = trackConsole(page);
  await page.goto("/module/src/werkzeug/local.py");
  await expect(page.getByRole("heading", { name: "src/werkzeug/local.py" })).toBeVisible();
  // local.py is in MODULE_DECISIONS (PR #1778) -> the deciding-thread link renders.
  await expect(page.getByRole("link", { name: /deciding thread · PR #1778/i })).toBeVisible();
  expect(errors, errors.join("\n")).toEqual([]);
});

test("/module of a non-indexed file shows the honest 'no recorded why' state", async ({ page }) => {
  const errors = trackConsole(page);
  await page.goto("/module/src/werkzeug/datastructures/headers.py");
  await expect(page.getByRole("heading", { name: "src/werkzeug/datastructures/headers.py" })).toBeVisible();
  // headers.py has source but is NOT in MODULE_DECISIONS -> indexed:false -> the bus-factor gap state.
  await expect(page.getByText(/not indexed — no recorded why/i)).toBeVisible();
  expect(errors, errors.join("\n")).toEqual([]);
});

test("/atlas renders the grounded facts and both lens toggles", async ({ page }) => {
  const errors = trackConsole(page);
  await page.goto("/atlas");
  // The big-picture facts block is the landmark; the lens toggle defaults to business.
  await expect(page.getByTestId("atlas-facts")).toBeVisible();
  await expect(page.getByTestId("atlas-lens-business")).toBeVisible();
  await expect(page.getByTestId("atlas-lens-technical")).toBeVisible();
  // The Atlas is facts-only by design — there is NO AI summary block here.
  await expect(page.getByTestId("atlas-synthesis")).toHaveCount(0);
  // Switching to the technical lens (URL-only, no refetch) surfaces the import-graph matrix.
  await page.getByTestId("atlas-lens-technical").click();
  await expect(page.getByText(/extracted from the import graph/i)).toBeVisible();
  expect(errors, errors.join("\n")).toEqual([]);
});

test("/tour shows the tour beats", async ({ page }) => {
  const errors = trackConsole(page);
  await page.goto("/tour");
  await expect(page.getByRole("heading", { name: /guided walkthrough/i })).toBeVisible();
  await expect(page.getByTestId("tour-beat")).toHaveCount(7);
  await expect(page.getByTestId("tour-beat-go").first()).toBeVisible();
  expect(errors, errors.join("\n")).toEqual([]);
});

test("deep-link reload of /gaps survives the SPA history fallback", async ({ page }) => {
  // Hitting /gaps directly then hard-reloading proves the server's index.html fallback (SPAStaticFiles)
  // serves the SPA for client-routed paths — a deep link does not 404 on refresh.
  await page.goto("/gaps");
  await expect(page.getByRole("heading", { name: /bus-factor gap report/i })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: /bus-factor gap report/i })).toBeVisible();
  await expect(page.getByTestId("gap-table")).toBeVisible();
});
