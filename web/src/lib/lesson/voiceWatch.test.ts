// S13d: the continuous listening with a simulated microphone (no browser).
import { describe, expect, it } from "vitest";
import { readTuning, saveTuning, startVoiceWatch, TUNING_KEY, type MicReading, type WatchEnv } from "./interrupt";

/** A fake microphone: `amp` is the amplitude of the signal read at each tick. */
function fakeEnv(state = "running") {
  const sim = { amp: 0, t: 0, tick: () => undefined as void, resumed: 0, gesture: () => undefined as void, stopped: false };
  const ctx = {
    state,
    resume: () => {
      sim.resumed++;
      ctx.state = "running";
      return Promise.resolve();
    },
    close: () => Promise.resolve(),
    createAnalyser: () => ({
      fftSize: 0,
      getFloatTimeDomainData: (buf: Float32Array) => {
        // a 220 Hz sine, or silence while the context is suspended (what Chrome does)
        for (let i = 0; i < buf.length; i++) buf[i] = ctx.state === "running" ? sim.amp * Math.sin((2 * Math.PI * 220 * i) / 48000) : 0;
      },
    }),
    createMediaStreamSource: () => ({ connect: () => undefined }),
  };
  const stream = { getTracks: () => [{ stop: () => (sim.stopped = true) }] };
  const env: WatchEnv = {
    getUserMedia: () => Promise.resolve(stream as unknown as MediaStream),
    newContext: () => ctx as unknown as AudioContext,
    every: (fn) => {
      sim.tick = () => {
        sim.t += 50;
        fn();
      };
      return () => (sim.tick = () => undefined);
    },
    now: () => sim.t,
    onGesture: (fn) => {
      sim.gesture = fn;
      return () => (sim.gesture = () => undefined);
    },
  };
  return { sim, ctx, env };
}

const ticks = (sim: { tick: () => void }, n: number, between?: () => void) => {
  for (let i = 0; i < n; i++) {
    sim.tick();
    between?.();
  }
};

describe("startVoiceWatch (S13d: the continuous listening fires)", () => {
  it("a voice of 400 ms is detected; silence is not", async () => {
    const { sim, env } = fakeEnv();
    let heard = 0;
    await startVoiceWatch(() => heard++, { env });
    sim.amp = 0.001;
    ticks(sim, 20);
    expect(heard).toBe(0);
    sim.amp = 0.2; // RMS ≈ 0.14, above 0.02
    ticks(sim, 8);
    expect(heard).toBe(1);
  });

  it("pause(false) called at every render (each karaoké frame) no longer resets the count", async () => {
    const { sim, env } = fakeEnv();
    let heard = 0;
    const w = await startVoiceWatch(() => heard++, { env });
    w.setTutorSpeaking(true);
    sim.amp = 0.3; // RMS ≈ 0.21, above 0.02 × 2.5
    ticks(sim, 7, () => w.pause(false));
    expect(heard).toBe(1);
  });

  it("a paused watch hears nothing; a real change resets", async () => {
    const { sim, env } = fakeEnv();
    let heard = 0;
    const w = await startVoiceWatch(() => heard++, { env });
    w.pause(true);
    sim.amp = 0.3;
    ticks(sim, 10);
    expect(heard).toBe(0);
    w.pause(false);
    ticks(sim, 8);
    expect(heard).toBe(1);
  });

  it("a suspended context is resumed (autoplay policy), and the levels are reported", async () => {
    const { sim, ctx, env } = fakeEnv("suspended");
    ctx.resume = () => {
      sim.resumed++;
      return Promise.resolve(); // Chrome refuses without a gesture: still suspended
    };
    const readings: MicReading[] = [];
    let heard = 0;
    await startVoiceWatch(() => heard++, { env, onLevel: (r) => readings.push(r) });
    expect(sim.resumed).toBeGreaterThan(0);
    sim.amp = 0.3;
    ticks(sim, 4);
    expect(readings.at(-1)).toMatchObject({ rms: 0, context: "suspended" });
    // the next gesture resumes it
    ctx.resume = () => {
      ctx.state = "running";
      return Promise.resolve();
    };
    sim.gesture();
    ticks(sim, 8);
    expect(heard).toBe(1);
    expect(readings.at(-1)?.context).toBe("running");
    expect(readings.some((r) => r.voice)).toBe(true);
  });

  it("uses the tuning given, and stop releases the microphone", async () => {
    const { sim, env } = fakeEnv();
    let heard = 0;
    const w = await startVoiceWatch(() => heard++, { env, tuning: { level: 0.5, factor: 2, minMs: 300 } });
    sim.amp = 0.3;
    ticks(sim, 10);
    expect(heard).toBe(0); // under 0.5
    w.stop();
    expect(sim.stopped).toBe(true);
  });
});

describe("readTuning / saveTuning", () => {
  const store = () => {
    const m = new Map<string, string>();
    return { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => void m.set(k, v) };
  };
  it("defaults, saved values, bad values ignored", () => {
    const s = store();
    expect(readTuning(s)).toEqual({ level: 0.02, factor: 2.5, minMs: 200 });
    saveTuning({ level: 0.05, factor: 3, minMs: 250 }, s);
    expect(readTuning(s)).toEqual({ level: 0.05, factor: 3, minMs: 250 });
    s.setItem(TUNING_KEY, JSON.stringify({ level: -1, factor: "x", minMs: 9999 }));
    expect(readTuning(s)).toEqual({ level: 0.02, factor: 2.5, minMs: 200 });
    s.setItem(TUNING_KEY, "{oops");
    expect(readTuning(s).level).toBe(0.02);
  });
});

describe("S13p: heard while the tutor speaks, the microphone opened again", () => {
  it("the student's voice over the tutor is never learned as echo: heard during the voice", async () => {
    const { sim, env } = fakeEnv();
    let heard = 0;
    let loud = false;
    const w = await startVoiceWatch(() => heard++, { env, speaking: () => loud });
    sim.amp = 0.004; // the quiet room: calibrated
    ticks(sim, 25);
    loud = true;
    w.setTutorSpeaking(true);
    sim.amp = 0.006; // what the echo cancellation leaves of the tutor
    ticks(sim, 40);
    expect(heard).toBe(0);
    sim.amp = 0.05; // the student speaks over the tutor (RMS ≈ 0.035), for 3 s
    ticks(sim, 60);
    expect(heard).toBeGreaterThan(0);
  });

  it("a stream that ends calls onLost (once), a stop on purpose does not", async () => {
    const { env } = fakeEnv();
    const listeners: Record<string, () => void> = {};
    const track = { muted: false, stop: () => undefined, addEventListener: (k: string, f: () => void) => (listeners[k] = f) };
    const stream = { getTracks: () => [track], getAudioTracks: () => [track] };
    env.getUserMedia = () => Promise.resolve(stream as unknown as MediaStream);
    let lost = 0;
    const w = await startVoiceWatch(() => undefined, { env, onLost: () => lost++ });
    listeners.ended();
    listeners.ended();
    expect(lost).toBe(1);
    const w2 = await startVoiceWatch(() => undefined, { env, onLost: () => lost++ });
    w2.stop();
    listeners.ended();
    expect(lost).toBe(1);
    w.stop();
  });
});
