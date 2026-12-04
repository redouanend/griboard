// S13p: an answer on an annex page writes strokes there while the voice speaks (never a silent
// board that talks), and the lesson then goes on without a stop card.
import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, release, reservoir } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");

test.use({ viewport: { width: 1280, height: 720 } });

/** Samples, every 20 ms, what the student sees during the mini-step q1. */
async function watchAnnex(page: Page) {
  await page.addInitScript(() => {
    const seen: { annex: string | null; ink: number; inView: boolean }[] = [];
    (window as unknown as { __annex: typeof seen }).__annex = seen;
    setInterval(() => {
      const f = document.querySelector(".lesson-frame");
      if (f?.getAttribute("data-step") !== "q1") return;
      const el = document.querySelector('[data-el="q1_t"]');
      const r = el?.getBoundingClientRect();
      // the ink of the text: its strokes drawn (a path with a length shown)
      const ink = el ? [...el.querySelectorAll("path, text, use")].filter((p) => (p as SVGGraphicsElement).getBBox?.().width > 0).length : 0;
      const inView = !!r && r.width > 0 && r.right > 0 && r.bottom > 0 && r.left < innerWidth && r.top < innerHeight;
      seen.push({ annex: f.getAttribute("data-annex"), ink, inView });
    }, 20);
  });
}

test("S13p: an answer on the annex page draws visible strokes there while it is said, then 4 steps without a freeze", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, holdAfter: "q1", forme: "tableau", voice: 1 });
  await watchAnnex(page);
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 30_000 });
  await page.keyboard.press("c");
  const bar = page.getByTestId("answer-bar");
  await bar.getByLabel("Ta question").fill("Pourquoi un cône ?");
  await bar.getByRole("button", { name: "Envoyer" }).click();
  await expect.poll(async () => (await calls(page)).find((c) => c.kind === "intervention"), { timeout: 15_000 }).toMatchObject({ after: "s1" });
  await expect.poll(async () => (await page.evaluate(() => (window as unknown as { __annex: unknown[] }).__annex)).length, { timeout: 60_000 }).toBeGreaterThan(0);
  // strokes in the annex page, in view, while q1 plays (its voice: 1 s a beat)
  await expect
    .poll(async () => (await page.evaluate(() => (window as unknown as { __annex: { annex: string | null; ink: number; inView: boolean }[] }).__annex)).some((s) => s.annex === "1" && s.ink > 0 && s.inView), { timeout: 30_000 })
    .toBe(true);
  await page.screenshot({ path: "e2e/captures/s13p-annexe-ecrite.png" });
  // S13o point 1: then 4 steps of the lesson, the page never frozen, never a stop card
  await page.evaluate(() => {
    const w = window as unknown as { __long: number };
    w.__long = 0;
    new PerformanceObserver((l) => l.getEntries().forEach((e) => (w.__long = Math.max(w.__long, e.duration)))).observe({ type: "longtask" });
  });
  await release(page);
  for (const id of ["s2", "s3", "s4"]) await expect(frame(page)).toHaveAttribute("data-step", id, { timeout: 120_000 });
  await expect(page.getByTestId("live-stop")).toHaveCount(0);
  const long = await page.evaluate(() => (window as unknown as { __long: number }).__long);
  console.log(`longest task after the annex page: ${Math.round(long)} ms`);
  expect(long).toBeLessThan(2000);
});

test("S13p: the plan late at the start: the tutor says waiting phrases from its cache", async ({ page }) => {
  const raw = await reservoir(page);
  const ines = await (await page.request.get("http://localhost:8000/voix/tuteurs")).json().catch(() => null);
  const tutor = (ines?.tutors ?? ines ?? []).find?.((t: { id: string }) => t.id === "ines") ?? { id: "ines", name: "Inès", gender: "f", color: "#7a4", relances: { accueil: 4 } };
  await fakeFil(page, { raw, planDelay: 9000, voice: 1, tutor });
  const asked: string[] = [];
  page.on("request", (r) => {
    const m = r.url().match(/\/api\/voix\/tuteurs\/[^/]+\/dire\/(accueil\.\d+)/);
    if (m) asked.push(m[1]);
  });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=1");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect.poll(() => asked.length, { timeout: 20_000 }).toBeGreaterThanOrEqual(2);
  expect(new Set(asked).size).toBe(asked.length > 1 ? asked.length : 1); // never twice the same in a row
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 60_000 });
  const before = asked.length;
  await page.waitForTimeout(5000);
  expect(asked.length).toBe(before); // over once the lesson goes on
});
