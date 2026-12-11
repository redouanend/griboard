// F1: every step comes beat by beat (POST …/suite/flux: its beats, then the whole step), the
// lesson goes on through them, and the page never freezes while it plays. The real (simulated)
// API: nothing paid. Then the fluidity measured by the browser reaches /cout (`fluidite`).
// Then the acknowledgement of a late answer. Run alone: `npx playwright test e2e/f1-fluidite.spec.ts`.
import path from "node:path";

import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./compte";
import { begin, fakeFil, reservoir } from "./fil-fake";
import { fakeMic, speak } from "./mic-fake";

// the microphone allowed (fake device) for the acknowledgement's tests, as in q1-traces
test.use({
  viewport: { width: 1280, height: 720 },
  permissions: ["microphone"],
  launchOptions: {
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${path.resolve(__dirname, "fixtures", "voix-simulee.wav")}`],
  },
});

const STATEMENT = encodeURIComponent("Un réservoir conique se remplit.");
const frame = (page: Page) => page.locator(".lesson-frame");
const stepNumber = async (page: Page) => Number((await frame(page).getAttribute("data-step").catch(() => ""))?.match(/^s(\d+)$/)?.[1] ?? 0);

test("F1: the next steps come beat by beat, the lesson plays on, no freeze", async ({ page }) => {
  // the long frames of the page (Chrome), counted from the start
  await page.addInitScript(() => {
    const w = window as unknown as { __frames: number[] };
    w.__frames = [];
    try {
      new PerformanceObserver((list) => {
        for (const e of list.getEntries()) w.__frames.push(e.duration);
      }).observe({ type: "long-animation-frame" });
    } catch {
      // not Chrome
    }
  });
  const streams: string[] = [];
  page.on("response", async (r) => {
    if (!r.url().endsWith("/suite/flux")) return;
    streams.push(await r.text().catch(() => ""));
  });
  await signIn(page);
  await page.goto(`/lecon/nouvelle?enonce=${STATEMENT}&vitesse=4&deroule=expose`);
  await expect(frame(page)).toBeVisible({ timeout: 90_000 });
  await begin(page);
  await expect.poll(() => stepNumber(page), { timeout: 120_000 }).toBeGreaterThanOrEqual(3);
  await expect(page.getByTestId("live-error")).toHaveCount(0);

  // each answer of …/suite/flux: lines, the last one the whole step; the beats before it are
  // each a prefix of it (never written again)
  await expect.poll(() => streams.length, { timeout: 30_000 }).toBeGreaterThanOrEqual(1);
  let beats = 0;
  for (const text of streams) {
    const lines = text.split("\n").filter((l) => l.trim()).map((l) => JSON.parse(l) as { type: string; step?: { id: string; beats: { say: string }[] } });
    const last = lines[lines.length - 1];
    if (last.type !== "step") continue;
    for (const line of lines.slice(0, -1)) {
      expect(line.type).toBe("temps");
      expect(line.step?.id).toBe(last.step?.id);
      expect(line.step?.beats.map((b) => b.say)).toEqual(last.step?.beats.slice(0, line.step?.beats.length).map((b) => b.say));
      beats += 1;
    }
  }
  expect(beats).toBeGreaterThan(0);

  // no freeze of the page (a frame of 200 ms or more) while the lesson plays
  const frames = await page.evaluate(() => (window as unknown as { __frames: number[] }).__frames);
  const freezes = frames.filter((d) => d >= 200);
  console.log(`F1 : ${frames.length} image(s) longue(s), ${freezes.length} gel(s) ≥ 200 ms, la plus longue ${Math.round(Math.max(0, ...frames))} ms`);
  expect(freezes.length).toBeLessThanOrEqual(1);

  // the fluidity measured by the browser, sent when the page is left, reaches /cout
  const id = new URL(page.url()).searchParams.get("session") ?? "";
  expect(id).toBeTruthy();
  await page.goto("/");
  await expect.poll(async () => {
    const cout = (await (await page.request.get(`/api/generation/fil/${id}/cout`)).json()) as { fluidite?: { etape?: { n: number } } };
    return cout.fluidite?.etape?.n ?? 0;
  }, { timeout: 15_000 }).toBeGreaterThanOrEqual(1);
});

// F1: the acknowledgement. The lesson « au fil » simulated (`fil-fake`), the recognition too
// (`mic-fake`); the tutor's phrases come from the API (fake voice).
const TUTOR = { id: "ines", name: "Inès", gender: "f", color: "#7a4", relances: { accueil: 4, tableau: 3, accuse_question: 1, accuse_demande: 1, accuse_incompris: 1 } };

async function askLate(page: Page, delay: number): Promise<{ played: string[]; ack: string }> {
  await page.addInitScript(() => {
    const w = window as unknown as { __played: string[] };
    w.__played = [];
    const play = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function () {
      w.__played.push(this.src);
      return play.call(this);
    };
  });
  let ack = "";
  page.on("response", async (r) => {
    if (r.url().includes("/dire/accuse_question.0")) ack = String(((await r.json().catch(() => ({}))) as { url?: string }).url ?? "");
  });
  await fakeMic(page);
  const raw = await reservoir(page);
  await fakeFil(page, { raw, voice: 1, tutor: TUTOR, handDelay: delay, hand: "Parce que le cône s'élargit." });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=1&deroule=expose&dev=1");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", /s\d/, { timeout: 60_000 });
  await expect.poll(() => ack, { timeout: 15_000 }).not.toBe("");
  await page.waitForTimeout(1_500);
  await speak(page, ["pourquoi", "le", "cône", "?"]);
  await page.waitForTimeout(delay + 1_500);
  const played = await page.evaluate(() => (window as unknown as { __played: string[] }).__played);
  return { played, ack: new URL(ack, page.url()).href };
}

test.describe("F1: the acknowledgement", () => {
  test("a late answer: « Bonne question. » is said first", async ({ page }) => {
    const { played, ack } = await askLate(page, 3_000);
    expect(played).toContain(ack);
  });

  test("an answer in time: nothing is said before it", async ({ page }) => {
    const { played, ack } = await askLate(page, 0);
    expect(played).not.toContain(ack);
  });
});
