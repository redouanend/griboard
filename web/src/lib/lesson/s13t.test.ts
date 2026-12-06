// S13t: Gribou answers live (Gemini Live): audio conversions, cost, address, lesson setting.
import { describe, expect, it } from "vitest";

import { exchangeCost, fromPcm16, lessonLiveEstimate, liveUrl, toPcm16k } from "./gemini-live";
import { DEFAULT_SETTINGS, sanitizeSettings } from "./settings";

describe("S13t Gemini Live", () => {
  it("resamples 48 kHz floats to 16 kHz PCM 16 bits", () => {
    const input = new Float32Array(4800).fill(0.5);
    const pcm = toPcm16k(input, 48_000);
    expect(pcm.byteLength).toBe(1600 * 2);
    const back = fromPcm16(pcm);
    expect(back[10]).toBeCloseTo(0.5, 3);
  });

  it("clips out-of-range samples", () => {
    const back = fromPcm16(toPcm16k(new Float32Array([2, -2]), 16_000));
    expect(back[0]).toBeCloseTo(1, 3);
    expect(back[1]).toBe(-1);
  });

  it("costs an exchange from its durations (prices of 06/12/2026)", () => {
    expect(exchangeCost(60, 60)).toBeCloseTo(0.023, 6);
    expect(lessonLiveEstimate(2, 6)).toBeCloseTo(0.023 + (6 * 1500 * 0.75) / 1e6, 6);
  });

  it("goes through the API, never Google directly", () => {
    expect(liveUrl({ protocol: "https:", host: "griboard.fr" })).toBe("wss://griboard.fr/api/live/ws");
    expect(liveUrl({ protocol: "http:", host: "localhost:3000" })).toBe("ws://localhost:3000/api/live/ws");
  });

  it("« Gribou répond en direct » is off by default, tone Copain", () => {
    expect(DEFAULT_SETTINGS.gribouLive).toBe(false);
    expect(DEFAULT_SETTINGS.gribouTon).toBe("copain");
    expect(sanitizeSettings({ gribouLive: true, gribouTon: "prof" })).toMatchObject({ gribouLive: true, gribouTon: "prof" });
    expect(sanitizeSettings({ gribouTon: "pirate" }).gribouTon).toBe("copain");
  });
});

describe("S13t openLiveText (lesson)", () => {
  it("sends the context and the words, says Gribou's text, hands back at the end", async () => {
    const { openLiveText } = await import("./gemini-live");
    class FakeCtx { currentTime = 0; destination = {}; close() { return Promise.resolve(); } }
    (globalThis as unknown as { AudioContext: unknown }).AudioContext = FakeCtx;
    const sent: string[] = [];
    const sock = { send: (d: string) => sent.push(d), close: () => undefined } as unknown as WebSocket & { onopen: () => void; onmessage: (e: { data: unknown }) => void };
    const said: string[] = [];
    const speaking: boolean[] = [];
    openLiveText({ ton: "prof", sujet: "Dérivées", tuteur: "Inès", tableau: [{ texte: "f'(x) = 2x" }] }, "pourquoi 2x ?", {
      onSaid: (t) => said.push(t),
      onSpeaking: (s) => speaking.push(s),
    }, () => sock);
    sock.onopen();
    expect(JSON.parse(sent[0])).toMatchObject({ type: "start", ton: "prof", tuteur: "Inès" });
    expect(JSON.parse(sent[1])).toEqual({ type: "texte", texte: "pourquoi 2x ?" });
    sock.onmessage({ data: JSON.stringify({ type: "said", texte: "Je laisse Inès continuer !" }) });
    sock.onmessage({ data: JSON.stringify({ type: "done", audio_entree_s: 0, audio_sortie_s: 0, cout: 0 }) });
    expect(said).toEqual(["Je laisse Inès continuer !"]);
    expect(speaking).toEqual([false]);
  });
});
