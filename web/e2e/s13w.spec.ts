import path from "node:path";

import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");

// S13w: the target loop, without a headset (simulated): the tutor's own voice comes back through
// the microphone (nothing happens, nothing in the bar), a cough and « euh » (nothing), then a
// real question: silence at once, one answer, the check, « Je reprends », the sentence cut said
// again. Each delay is measured; red when a criterion is not met. The recognition is simulated
// (`__say`), as in s13u.spec.ts.
test.use({
  viewport: { width: 1280, height: 720 },
  permissions: ["microphone"],
  launchOptions: {
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${path.resolve(__dirname, "fixtures", "voix-simulee.wav")}`],
  },
});

type W = {
  __media: { ev: string; t: number }[];
  __saidAt: number;
  __recognitions?: number;
  __say: (t: string) => boolean;
};

async function fakeMic(page: Page) {
  await page.addInitScript(() => {
    const w = window as unknown as Record<string, unknown>;
    const media: { ev: string; t: number }[] = [];
    w.__media = media;
    const play = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function () {
      media.push({ ev: "play", t: performance.now() });
      return play.call(this);
    };
    const pause = HTMLMediaElement.prototype.pause;
    HTMLMediaElement.prototype.pause = function () {
      media.push({ ev: "pause", t: performance.now() });
      return pause.call(this);
    };
    class FakeRecognition {
      lang = "";
      continuous = false;
      interimResults = false;
      onresult: ((e: unknown) => void) | null = null;
      onerror: ((e: unknown) => void) | null = null;
      onend: (() => void) | null = null;
      start() {
        w.__recognitions = ((w.__recognitions as number | undefined) ?? 0) + 1;
        w.__rec = this;
      }
      stop() {
        // S13y: once ended, a recognition hears nothing more (the test spoke into a dead one)
        setTimeout(() => {
          if (w.__rec === this) w.__rec = null;
          this.onend?.();
        }, 10);
      }
      abort() {
        if (w.__rec === this) w.__rec = null;
        this.onend?.();
      }
    }
    w.SpeechRecognition = FakeRecognition;
    w.__say = (text: string) => {
      const rec = w.__rec as FakeRecognition | null;
      w.__saidAt ??= performance.now();
      rec?.onresult?.({ resultIndex: 0, results: [{ isFinal: false, 0: { transcript: text } }] });
      return !!rec;
    };
  });
}

/** The student speaks for ≈ 1.5 s (a growing transcript every 250 ms); returns when he spoke. */
async function speak(page: Page, words: string[]): Promise<{ from: number; to: number }> {
  // S13y: the recognition listens (it starts again after each end of speech)
  await expect.poll(() => page.evaluate(() => !!(window as unknown as { __rec?: unknown }).__rec), { timeout: 10_000 }).toBe(true);
  const from = await page.evaluate(() => {
    (window as unknown as { __saidAt?: number }).__saidAt = undefined;
    return performance.now();
  });
  let said = "";
  for (const word of words) {
    said = said ? `${said} ${word}` : word;
    expect(await page.evaluate((t) => (window as unknown as W).__say(t), said), said).toBe(true);
    await page.waitForTimeout(250);
  }
  const to = await page.evaluate(() => performance.now());
  return { from, to };
}

const plays = (page: Page, from: number, to: number) =>
  page.evaluate(([a, b]) => (window as unknown as W).__media.filter((m) => m.ev === "play" && m.t > a && m.t < b).length, [from, to]);

const pausedAfter = (page: Page, t: number) =>
  page.evaluate((from) => (window as unknown as W).__media.some((m) => m.ev === "pause" && m.t >= from), t);

const CUT_WAIT_MS = 2300; // longer than CUT_MIN_MS and the end of the speech (S13x: 1.3 s; 2 s after « euh »)

const recognitions = (page: Page) => page.evaluate(() => (window as unknown as W).__recognitions ?? 0);


type Mark = { gen: number; phase: string; t: number };
const frameState = (page: Page) =>
  page.evaluate(() => {
    const f = document.querySelector(".lesson-frame") as HTMLElement;
    return { status: f.dataset.status, seg: Number(f.dataset.seg), time: Number(f.dataset.time) };
  });
const bar = (page: Page) =>
  page.evaluate(() => [...document.querySelectorAll<HTMLInputElement>("input[data-heard]")].map((i) => i.value).join("|"));
const barge = (page: Page) => page.evaluate(() => ((window as unknown as { __griboardBarge?: { what: string }[] }).__griboardBarge ?? []).map((l) => l.what));
const interventions = async (page: Page) => (await calls(page)).filter((c) => c.kind === "intervention" && !c.aborted).length;

test("the tutor's echo and a cough do nothing; a question: silence, one answer, check, back, the sentence again", async ({ page }) => {
  await fakeMic(page);
  const raw = await reservoir(page);
  // I2: « oui » to the check goes to the model too, which decides a silence that resumes
  const yesDecision = { intentions: ["acquiescement"], reponse: "taire", reprise: "auto" };
  await fakeFil(page, { raw, voice: 2, check: "C'est plus clair ?", back: "Je reprends : on regardait le cône.", decisions: [{}, yesDecision] });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=1&deroule=expose&dev=1");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 60_000 });
  await expect.poll(() => recognitions(page), { timeout: 10_000 }).toBeGreaterThan(0);
  const lastIsPlay = () => page.evaluate(() => (window as unknown as W).__media.at(-1)?.ev);
  await expect.poll(lastIsPlay, { timeout: 20_000 }).toBe("play");

  // 1. without a headset: the tutor's sentence comes back through the microphone, a word misheard
  const said = (raw.steps.find((s) => s.id === "s1")?.beats.map((b) => b.say ?? "").join(" ") ?? "").split(/\s+/).filter(Boolean);
  expect(said.length).toBeGreaterThan(5);
  // S13zd: the first word that is not the tutor's cuts: the word misheard sounds like its own (« ont » for « On »)
  const echo = await speak(page, ["ont", ...said.slice(1, 7)]);
  await page.waitForTimeout(CUT_WAIT_MS);
  expect((await frameState(page)).status).toBe("playing");
  expect(await pausedAfter(page, echo.from)).toBe(false);
  expect(await bar(page)).toBe("");
  // 2. a cough, « euh »: never a cut
  await speak(page, ["euh"]);
  await page.waitForTimeout(CUT_WAIT_MS);
  await speak(page, ["hum", "euh"]);
  await page.waitForTimeout(CUT_WAIT_MS);
  expect((await frameState(page)).status).toBe("playing");
  expect(await barge(page)).not.toContain("cut");
  expect(await interventions(page)).toBe(0);
  expect(await bar(page)).toBe("");

  // 3. a real question: silence < 300 ms after the first words
  await expect.poll(() => page.evaluate(() => !!(window as unknown as { __rec?: unknown }).__rec), { timeout: 10_000 }).toBe(true);
  const before = await frameState(page);
  const q = await speak(page, ["Attends,", "pourquoi", "le", "cône", "?"]);
  // S13y: measured on the cut itself (the fixed sequence starts: « silence »), not on a pause of
  // the audio element: between two sentences nothing plays, there is nothing to pause
  const cutMs = await page.evaluate((from) => {
    const m = ((window as unknown as { __griboardFlow?: { phase: string; t: number }[] }).__griboardFlow ?? []).find((x) => x.phase === "silence" && x.t >= from);
    return m ? m.t - from : -1;
  }, q.from);
  expect(cutMs).toBeGreaterThanOrEqual(0);
  expect((await frameState(page)).status).not.toBe("playing");
  const cutAt = await frameState(page); // S13y: where the tutor was cut (the lesson is stopped)
  expect(cutMs).toBeLessThan(300); // S13zd: at the first word (S13x: 3 words, the 3rd 500 ms after the 1st)
  expect(await plays(page, q.from + 600, q.to)).toBe(0);
  expect(await bar(page)).toBe(""); // what he says is never written in the bar
  await expect(page.locator("input[data-heard]").first()).toHaveAttribute("placeholder", "Je t'écoute…");
  // one answer, to this question
  await expect(page.getByTestId("hand-reply")).toContainText("s'élargit", { timeout: 10_000 });
  expect(await bar(page)).toBe("");
  // « C'est plus clair ? » — « oui » is enough
  const flowLog = () => page.evaluate(() => (window as unknown as { __griboardFlow?: Mark[] }).__griboardFlow ?? []);
  await expect.poll(async () => (await flowLog()).at(-1)?.phase, { timeout: 10_000 }).toBe("check");
  await expect.poll(() => page.evaluate(() => !!(window as unknown as { __rec?: unknown }).__rec), { timeout: 3_000 }).toBe(true);
  const yes = await speak(page, ["oui"]);
  await expect(page.getByTestId("hand-reply")).toContainText("Je reprends", { timeout: 3_000 });
  // the lesson resumes at the start of the sentence cut: same segment, not after where it was cut
  await expect.poll(async () => (await frameState(page)).status, { timeout: 10_000 }).toBe("playing");
  const after = await frameState(page);
  // S13y: compared with where it was cut (the 3rd word comes ≈ 0.5 s after `before`: a sentence
  // may have started meanwhile, the test was red each time it did)
  expect(cutAt.seg).toBeGreaterThanOrEqual(before.seg);
  // cut in the silence that ends a segment: nothing to say again, the next segment starts
  expect(after.seg - cutAt.seg).toBeLessThanOrEqual(1);
  expect(after.seg).toBeGreaterThanOrEqual(cutAt.seg);
  if (after.seg === cutAt.seg) expect(after.time).toBeLessThanOrEqual(cutAt.time + 1.2); // read up to 1 s after it resumed (poll)
  expect(await interventions(page)).toBe(2); // I2: the question, then « oui » (a silence)
  expect(await bar(page)).toBe("");

  // the fixed sequence, in order, and its delays. I2: the answer to the check is a turn of its
  // own (the model decides): the question's turn ends at the check, « oui » says the transition
  const all = await flowLog();
  const gens = [...new Set(all.map((m) => m.gen))];
  expect(gens).toHaveLength(2);
  const first = all.filter((m) => m.gen === gens[0]).map((m) => m.phase);
  expect(first).toEqual(["silence", "reaction", "answer", "check"]);
  const marks = all.filter((m) => m.gen === gens[1]);
  expect(marks.map((m) => m.phase).slice(-2)).toEqual(["back", "lesson"]);
  const firstMarks = all.filter((m) => m.gen === gens[0]);
  const at = (phase: string) => (firstMarks.find((m) => m.phase === phase) ?? marks.find((m) => m.phase === phase))!.t;
  expect(at("silence") - q.from).toBeLessThan(500 + 300); // S13x: the 3rd word
  expect(at("reaction") - q.to).toBeLessThan(1600); // end of the speech (S13x: 1.3 s) → the tutor takes over
  expect(at("answer") - at("reaction")).toBeLessThan(1000);
  expect(at("back") - yes.to).toBeLessThan(1600); // « oui », end of the speech (1.3 s) → « Je reprends »
});
