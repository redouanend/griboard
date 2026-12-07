// S13x, point 0 bis: the microphone threshold, the end of the speech, the cut over the tutor.
import { describe, expect, it } from "vitest";
import { BargeGate, LEVEL_MIN, RoomLevel, SPEECH_END_LONG_MS, SPEECH_END_MS, VoiceDetector, speechEndMs, startVoiceWatch, DEFAULT_TUNING, TUNING_KEY, type WatchEnv } from "./interrupt";

const feedMany = (r: RoomLevel, level: number, n: number, speaking = false) => {
  for (let i = 0; i < n; i++) r.feed(level * (1 + (i % 3) * 0.05), speaking);
};

describe("S13x: the microphone threshold on real levels", () => {
  it("hears a student at 0.01 to 0.03 in a room at 0.001, tutor silent or speaking", () => {
    const r = new RoomLevel();
    feedMany(r, 0.001, 40);
    for (const speaking of [false, true]) {
      const th = r.threshold(speaking, DEFAULT_TUNING);
      expect(th).toBeLessThan(0.01);
      for (const voice of [0.01, 0.02, 0.03]) {
        const d = new VoiceDetector();
        let heard = false;
        for (let t = 0; t <= 400; t += 50) heard = d.feed(voice, t, speaking, th) || heard;
        expect(heard).toBe(true);
      }
      // the room alone is never a voice
      const d = new VoiceDetector();
      let noise = false;
      for (let t = 0; t <= 2000; t += 50) noise = d.feed(0.0012, t, speaking, th) || noise;
      expect(noise).toBe(false);
    }
  });

  it("follows the noise: a calibration made during a sound comes back down", () => {
    const r = new RoomLevel();
    feedMany(r, 0.011, 20); // a sound of the application not marked as speaking
    expect(r.threshold(false, DEFAULT_TUNING)).toBeGreaterThan(0.03);
    feedMany(r, 0.0009, 20 * 9); // ≈ 9 s of the real room
    expect(r.threshold(false, DEFAULT_TUNING)).toBe(LEVEL_MIN);
  });

  it("does not learn the student's voice nor the tutor's as noise", () => {
    const r = new RoomLevel();
    feedMany(r, 0.001, 40);
    // the student speaks 3 s, with the short dips of a real voice
    for (let i = 0; i < 60; i++) r.feed(i % 7 === 0 ? 0.0011 : 0.02, false);
    feedMany(r, 0.03, 100, true);
    expect(r.threshold(false, DEFAULT_TUNING)).toBe(LEVEL_MIN);
  });

  it("ignores a tuning saved on /dev/micro in a lesson (kept with ?dev=1)", async () => {
    const store = new Map<string, string>([[TUNING_KEY, JSON.stringify({ level: 0.0328, factor: 2.5, minMs: 200 })]]);
    (globalThis as unknown as { localStorage: unknown }).localStorage = { getItem: (k: string) => store.get(k) ?? null, setItem: () => undefined, removeItem: () => undefined };
    const run = async (dev: boolean) => {
      let tick: () => void = () => undefined;
      const seen: number[] = [];
      const env: WatchEnv = {
        getUserMedia: async () => ({ getTracks: () => [], getAudioTracks: () => [] }) as unknown as MediaStream,
        newContext: () => ({
          state: "running", resume: async () => undefined, close: async () => undefined,
          createAnalyser: () => ({ fftSize: 0, getFloatTimeDomainData: (b: Float32Array) => b.fill(0.001) }),
          createMediaStreamSource: () => ({ connect: () => undefined }),
        }) as unknown as AudioContext,
        onGesture: () => () => undefined,
        every: (f) => { tick = f; return () => undefined; },
        now: () => 0,
      };
      await startVoiceWatch(() => undefined, { env, dev, onLevel: (m) => seen.push(m.threshold) });
      for (let i = 0; i < 40; i++) tick();
      return seen.at(-1)!;
    };
    expect(await run(true)).toBeCloseTo(0.0328);
    expect(await run(false)).toBe(LEVEL_MIN);
    delete (globalThis as unknown as { localStorage?: unknown }).localStorage;
  });
});

describe("S13x: the end of the speech", () => {
  it("is 1.2 to 1.5 s", () => {
    expect(SPEECH_END_MS).toBeGreaterThanOrEqual(1200);
    expect(SPEECH_END_MS).toBeLessThanOrEqual(1500);
    expect(speechEndMs("pourquoi le filtre fait trois sur trois")).toBe(SPEECH_END_MS);
    expect(speechEndMs("tu m'entends ?")).toBe(SPEECH_END_MS);
  });

  it("is ≈ 2 s when the sentence visibly goes on", () => {
    for (const t of ["le filtre est petit et", "oui mais", "c'est parce que", "donc", "genre", "je voulais dire euh", "le fil-", "j'ai pas compris", "Je comprends pas", "non mais j'ai toujours pas compris", "j'ai pas compris pourquoi"]) {
      expect(speechEndMs(t), t).toBe(SPEECH_END_LONG_MS);
    }
    // a pause of 0.5 s after « compris » never ends the speech
    expect(speechEndMs("j'ai pas compris")).toBeGreaterThan(500 + 700);
  });
});

describe("S13x: cutting the tutor while it speaks asks for 3 words", () => {
  it("2 words, or one word that stays, are not enough over the tutor's voice", () => {
    const g = new BargeGate();
    expect(g.feed("attends", 0, true)).toBe(false);
    expect(g.feed("attends", 2000, true)).toBe(false);
    expect(g.feed("attends pourquoi", 2100, true)).toBe(false);
    expect(g.feed("attends pourquoi trois", 2200, true)).toBe(true);
    expect(g.feed("euh attends hum pourquoi", 2300, true)).toBe(false);
  });

  it("tutor silent: 2 words, or one word that stays 600 ms", () => {
    const g = new BargeGate();
    expect(g.feed("attends pourquoi", 0)).toBe(true);
    g.reset();
    expect(g.feed("attends", 0)).toBe(false);
    expect(g.feed("attends", 650)).toBe(true);
  });
});
