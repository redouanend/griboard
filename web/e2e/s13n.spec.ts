// S13n: a lesson « au fil » whose step 1 draws a big table, step 2 asked at its start; the page
// must never freeze, and a step 2 that fails once is asked again by « Réessayer la suite ».
import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir, type Raw } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");

test.use({ viewport: { width: 1280, height: 720 } });

/** Step 1 of the reservoir example with a 4 × 4 grid of pixels drawn first (as the CNN lesson). */
function withTable(raw: Raw): Raw {
  const rows = [1, 2, 3, 4].map((i) => ({ label: `ligne ${i}`, cells: ["0", "1", "1", "0"] }));
  const table = { type: "table", id: "pixels", kind: "grid", x: 40, y: 40, head: ["", "c1", "c2", "c3", "c4"], rows };
  const fig = { type: "figure", id: "image", w: 540, h: 360, items: [table] };
  const steps = raw.steps.map((st) =>
    st.id === "s1" ? { ...st, beats: [{ say: "Voici une petite image.", do: [{ do: "draw", el: fig }] }, ...st.beats] } : st,
  );
  return { ...raw, steps };
}

test("S13n: a big table in step 1, then step 2: the page keeps answering", async ({ page }) => {
  const raw = withTable(await reservoir(page));
  await fakeFil(page, { raw, voice: 1 });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10&dev=1");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  // the longest task of the main thread, from here on
  await page.evaluate(() => {
    const w = window as unknown as { __long: number };
    w.__long = 0;
    new PerformanceObserver((l) => l.getEntries().forEach((e) => (w.__long = Math.max(w.__long, e.duration)))).observe({ type: "longtask" });
  });
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 120_000 });
  await expect(frame(page)).toHaveAttribute("data-step", "s3", { timeout: 120_000 });
  const long = await page.evaluate(() => (window as unknown as { __long: number }).__long);
  console.log(`longest task: ${Math.round(long)} ms`);
  expect(long).toBeLessThan(2000);
});

test("S13n: step 2 fails once: the card says why, « Réessayer » asks for it again", async ({ page }) => {
  const raw = withTable(await reservoir(page));
  await fakeFil(page, { raw, failAfter: "s1" });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10&dev=1");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  const card = page.getByTestId("live-stop");
  await expect(card).toBeVisible({ timeout: 120_000 });
  const why = page.getByTestId("live-stop-why");
  await expect(why).toHaveAttribute("data-stop-kind", "echec");
  await expect(why).toContainText("l'étape suivante n'a pas pu être écrite");
  await page.screenshot({ path: "e2e/captures/s13n-arret-raison.png" });
  await card.locator('[data-action="retry-live"]').click();
  await expect(card).toHaveCount(0);
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 60_000 });
});

test("S13z: a passing 500 on step 2, then a success: no card, the lesson goes on", async ({ page }) => {
  const raw = withTable(await reservoir(page));
  await fakeFil(page, { raw, failAfter: "s1", failTimes: 1, failStatus: 500 });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10&dev=1");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  let card = 0;
  const watch = setInterval(() => void page.getByTestId("live-stop").count().then((n) => (card += n)).catch(() => undefined), 200);
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 120_000 });
  clearInterval(watch);
  expect(card).toBe(0);
  // asked twice (the failure, then the unseen retry), never by the student
  expect((await calls(page)).filter((c) => c.kind === "suite" && c.after === "s1")).toHaveLength(2);
});
