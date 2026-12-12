// STT1: the recognition in a stream (here Soniox, simulated: the API's ticket and the provider's
// WebSocket are answered by the test, never a real service), on a browser without its own
// recognition (Firefox-like: SpeechRecognition removed). Chromium's fake microphone reads
// e2e/fixtures/voix-simulee.wav in a loop (1.2 s of silence, 1.5 s of a voice-like tone, 1.3 s
// of silence): the stream opens only on the voice, the provider's endpoint ends the speech, the
// student's words go to the tutor, and the seconds sent are reported to the API.
import path from "node:path";

import { expect, test, type Page, type WebSocketRoute } from "@playwright/test";

import { begin, calls, fakeFil, reservoir } from "./fil-fake";

const WAV = path.resolve(__dirname, "fixtures", "voix-simulee.wav");

test.use({
  viewport: { width: 1280, height: 720 },
  permissions: ["microphone"],
  launchOptions: {
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${WAV}`],
  },
});

interface Stream {
  protocols: string;
  first: string;
  seconds: number; // audio received
  loudFrom: number | null; // seconds of audio before the first loud chunk
  ended: boolean;
}

/** The provider: a voice heard, then 0.3 s of silence → the final words and `<end>`. */
function fakeSoniox(page: Page, streams: Stream[]) {
  return page.routeWebSocket(/stt-rt\.soniox\.com/, (ws: WebSocketRoute) => {
    const s: Stream = { protocols: "", first: "", seconds: 0, loudFrom: null, ended: false };
    streams.push(s);
    let quiet = 0;
    let loudSeen = false;
    ws.onMessage((m) => {
      if (typeof m === "string") {
        if (!s.first) s.first = m;
        if (m === "") ws.send(JSON.stringify({ tokens: [], finished: true }));
        return;
      }
      const pcm = new Int16Array(m.buffer, m.byteOffset, Math.floor(m.byteLength / 2));
      let sum = 0;
      for (const v of pcm) sum += v * v;
      const loud = Math.sqrt(sum / Math.max(1, pcm.length)) / 32768 > 0.01;
      if (loud && s.loudFrom === null) s.loudFrom = s.seconds;
      s.seconds += pcm.length / 16000;
      if (s.ended) return;
      if (loud) {
        if (!loudSeen) ws.send(JSON.stringify({ tokens: [{ text: "Pourquoi", is_final: false }] }));
        loudSeen = true;
        quiet = 0;
      } else if (loudSeen && (quiet += pcm.length / 16000) >= 0.3) {
        s.ended = true;
        ws.send(JSON.stringify({ tokens: [{ text: "Pourquoi le cône ?", is_final: true }, { text: "<end>", is_final: true }] }));
      }
    });
  });
}

test("Soniox in a stream, without the browser's recognition: only the speech is sent, the provider ends it", async ({ page }) => {
  const streams: Stream[] = [];
  await fakeSoniox(page, streams);
  const raw = await reservoir(page);
  await fakeFil(page, { raw, verdicts: [] });
  // after fakeFil: its fetch is wrapped. The API's ticket (a temporary key) and the reports.
  await page.addInitScript(() => {
    const w = window as unknown as Record<string, unknown>;
    delete w.SpeechRecognition;
    delete w.webkitSpeechRecognition;
    const reports: unknown[] = (w.__fluxReports = []);
    const inner = window.fetch.bind(window);
    const json = (v: unknown) => new Response(JSON.stringify(v), { status: 200, headers: { "content-type": "application/json" } });
    window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
      if (url.endsWith("/flux/jeton"))
        return json({
          fournisseur: "soniox",
          url: "wss://stt-rt.soniox.com/transcribe-websocket",
          protocoles: ["soniox-api-key", "snx_temp_e2e"],
          debut: { model: "stt-rt-v6", audio_format: "pcm_s16le", sample_rate: 16000, num_channels: 1, language_hints: ["fr"], enable_endpoint_detection: true },
          expire_s: 60,
          taux: 16000,
        });
      if (url.endsWith("/voix/reveil")) {
        w.__wakes = ((w.__wakes as number | undefined) ?? 0) + 1;
        return new Response(null, { status: 204 });
      }
      if (url.endsWith("/flux/fin")) {
        reports.push(JSON.parse(String(init?.body)));
        return json({ secondes: 0, cout_usd: 0 });
      }
      return inner(input, init);
    };
  });
  await page.goto("/lecon/nouvelle?enonce=" + encodeURIComponent("Un réservoir conique se remplit…") + "&vitesse=10");
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  await begin(page);
  // the voice heard through the stream: the tutor answers it
  await expect(page.getByTestId("hand-reply")).toBeVisible({ timeout: 60_000 });
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "intervention").length, { timeout: 120_000 }).toBeGreaterThan(0);
  expect((await calls(page)).find((c) => c.kind === "intervention")).toMatchObject({ text: "Pourquoi le cône ?" });
  // the stream: the config first (no key in it), then only the speech (0.4 s kept before it)
  expect(streams.length).toBeGreaterThan(0);
  const s = streams[0];
  expect(JSON.parse(s.first)).toMatchObject({ model: "stt-rt-v6", audio_format: "pcm_s16le", sample_rate: 16000 });
  expect(s.first).not.toContain("api_key");
  expect(s.ended).toBe(true);
  expect(s.loudFrom).not.toBeNull();
  expect(s.loudFrom!).toBeLessThan(0.6); // the stream opened on the voice, not in the silence
  expect(s.seconds).toBeLessThan(2.8); // the voice (1.5 s), what was kept before, the end
  // the report: seconds sent, the end given by the provider, end of speech → final text
  await expect.poll(() => page.evaluate(() => ((window as unknown as { __fluxReports: unknown[] }).__fluxReports ?? []).length), { timeout: 10_000 }).toBeGreaterThan(0);
  const reports = (await page.evaluate(() => (window as unknown as { __fluxReports: unknown[] }).__fluxReports)) as { fournisseur: string; secondes: number; par_fournisseur: boolean; final_ms: number }[];
  expect(reports[0]).toMatchObject({ fournisseur: "soniox", par_fournisseur: true, secours: false });
  expect(reports[0].secondes).toBeGreaterThan(0.5);
  expect(reports[0].final_ms).toBeLessThan(1000);
  // R2 (I1): the voice woken as soon as the student started speaking
  expect(await page.evaluate(() => (window as unknown as { __wakes?: number }).__wakes ?? 0)).toBeGreaterThan(0);
});
