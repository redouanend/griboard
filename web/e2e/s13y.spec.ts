import path from "node:path";

import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir, type Ev } from "./fil-fake";
import { barge, fakeMic, flowLog, say, speak, status } from "./mic-fake";

// S13y: the microphone without a headset (simulated recognition): a sentence said with a pause
// is answered once, whole; 4 s of silence after « C'est plus clair ? » resume the lesson; the
// listening starts again after a cut cancelled; Space held sends what is said, unfiltered; the
// correction of an answer heard back through the microphone is never taken as an answer.
test.use({
  viewport: { width: 1280, height: 720 },
  permissions: ["microphone"],
  launchOptions: {
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${path.resolve(__dirname, "fixtures", "voix-simulee.wav")}`],
  },
});

const frame = (page: Page) => page.locator(".lesson-frame");
const asked = async (page: Page) => (await calls(page)).filter((c) => c.kind === "intervention" && !c.aborted).map((c) => String(c.text));

async function lesson(page: Page) {
  await fakeMic(page);
  const raw = await reservoir(page);
  await fakeFil(page, { raw, voice: 2, check: "C'est plus clair ?", back: "Je reprends : on regardait le cône." });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=1&deroule=expose&dev=1");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 60_000 });
  await expect.poll(() => page.evaluate(() => (window as unknown as { __media: { ev: string }[] }).__media.at(-1)?.ev), { timeout: 20_000 }).toBe("play");
  return raw;
}

test("a sentence with a pause after « compris »: one answer, on the whole sentence; then 4 s of silence resume the lesson", async ({ page }) => {
  await lesson(page);
  const start = await speak(page, ["j'ai", "pas", "compris"]);
  await page.waitForTimeout(500); // the pause: 0.75 s without a word in all
  const whole = await speak(page, "pourquoi le filtre fait trois sur trois et pas cinq sur cinq".split(" "), start);
  await expect(page.getByTestId("hand-reply")).toContainText("s'élargit", { timeout: 10_000 });
  expect(await asked(page)).toEqual([whole]); // one answer only, never one on « j'ai pas compris »
  expect(await frame(page).getAttribute("data-annex")).not.toBe("1"); // no annex page opened meanwhile
  // « C'est plus clair ? »: nothing said for 4 s: « Je reprends », the lesson goes on
  await expect.poll(async () => (await flowLog(page)).at(-1)?.phase, { timeout: 10_000 }).toBe("check");
  const t0 = Date.now();
  await expect.poll(async () => (await flowLog(page)).at(-1)?.phase, { timeout: 12_000 }).toBe("lesson");
  expect(Date.now() - t0).toBeGreaterThan(3000);
  await expect.poll(() => status(page), { timeout: 10_000 }).toBe("playing");
  expect(await asked(page)).toEqual([whole]);
  const marks = await flowLog(page);
  expect(marks.filter((m) => m.gen === marks.at(-1)?.gen).map((m) => m.phase)).toEqual(["silence", "reaction", "answer", "check", "back", "lesson"]);
});

test("a cut cancelled (« Reprendre »): the listening starts again, the next sentence is heard; Space held sends unfiltered", async ({ page }) => {
  const raw = await lesson(page);
  await speak(page, ["Attends,", "pourquoi", "le"]);
  await expect.poll(async () => (await barge(page)).includes("cut"), { timeout: 5_000 }).toBe(true);
  await page.locator('[data-action="bar-resume"]').click(); // cancelled before the end of the speech
  await expect.poll(() => status(page), { timeout: 10_000 }).toBe("playing");
  expect(await asked(page)).toEqual([]);
  // a new sentence is heard (the listening stayed dead in the trial of 07/12)
  const question = await speak(page, ["Mais", "pourquoi", "le", "cône"]);
  await expect(page.getByTestId("hand-reply")).toContainText("s'élargit", { timeout: 10_000 });
  expect(await asked(page)).toEqual([question]);
  await say(page, "oui"); // « C'est plus clair ? »
  await expect.poll(() => status(page), { timeout: 15_000 }).toBe("playing");

  // a short press of Space still pauses and plays
  await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
  await page.keyboard.press("Space");
  await expect.poll(() => status(page), { timeout: 5_000 }).toBe("paused");
  await page.keyboard.press("Space");
  await expect.poll(() => status(page), { timeout: 5_000 }).toBe("playing");
  // Space held: what is said is sent as it is, even the tutor's own words (no echo filter)
  const tutor = (raw.steps.find((s) => s.id === "s1")?.beats.map((b) => b.say ?? "").join(" ") ?? "").split(/\s+/).slice(0, 6).join(" ");
  await page.keyboard.down("Space");
  await expect.poll(async () => (await barge(page)).includes("push to talk"), { timeout: 5_000 }).toBe(true);
  await say(page, tutor);
  await page.waitForTimeout(300);
  await page.keyboard.up("Space");
  await expect.poll(async () => (await asked(page)).at(-1), { timeout: 10_000 }).toBe(tutor);
});

test("interactive: the correction of an answer heard back through the microphone is never an answer", async ({ page }) => {
  const correction = "Presque : regarde bien le rayon de la surface quand le niveau monte.";
  await page.addInitScript(() => localStorage.setItem("griboard.reglages", JSON.stringify({ listen: false })));
  await page.addInitScript(() => {
    const w = window as unknown as Record<string, unknown>;
    class FakeRecognition {
      lang = "";
      continuous = false;
      interimResults = false;
      onresult: ((e: unknown) => void) | null = null;
      onerror: ((e: unknown) => void) | null = null;
      onend: (() => void) | null = null;
      start() {
        // the loudspeaker replays the correction into the microphone, a word misheard, in two parts
        const heard = ["presque regarde bien le rayon", "presque regarde bien le rayon de la surface quand le niveau monde"];
        heard.forEach((t, i) => setTimeout(() => this.onresult?.({ resultIndex: 0, results: [{ isFinal: i === 1, 0: { transcript: t } }] }), 200 + 400 * i));
        w.__recognitions = ((w.__recognitions as number | undefined) ?? 0) + 1;
      }
      stop() {
        setTimeout(() => this.onend?.(), 10);
      }
      abort() {
        this.onend?.();
      }
    }
    w.SpeechRecognition = FakeRecognition;
  });
  const raw = await reservoir(page);
  const verdicts: Ev[] = [{ verdict: "presque", by: "modele", missing: "Regarde le rayon.", relance: correction, voice: { url: "/api/voix/t1/correction.mp3" } }];
  await fakeFil(page, { raw, verdicts });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10&dev=1");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 120_000 });
  const bar = page.getByTestId("answer-bar");
  await bar.locator("input").fill("elle augmente");
  await bar.locator('[data-action="send"]').click();
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "reponse").length, { timeout: 10_000 }).toBe(1);
  await expect(page.getByTestId("verdict")).toHaveText("Regarde le rayon.", { timeout: 10_000 }); // written; `correction` is said
  // one more try: the microphone opens while the correction is still in the air
  await expect(bar.locator('[data-action="mic"]')).toBeEnabled({ timeout: 10_000 });
  await bar.locator('[data-action="mic"]').click();
  await expect.poll(() => page.evaluate(() => (window as unknown as { __recognitions?: number }).__recognitions ?? 0), { timeout: 5_000 }).toBeGreaterThan(0);
  await page.waitForTimeout(3000);
  expect((await calls(page)).filter((c) => c.kind === "reponse").map((c) => c.text)).toEqual(["elle augmente"]);
  await expect(frame(page)).toHaveAttribute("data-status", "waiting");
  expect(await bar.locator("input").inputValue()).toBe("");
});
