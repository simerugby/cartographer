import type { Page } from "@playwright/test";
import { expect, test } from "./fixtures";

// The AI EXPLAINER on a module page. On the cached deploy a NON-baked module synthesizes nothing
// (available:false), so this asserts the honesty firewall renders correctly in the degraded path:
// the teal GROUNDED basis (import-graph neighbor chips) always shows, AND the fixed amber banner is
// present — with zero console errors. The button is the only trigger (never auto-fires).
function trackConsole(page: Page): string[] {
  const errors: string[] = [];
  page.on("console", (msg) => {
    if (msg.type() === "error") errors.push(msg.text());
  });
  page.on("pageerror", (err) => errors.push(String(err)));
  return errors;
}

test("explainer on a non-baked module: teal basis + amber banner, available:false", async ({ page }) => {
  const errors = trackConsole(page);
  // headers.py has real source + import-graph neighbors but is NOT a decision module -> not baked.
  await page.goto("/module/src/werkzeug/datastructures/headers.py");
  await expect(page.getByRole("heading", { name: "src/werkzeug/datastructures/headers.py" })).toBeVisible();

  // The card does NOT exist until the explicit button is pressed (no auto-fire).
  await expect(page.getByTestId("explain-card")).toHaveCount(0);
  await page.getByTestId("explain-button").click();

  // The card lands in the degraded (available:false) state.
  const card = page.getByTestId("explain-card");
  await expect(card).toBeVisible({ timeout: 15_000 });
  await expect(card).toHaveAttribute("data-available", "false");

  // The fixed amber banner is present (the honesty label can never drift).
  await expect(page.getByText("AI reasoning — a hypothesis from the code & connections, NOT proven")).toBeVisible();
  // The degraded note replaces synthesis; the teal grounded basis still renders.
  await expect(page.getByTestId("explain-degraded")).toBeVisible();
  // At least one teal import-graph neighbor chip links to another module page.
  await expect(card.getByRole("link").first()).toBeVisible();

  expect(errors, errors.join("\n")).toEqual([]);
});
