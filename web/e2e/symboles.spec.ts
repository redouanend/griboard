// L2: the dev page /dev/symboles draws every symbol of every domain file, without error.
import { expect, test } from "@playwright/test";

interface Sym {
  name: string;
  domain: string;
}

test("la page des symboles dessine chaque domaine sans erreur", async ({ page, request }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  const symbols: Sym[] = (await (await request.get("/api/scenario/symboles")).json()).symbols;
  const domains = new Set(symbols.map((s) => s.domain));
  expect(domains.size).toBeGreaterThanOrEqual(13);

  await page.goto("/dev/symboles");
  await expect(page.locator("[data-count]")).toHaveAttribute("data-count", String(symbols.length), { timeout: 120_000 });
  // every symbol has its card, with a drawing inside
  const drawn = await page.$$eval("figure[data-symbol]", (figs) =>
    figs.map((f) => ({ name: f.getAttribute("data-symbol"), ink: f.querySelectorAll("svg path, svg line, svg circle, svg rect, svg ellipse, svg polygon, svg polyline").length })),
  );
  const names = new Set(drawn.map((d) => d.name));
  for (const s of symbols) expect(names.has(s.name), s.name).toBe(true);
  expect(drawn.filter((d) => d.ink === 0)).toEqual([]);
  for (const d of domains) await expect(page.locator("figcaption", { hasText: `· ${d}` }).first()).toBeVisible();
  expect(errors).toEqual([]);
});
