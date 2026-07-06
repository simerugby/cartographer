import { test as base, expect } from "@playwright/test";

// A thin fixture layer over @playwright/test: every page gets an init-script flag before any app code
// runs, so the SPA *could* take a deterministic test path if it ever needs one. Phase 8 does NOT touch
// app logic, so today the flag is inert — it exists so a future test hook has a single, stable home.
export const test = base.extend({
  page: async ({ page }, use) => {
    await page.addInitScript(() => {
      (window as unknown as { __CARTOGRAPHER_TEST__?: boolean }).__CARTOGRAPHER_TEST__ = true;
    });
    await use(page);
  },
});

export { expect };
