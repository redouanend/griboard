// R17 (trial of 10/12, feedback 89): a question of Gribou is asked in full, with the time to
// answer it, or not at all: never shown to vanish at once, never skipped by the lesson. Gribou's
// opening phrase has a sound here (3 s of silence), so that the lesson can leave the question
// while Gribou still speaks. The calls to the API are simulated in the browser (fil-fake.ts).
import { expect, test, type Page } from "@playwright/test";

import { begin, fakeFil, reservoir } from "./fil-fake";

test.use({ viewport: { width: 1280, height: 720 } });
const frame = (page: Page) => page.locator(".lesson-frame");
const QUESTION = "Quand le niveau monte";

/** Gribou's opening phrase said for `seconds` (a silent sound); every line of Gribou noted. */
async function slowEntry(page: Page, seconds: number): Promise<void> {
  await page.addInitScript((seconds: number) => {
    const w = window as unknown as Record<string, unknown>;
    const rate = 8000;
    const n = Math.round(seconds * rate);
    const buf = new DataView(new ArrayBuffer(44 + n * 2));
    const put = (o: number, t: string) => [...t].forEach((c, i) => buf.setUint8(o + i, c.charCodeAt(0)));
    put(0, "RIFF"); buf.setUint32(4, 36 + n * 2, true); put(8, "WAVE"); put(12, "fmt ");
    buf.setUint32(16, 16, true); buf.setUint16(20, 1, true); buf.setUint16(22, 1, true);
    buf.setUint32(24, rate, true); buf.setUint32(28, rate * 2, true); buf.setUint16(32, 2, true);
    buf.setUint16(34, 16, true); put(36, "data"); buf.setUint32(40, n * 2, true);
    let bin = "";
    new Uint8Array(buf.buffer).forEach((b) => (bin += String.fromCharCode(b)));
    const url = `data:audio/wav;base64,${btoa(bin)}`;
    const inner = window.fetch.bind(window);
    window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
      const u = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
      if (/\/api\/voix\/gribou\/dire\/entree\.\d+$/.test(u))
        return new Response(JSON.stringify({ text: "Hop ! Une question pour toi.", url, duration: seconds, words: null }), { headers: { "content-type": "application/json" } });
      return inner(input, init);
    };
    // every text shown in Gribou's subtitle, with the time
    const seen: { t: number; text: string }[] = [];
    w.__gribouLines = seen;
    new MutationObserver(() => {
      const el = document.querySelector('[data-testid="gribou-subtitle"]');
      const text = el?.textContent ?? "";
      if (text && seen[seen.length - 1]?.text !== text) seen.push({ t: performance.now(), text });
    }).observe(document, { subtree: true, childList: true, characterData: true });
  }, seconds);
}
const lines = (page: Page) => page.evaluate(() => (window as unknown as { __gribouLines: { t: number; text: string }[] }).__gribouLines);

test("the lesson leaves the question while Gribou opens: the question is never shown", async ({ page }) => {
  await fakeFil(page, { raw: await reservoir(page) });
  await slowEntry(page, 3);
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 120_000 });
  await expect(frame(page)).toHaveAttribute("data-step", "s3");
  await expect(page.getByTestId("gribou-subtitle")).toContainText("Hop", { timeout: 10_000 });
  // the student goes on before Gribou says its question
  await page.locator('[data-action="continue"]').click();
  const left = await page.evaluate(() => performance.now());
  await expect(frame(page)).toHaveAttribute("data-step", "s4", { timeout: 60_000 });
  await page.waitForTimeout(5000);
  const after = (await lines(page)).filter((l) => l.t >= left);
  expect(after.filter((l) => l.text.includes(QUESTION))).toEqual([]);
});

test("Gribou's question is asked in full and the lesson waits for the answer", async ({ page }) => {
  await fakeFil(page, { raw: await reservoir(page) });
  await slowEntry(page, 1);
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 120_000 });
  await expect(page.getByTestId("gribou-subtitle")).toContainText(QUESTION, { timeout: 15_000 });
  // never skipped: the question still waits, well after Gribou is done; D3: written (no sound
  // here), it stays in the bubble until the answer (before, gone after about 4 s)
  await page.waitForTimeout(6000);
  await expect(frame(page)).toHaveAttribute("data-status", "waiting");
  await expect(frame(page)).toHaveAttribute("data-step", "s3");
  await expect(page.getByTestId("gribou-subtitle")).toContainText(QUESTION);
  const asked = (await lines(page)).filter((l) => l.text.includes(QUESTION));
  expect(asked.length).toBe(1); // asked once, never cut then asked again here
  // the answer sent: the question leaves the bubble
  const bar = page.getByTestId("answer-bar");
  await bar.locator("input").fill("elle augmente");
  await bar.locator('[data-action="send"]').click();
  await expect.poll(async () => (await page.getByTestId("gribou-subtitle").allTextContents()).some((t) => t.includes(QUESTION)), { timeout: 10_000 }).toBe(false);
});
