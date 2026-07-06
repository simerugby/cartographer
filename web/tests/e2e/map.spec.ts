import { expect, test } from "./fixtures";

// The real-scale guard: the provenance map must reflect the ACTUAL Werkzeug subset (~52 leaf modules
// across ~7 package communities), not a toy 3-node demo. A regression that ships a stub graph would
// pass a "canvas is visible" check but fail here.
test("the graph API serves the full module set (>=52 leaf nodes)", async ({ page }) => {
  const res = await page.request.get("/api/graph");
  expect(res.ok()).toBeTruthy();
  const graph = (await res.json()) as { nodes: { data: Record<string, unknown> }[] };

  const leaf = graph.nodes.filter((n) => n.data.parent);
  const parents = graph.nodes.filter((n) => n.data.isParent);

  expect(leaf.length, "leaf modules (data.parent set)").toBeGreaterThanOrEqual(52);
  expect(parents.length, "package communities (data.isParent)").toBeGreaterThanOrEqual(1);
});

test("the MAP pane and its canvas are visible on /ask", async ({ page }) => {
  await page.goto("/ask");
  await expect(page.getByTestId("graph")).toBeVisible();
  await expect(page.locator("[data-testid=graph] canvas").first()).toBeVisible({ timeout: 15_000 });
});
