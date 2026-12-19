// MIC1: the microphone on an iPhone (trial of 19/12: « J'écoute », then nothing; 0 s sent to the
// API). MIC2 (trial of 19/12, 20 h 58: no tutor's voice at all after MIC1): on iOS the microphone
// is open only while the student speaks (no continuous listening), every track is stopped after
// the recording, and the audio session (`navigator.audioSession`, simulated) is « playback » out
// of it. Simulated in Chrome: an iPhone's user agent (Chrome iOS), a recognition that exists but
// must never be used, and a recorder that records only MP4 (`isTypeSupported` false for webm and
// ogg). Chromium's fake microphone reads e2e/fixtures/voix-simulee.wav (1.2 s of silence, 1.5 s
// of a voice-like tone, 1.3 s of silence): the student touches 🎙️, speaks, the recording ends
// on the silence (or a second touch), goes to /transcrire as audio/mp4 (simulated), and the
// student's sentence reaches the tutor, whose voice plays again, full volume.
import path from "node:path";

import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir } from "./fil-fake";

const WAV = path.resolve(__dirname, "fixtures", "voix-simulee.wav");
const IPHONE_CHROME =
  "Mozilla/5.0 (iPhone; CPU iPhone OS 18_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/131.0.6778.73 Mobile/15E148 Safari/604.1";

test.use({
  viewport: { width: 1280, height: 720 },
  userAgent: IPHONE_CHROME,
  permissions: ["microphone"],
  launchOptions: {
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${WAV}`, "--autoplay-policy=no-user-gesture-required"],
  },
});

test("iPhone: no continuous listening; 🎙️ records in MP4, transcribed and answered; the voice plays before and after", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, verdicts: [], voice: 2 }); // MIC2: the beats are said (2 s each)
  // after fakeFil: its fetch is wrapped
  await page.addInitScript(() => {
    const w = window as unknown as Record<string, unknown>;
    // a recognition that exists (as on iOS) but must never start
    w.__recognitions = 0;
    w.webkitSpeechRecognition = class {
      start() {
        w.__recognitions = (w.__recognitions as number) + 1;
      }
      stop() {}
      abort() {}
    };
    delete w.SpeechRecognition;
    // WebKit's recorder: MP4 only (Chrome records its own format underneath, said to be mp4)
    const Real = window.MediaRecorder;
    w.__asked = [];
    class IosRecorder extends Real {
      constructor(stream: MediaStream, options?: MediaRecorderOptions) {
        (w.__asked as unknown[]).push(options?.mimeType ?? "");
        super(stream);
      }
      get mimeType() {
        return "audio/mp4";
      }
      static isTypeSupported(t: string) {
        return t.startsWith("audio/mp4");
      }
    }
    w.MediaRecorder = IosRecorder;
    // MIC2: every capture, every audio element played, and the audio session (Safari 16.4+)
    const streams: MediaStream[] = (w.__streams = []);
    const md = navigator.mediaDevices;
    const gum = md.getUserMedia.bind(md);
    md.getUserMedia = async (c?: MediaStreamConstraints) => {
      const s = await gum(c);
      streams.push(s);
      return s;
    };
    const played: HTMLMediaElement[] = (w.__played = []);
    const play = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function (this: HTMLMediaElement) {
      if (!played.includes(this)) played.push(this);
      return play.call(this);
    };
    const session = { type: "auto" };
    const history: string[] = (w.__sessionHistory = []);
    Object.defineProperty(navigator, "audioSession", {
      configurable: true,
      value: {
        get type() {
          return session.type;
        },
        set type(t: string) {
          session.type = t;
          history.push(t);
        },
      },
    });
    const traces: unknown[] = (w.__micTraces = []);
    const sent: unknown[] = (w.__sentAudio = []);
    const inner = window.fetch.bind(window);
    window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
      if (url.endsWith("/micro/trace")) {
        traces.push(JSON.parse(String(init?.body)));
        return new Response(null, { status: 204 });
      }
      if (url.endsWith("/transcrire") && init?.body instanceof FormData) {
        const f = init.body.get("audio") as File;
        sent.push({ type: f.type, name: f.name, size: f.size });
      }
      return inner(input, init);
    };
  });
  await page.goto("/lecon/nouvelle?enonce=" + encodeURIComponent("Un réservoir conique se remplit…") + "&vitesse=10");
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  await begin(page);
  // MIC2: the tutor's voice plays (full volume, not muted), with no microphone open
  await expect.poll(() => voicePlaying(page), { timeout: 60_000 }).toBe(true);
  expect(await page.evaluate(() => (window as unknown as { __streams: unknown[] }).__streams.length)).toBe(0); // no continuous listening
  expect(await page.evaluate(() => (window as unknown as { __sessionHistory: string[] }).__sessionHistory)).toContain("playback");
  await page.waitForTimeout(1_500);
  expect(await page.evaluate(() => (window as unknown as { __streams: unknown[] }).__streams.length)).toBe(0);
  // the student touches 🎙️ and speaks: recorded, sent as MP4, the transcript (simulated) goes to the tutor
  await page.locator('[data-action="listen"]').click();
  await expect.poll(() => page.evaluate(() => (window as unknown as { __streams: unknown[] }).__streams.length), { timeout: 10_000 }).toBe(1);
  expect(await page.evaluate(() => (window as unknown as { __sessionHistory: string[] }).__sessionHistory.at(-1))).toBe("play-and-record");
  await expect.poll(() => page.evaluate(() => ((window as unknown as { __sentAudio: unknown[] }).__sentAudio ?? []).length), { timeout: 60_000 }).toBeGreaterThan(0);
  const sent = (await page.evaluate(() => (window as unknown as { __sentAudio: unknown[] }).__sentAudio)) as { type: string; name: string; size: number }[];
  expect(sent[0]).toMatchObject({ type: "audio/mp4", name: "reponse.m4a" });
  expect(sent[0].size).toBeGreaterThan(0);
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "intervention").length, { timeout: 120_000 }).toBeGreaterThan(0);
  expect((await calls(page)).find((c) => c.kind === "intervention")).toMatchObject({ text: "la hauteur monte" });
  // MIC2: every track stopped, the session back to « playback », the voice plays again
  await expect.poll(() => page.evaluate(() => (window as unknown as { __streams: MediaStream[] }).__streams.every((s) => s.getTracks().every((t) => t.readyState === "ended")))).toBe(true);
  expect(await page.evaluate(() => (window as unknown as { __streams: unknown[] }).__streams.length)).toBe(1);
  expect(await page.evaluate(() => (window as unknown as { __sessionHistory: string[] }).__sessionHistory.at(-1))).toBe("playback");
  await expect.poll(() => voicePlaying(page), { timeout: 120_000 }).toBe(true);
  // the recognition never started; the recorder was asked for MP4
  expect(await page.evaluate(() => (window as unknown as { __recognitions: number }).__recognitions)).toBe(0);
  expect(await page.evaluate(() => (window as unknown as { __asked: string[] }).__asked)).toContain("audio/mp4");
  // the traces: the way, the format, sent, a text; marked iOS (Chrome); never the words
  const traces = (await page.evaluate(() => (window as unknown as { __micTraces: unknown[] }).__micTraces)) as { etape: string; voie?: string; format?: string; ios: boolean; navigateur: string }[];
  const stages = traces.map((t) => t.etape);
  for (const s of ["voie", "enregistre", "arret", "envoye", "texte"]) expect(stages).toContain(s);
  expect(traces.find((t) => t.etape === "voie")).toMatchObject({ voie: "enregistrement", ios: true, navigateur: "ios-chrome" });
  expect(traces.find((t) => t.etape === "enregistre")?.format).toBe("audio/mp4");
  expect(JSON.stringify(traces)).not.toContain("hauteur");
});

/** MIC2: an audio element plays, full volume, not muted. */
function voicePlaying(page: Page): Promise<boolean> {
  return page.evaluate(() =>
    (window as unknown as { __played: HTMLMediaElement[] }).__played.some((a) => !a.paused && !a.ended && a.volume === 1 && !a.muted),
  );
}
