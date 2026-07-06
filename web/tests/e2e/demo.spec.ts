import { expect, test } from "./fixtures";

// The 3-beat magic moment, in the Node runner — mirrors web/observe_demo.py so the hero demo is a
// hard functional gate, not just a screenshot script. Cached LLM mode: deterministic, no creds.
test.describe("the 3-beat demo", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/ask");
    // Beat 1: the clickable provenance map renders.
    await expect(page.getByTestId("graph")).toBeVisible();
    await expect(page.locator("[data-testid=graph] canvas").first()).toBeVisible({ timeout: 15_000 });
  });

  test("beat 2 — a grounded why -> answer + citation -> code-view highlight", async ({ page }) => {
    await page.getByTestId("chip-grounded").first().click();

    // The agent trace renders its steps (structure, not copy) — the LLM/tool/gate roles are visible.
    await expect(page.getByTestId("trace-step").first()).toBeVisible({ timeout: 15_000 });
    await expect(page.locator("[data-testid=trace-step][data-kind=gate]")).toBeVisible({ timeout: 15_000 });

    // The grounded answer card lands.
    const answer = page.locator("[data-testid=answer-card][data-route=answer]");
    await expect(answer).toBeVisible({ timeout: 15_000 });

    // It carries a clickable citation.
    const cite = page.getByTestId("cite").first();
    await expect(cite).toBeVisible();
    await cite.click();

    // The cited range is highlighted in the code view (the hero citation-jump).
    await expect(page.locator("[data-testid=codeview] .cm-cited").first()).toBeVisible({ timeout: 15_000 });

    // The "How this works" disclosure reveals the agent panel (the 6 techniques) — the agent is legible.
    await expect(page.getByTestId("agent-panel")).toHaveCount(0);
    await page.getByTestId("agent-disclosure").click();
    await expect(page.getByTestId("agent-panel")).toBeVisible();
  });

  test("beat 3 — an unprovable why -> REFUSED -> a bus-factor gap row", async ({ page }) => {
    await page.getByTestId("chip-refuse").first().click();

    // The refusal verdict card lands (route=gap).
    await expect(page.locator("[data-testid=answer-card][data-route=gap]")).toBeVisible({ timeout: 15_000 });

    // The refusal becomes the deliverable: a row in the gap report.
    await expect(page.locator("[data-testid=gap-report] [data-testid=gap-row]").first()).toBeVisible({
      timeout: 15_000,
    });
  });
});
