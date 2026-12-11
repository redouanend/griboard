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
      // D3: the annex page is drawn twice (far below in the notebook, and in the window over the
      // dimmed notebook, S13q): the copy the student sees is the one in view
      const els = [...document.querySelectorAll('[data-el="q1_t"]')];
      const inViewOf = (el: Element) => {
        const r = el.getBoundingClientRect();
        return r.width > 0 && r.right > 0 && r.bottom > 0 && r.left < innerWidth && r.top < innerHeight;
      };
      const el = els.find(inViewOf) ?? els[0];
      // the ink of the text: its strokes drawn (a path with a length shown)
      const ink = el ? [...el.querySelectorAll("path, text, use")].filter((p) => (p as SVGGraphicsElement).getBBox?.().width > 0).length : 0;
      seen.push({ annex: f.getAttribute("data-annex"), ink, inView: !!el && inViewOf(el) });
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

test("S13s: the plan late at the start: ONE waiting sentence (the hook, or one generic), then silence", async ({ page }) => {
  const raw = await reservoir(page);
  const ines = await (await page.request.get(`http://localhost:${process.env.PW_API_PORT ?? 8000}/voix/tuteurs`)).json().catch(() => null);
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
  // no hook from the fake API: one generic sentence, never a 2nd one in the 9 s of waiting
  await expect.poll(() => asked.length, { timeout: 20_000 }).toBe(1);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 60_000 });
  expect(asked.length).toBe(1);
});

test("S13s: the hook on the subject ready: said instead of the generic sentence", async ({ page }) => {
  const raw = await reservoir(page);
  const tutor = { id: "ines", name: "Inès", gender: "f", color: "#7a4", relances: { accueil: 4 } };
  const n = 4000; // 0.5 s of silence at 8 kHz
  const wav = Buffer.alloc(44 + n * 2);
  wav.write("RIFF", 0); wav.writeUInt32LE(36 + n * 2, 4); wav.write("WAVEfmt ", 8); wav.writeUInt32LE(16, 16);
  wav.writeUInt16LE(1, 20); wav.writeUInt16LE(1, 22); wav.writeUInt32LE(8000, 24); wav.writeUInt32LE(16000, 28);
  wav.writeUInt16LE(2, 32); wav.writeUInt16LE(16, 34); wav.write("data", 36); wav.writeUInt32LE(n * 2, 40);
  const hook = { text: "Tu as déjà vu un réservoir se remplir ?", url: `data:audio/wav;base64,${wav.toString("base64")}`, duration: 0.5 };
  await fakeFil(page, { raw, planDelay: 6000, voice: 1, tutor, hook });
  const hooks = () => page.evaluate(() => (window as unknown as { __hooks?: number }).__hooks ?? 0);
  const asked: string[] = [];
  page.on("request", (r) => {
    if (/\/dire\/accueil\.\d+/.test(r.url())) asked.push(r.url());
  });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=1");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect.poll(hooks, { timeout: 20_000 }).toBe(1);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 60_000 });
  expect(await hooks()).toBe(1);
  expect(asked).toEqual([]);
});
