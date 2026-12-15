// S13i: Gribou never taken for the student (echo of any voice of the application), and a
// threshold calibrated on the room.
import { describe, expect, it } from "vitest";
import { DEFAULT_TUNING, LEVEL_MIN, RoomLevel, startVoiceWatch, type WatchEnv } from "./interrupt";
import { ECHO_WINDOW_MS, SpokenLog } from "./spoken";

function fakeEnv() {
  const sim = { amp: 0, t: 0, tick: () => undefined as void };
  const ctx = {
    state: "running",
    resume: () => Promise.resolve(),
    close: () => Promise.resolve(),
    createAnalyser: () => ({
      fftSize: 0,
      getFloatTimeDomainData: (buf: Float32Array) => {
        for (let i = 0; i < buf.length; i++) buf[i] = sim.amp * Math.sin((2 * Math.PI * 220 * i) / 48000);
      },
    }),
    createMediaStreamSource: () => ({ connect: () => undefined }),
  };
  const env: WatchEnv = {
    getUserMedia: () => Promise.resolve({ getTracks: () => [] } as unknown as MediaStream),
    newContext: () => ctx as unknown as AudioContext,
    every: (fn) => {
      sim.tick = () => {
        sim.t += 50;
        fn();
      };
      return () => undefined;
    },
    now: () => sim.t,
    onGesture: () => () => undefined,
  };
  return { sim, env };
}
const ticks = (sim: { tick: () => void }, n: number) => {
  for (let i = 0; i < n; i++) sim.tick();
};
const RMS = Math.SQRT1_2; // the RMS of a sine of amplitude 1

describe("SpokenLog: what the application says", () => {
  const GRIBOU_Q = "Dis, pourquoi le courant se partage-t-il entre les deux branches ?";

  it("Gribou's question heard back is an echo while it plays and 3 s after, not later", () => {
    let t = 0;
    const log = new SpokenLog(() => t);
    const end = log.start(GRIBOU_Q);
    expect(log.speaking()).toBe(true);
    expect(log.isEcho("pourquoi le courant se partage t il entre les deux branches")).toBe(true);
    t = 2000;
    end();
    expect(log.speaking()).toBe(false);
    t = 2000 + ECHO_WINDOW_MS - 100;
    expect(log.isEcho("le courant se partage entre les deux branches")).toBe(true);
    t = 2000 + ECHO_WINDOW_MS + 500;
    expect(log.isEcho("le courant se partage entre les deux branches")).toBe(false);
  });

  it("the student's real answer is not an echo", () => {
    const log = new SpokenLog(() => 0);
    log.start(GRIBOU_Q);
    expect(log.isEcho("parce que la tension est la même aux bornes")).toBe(false);
    expect(log.isEcho("deux ampères")).toBe(false);
  });

  it("two sounds at once: speaking until both end; the tutor's sentence given aside counts", () => {
    const log = new SpokenLog(() => 0);
    const a = log.start("Attends ! Une question me trotte dans la tête…");
    const b = log.start();
    a();
    expect(log.speaking()).toBe(true);
    b();
    expect(log.speaking()).toBe(false);
    expect(log.isEcho("la loi des nœuds", "On applique la loi des nœuds.")).toBe(true);
  });
});

describe("voice watch while Gribou speaks (S13i)", () => {
  it("a signal at Gribou's level, during its phrase, does not trigger an intervention", async () => {
    const { sim, env } = fakeEnv();
    let heard = 0;
    let gribou = false;
    await startVoiceWatch(() => heard++, { env, speaking: () => gribou, tuning: DEFAULT_TUNING });
    gribou = true;
    sim.amp = (DEFAULT_TUNING.level * 1.6) / RMS; // its voice in the room, over the echo cancellation
    ticks(sim, 30);
    expect(heard).toBe(0);
    gribou = false; // the same level once it is silent: a voice
    ticks(sim, 6);
    expect(heard).toBe(1);
  });
});

describe("RoomLevel: the threshold calibrated (S13i)", () => {
  it("a quiet room: a soft voice is detected; a noisy room: its noise is ignored", async () => {
    // quiet room, noise RMS 0.002: threshold at the floor; a soft voice (RMS 0.012) heard
    const quiet = fakeEnv();
    let heard = 0;
    await startVoiceWatch(() => heard++, { env: quiet.env });
    quiet.sim.amp = 0.002 / RMS;
    ticks(quiet.sim, 25);
    quiet.sim.amp = 0.012 / RMS; // under the old fixed 0.02
    ticks(quiet.sim, 6);
    expect(heard).toBe(1);
    // noisy room, noise RMS 0.015 steady: never a voice
    const noisy = fakeEnv();
    let noise = 0;
    await startVoiceWatch(() => noise++, { env: noisy.env });
    noisy.sim.amp = 0.015 / RMS;
    ticks(noisy.sim, 80);
    expect(noise).toBe(0);
  });

  it("calibrates on the median of quiet readings only; higher while the application speaks", () => {
    const r = new RoomLevel(4);
    r.feed(0.5, true); // the application speaks: not the room
    expect(r.calibrated).toBe(false);
    [0.004, 0.2, 0.004, 0.005].forEach((v) => r.feed(v, false)); // a cough
    expect(r.calibrated).toBe(true);
    expect(r.threshold(false, DEFAULT_TUNING)).toBeCloseTo(Math.max(LEVEL_MIN, 0.005 * 3));
    expect(r.threshold(true, DEFAULT_TUNING)).toBeGreaterThan(r.threshold(false, DEFAULT_TUNING));
  });
});

import { gribouCue, gribouDelays, GRIBOU_STIR_S, markDelay } from "./gribou";
import { runVerdict, type VerdictPlan } from "./answer-flow";

describe("Gribou cuts in at the end of the tutor's sentence (S13i)", () => {
  const beat = { kind: "beat", stepId: "s3" };
  const ask = { kind: "ask", stepId: "s3" };
  const words = [{ end: 0.5 }, { end: 1.2 }, { end: 2.4 }];

  it("stirs just before the last word ends, asks as soon as it is said (not after the pause)", () => {
    expect(gribouCue(beat, ask, 1.0, words)).toBe("");
    expect(gribouCue(beat, ask, 2.4 - GRIBOU_STIR_S + 0.05, words)).toBe("stir");
    expect(gribouCue(beat, ask, 2.4, words)).toBe("ask"); // 0 ms after the end of the tutor
    expect(gribouCue(beat, ask, 2.45, words)).toBe("ask");
  });

  it("only the last sentence before the « À toi » of the same step", () => {
    expect(gribouCue(beat, { kind: "beat", stepId: "s3" }, 3, words)).toBe("");
    expect(gribouCue(beat, { kind: "ask", stepId: "s4" }, 3, words)).toBe("");
    expect(gribouCue(beat, undefined, 3, words)).toBe("");
    expect(gribouCue({ kind: "solution", stepId: "s3" }, ask, 3, words)).toBe("");
  });

  it("the delays are measured between marks", () => {
    markDelay("tutorEnd");
    markDelay("gribouStart", "tutorEnd", "tutorToGribou");
    expect(gribouDelays.tutorToGribou).toBeGreaterThanOrEqual(0);
    expect(gribouDelays.tutorToGribou).toBeLessThan(150);
  });

  it("the tutor's next phrase is made ready while Gribou reacts, before it ends", async () => {
    const order: string[] = [];
    const plan = { gribou: "juste", voiceUrl: "/v.mp3", say: null, next: "continue" } as unknown as VerdictPlan;
    await runVerdict(plan, {
      say: () => undefined,
      gribou: async () => void order.push("gribou"),
      preload: (w) => void order.push(`preload:${w.url}`),
      play: (u) => void order.push(`play:${u}`),
      wait: async () => undefined,
      alive: () => false,
      hint: () => undefined,
      go: () => undefined,
    });
    expect(order).toEqual(["preload:/v.mp3", "gribou", "play:/v.mp3"]);
  });
});

import { askNextAtStart } from "./ahead";

describe("no wait between step 1 and step 2 (S13i)", () => {
  it("step 2 is asked when step 1 starts; without R42, the others keep the 15 s rule", () => {
    expect(askNextAtStart(["s1", "s2", "s3"], "s1", false)).toBe(true);
    expect(askNextAtStart(["s1", "s2", "s3"], "s2", false)).toBe(false);
    expect(askNextAtStart([], "s1", false)).toBe(false);
  });
});

import { checkName } from "./names";

describe("the first name (S13i)", () => {
  it("refuses forbidden names and their variants; keeps real ones", () => {
    for (const bad of ["Hitler", "h1tler", "H i t l e r", "HÎTLER", "connard", "Pute", "fdp", "Marie salope", "Jean2"]) {
      expect(checkName(bad), bad).toEqual({ name: "", refused: true });
    }
    for (const good of ["Marie-Anne", "N'Golo", "Redouane", "Nazira", "Constance", "Anaïs"]) {
      expect(checkName(good), good).toEqual({ name: good, refused: false });
    }
    expect(checkName("  ")).toEqual({ name: "", refused: false });
    expect(checkName("A".repeat(31)).refused).toBe(true);
  });
});
