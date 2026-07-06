import { expect, test } from "./fixtures";

// OPT-IN ONLY. Visual baselines are platform-specific: font anti-aliasing and hinting differ between
// Windows dev and ubuntu CI, so a pixel baseline becomes a cross-platform false-fail. These run only
// when you set VISUAL=1, and the baselines are NOT committed (tests/e2e/**-snapshots/ is gitignored).
// To author/refresh locally on the SAME machine you'll diff against:
//     cd web && VISUAL=1 npm run test:e2e:update     # writes baselines (uncommitted)
//     cd web && VISUAL=1 npm run test:e2e            # diffs against them
test.skip(!process.env.VISUAL, "visual baselines are platform-specific; run with VISUAL=1 locally");

test("overview visual", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText(/OVERVIEW · WERKZEUG/i)).toBeVisible();
  await expect(page).toHaveScreenshot("overview.png", {
    animations: "disabled",
    maxDiffPixelRatio: 0.02,
  });
});

test("ask visual after a grounded answer", async ({ page }) => {
  await page.goto("/ask");
  await expect(page.getByTestId("graph")).toBeVisible();
  await page.getByTestId("chip-grounded").first().click();
  await expect(page.locator("[data-testid=answer-card][data-route=answer]")).toBeVisible({ timeout: 15_000 });
  await expect(page.locator("[data-testid=codeview] .cm-cited").first()).toBeVisible({ timeout: 15_000 });
  await expect(page).toHaveScreenshot("ask-grounded.png", {
    animations: "disabled",
    maxDiffPixelRatio: 0.02,
    // The cytoscape canvas is layout/GPU-nondeterministic — mask it so it never thrashes the baseline.
    mask: [page.locator("#cy")],
  });
});
