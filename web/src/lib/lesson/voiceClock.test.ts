// S11e: the two defects heard in a lesson « au fil » (beginnings cut, a phrase said again at the
// end), reproduced with a fake <audio> element whose file comes late, then fixed by VoiceClock.
import { describe, expect, it, beforeEach } from "vitest";
import { floor } from "./floor";

import type { Segment } from "@/lib/board/timing";

import { audioCommand, drifted } from "./voice";
import { VOICE_WAIT_MS, VoiceClock, type AudioEl } from "./voiceClock";

const BIN = 0.01; // the heard sound is counted by 10 ms

/** A fake <audio>: its file comes `loadMs` after `src` is set; it lasts `real[url]` seconds;
 * `currentTime` set before the metadata came is ignored (as a browser may do). */
class FakeAudio implements AudioEl {
  preload = "";
  playbackRate = 1;
  paused = true;
  ended = false;
  readyState = 0;
  private time = 0;
  private url = "";
  private loadAt = 0;
  private fns = new Map<string, Set<() => void>>();
  heard = new Map<string, number[]>(); // url -> times each 10 ms bin was heard
  plays = 0;

  constructor(private sim: Sim) {}

  get src() {
    return this.url;
  }
  set src(u: string) {
    this.url = u;
    this.readyState = 0;
    this.time = 0;
    this.ended = false;
    this.loadAt = this.sim.now + (this.sim.loadMs[u] ?? this.sim.load);
  }
  get currentTime() {
    return this.time;
  }
  set currentTime(v: number) {
    if (this.readyState < 1) return;
    this.time = Math.min(v, this.duration);
    this.ended = this.time >= this.duration;
  }
  get duration() {
    return this.sim.real[this.url] ?? 0;
  }
  play() {
    if (!this.url) return Promise.reject(new Error("no src"));
    if (this.ended) {
      this.time = 0;
      this.ended = false;
    }
    const was = this.paused;
    this.paused = false;
    if (was && this.readyState >= 1) this.emit("playing");
    return Promise.resolve();
  }
  pause() {
    this.paused = true;
  }
  addEventListener(type: string, fn: () => void) {
    if (!this.fns.has(type)) this.fns.set(type, new Set());
    this.fns.get(type)!.add(fn);
  }
  removeEventListener(type: string, fn: () => void) {
    this.fns.get(type)?.delete(fn);
  }
  private emit(type: string) {
    this.fns.get(type)?.forEach((f) => f());
  }
  tick(dt: number) {
    if (this.url && this.readyState === 0 && this.sim.now >= this.loadAt) {
      this.readyState = 4;
      this.emit("loadedmetadata");
      if (!this.paused) this.emit("playing");
      return;
    }
    if (this.readyState < 1 || this.paused || this.ended) return;
    const from = this.time;
    this.time = Math.min(this.duration, this.time + dt * this.playbackRate);
    const bins = this.heard.get(this.url) ?? new Array(Math.ceil(this.duration / BIN)).fill(0);
    for (let k = Math.round(from / BIN); k < Math.round(this.time / BIN); k++) bins[k]++;
    this.heard.set(this.url, bins);
    if (this.time >= this.duration) {
      this.ended = true;
      this.paused = true;
      this.emit("ended");
    }
  }
}

interface Sim {
  now: number; // ms
  load: number; // ms before a file comes
  loadMs: Record<string, number>;
  real: Record<string, number>; // real duration of each audio
  els: FakeAudio[];
}

type Beat = { url: string; duration: number };
const PAUSE = 0.3;
const FRAME = 1000 / 60;

/** Plays `beats` (dur = announced audio + pause) at 60 frames a second, the time of each beat
 * given by `follow` (the player's clock and the sound). Returns what was heard. */
function run(sim: Sim, beats: Beat[], follow: (b: Beat, seg: number, t: number, dt: number) => number, maxS = 30) {
  let seg = 0;
  let t = 0;
  while (seg < beats.length && sim.now < maxS * 1000) {
    sim.now += FRAME;
    const dt = FRAME / 1000;
    for (const a of sim.els) a.tick(dt);
    t = follow(beats[seg], seg, t, dt);
    const dur = beats[seg].duration + PAUSE;
    if (t >= dur) {
      t -= dur;
      seg++;
    }
  }
  // the lesson is over: the sound goes on a while if nothing stops it
  for (let k = 0; k < 120; k++) {
    sim.now += FRAME;
    for (const a of sim.els) a.tick(FRAME / 1000);
    if (seg >= beats.length) follow(beats[beats.length - 1], beats.length - 1, 1e9, FRAME / 1000);
  }
  const heard = (url: string) => {
    const bins = sim.els.map((a) => a.heard.get(url) ?? []);
    const n = Math.max(...bins.map((b) => b.length));
    return Array.from({ length: n }, (_, k) => bins.reduce((s, b) => s + (b[k] ?? 0), 0));
  };
  return {
    end: sim.now,
    skipped: (url: string) => heard(url).filter((c) => c === 0).length * BIN, // seconds never heard
    repeated: (url: string) => heard(url).filter((c) => c > 1).length * BIN, // seconds heard twice
    firstMissing: (url: string) => heard(url).findIndex((c) => c > 0) * BIN, // start cut
  };
}

/** The S11c logic (useVoiceAudio before S11e): the player's clock moves on from the start of the
 * beat; the audio is put back on it when it drifts, and played again when it is paused. */
function legacy(sim: Sim) {
  const a = new FakeAudio(sim);
  sim.els.push(a);
  return (b: Beat, _seg: number, t: number, dt: number) => {
    const next = t + dt;
    const seg = { audio: b } as Pick<Segment, "audio">;
    const cmd = audioCommand(seg, next, next < 1e8);
    if (cmd.do !== "play") {
      if (!a.paused) a.pause();
      return next;
    }
    if (a.src !== cmd.url) {
      a.src = cmd.url;
      a.currentTime = next;
    } else if (drifted(a.currentTime, next)) a.currentTime = next;
    if (a.paused) void a.play();
    return next;
  };
}

function fixed(sim: Sim, preload = true) {
  const clock = new VoiceClock(() => {
    const a = new FakeAudio(sim);
    sim.els.push(a);
    return a;
  });
  clock.setOn(true);
  return {
    clock,
    follow: (b: Beat, seg: number, t: number, dt: number, beats?: Beat[]) => {
      if (t >= 1e8) {
        clock.step(null, 0, dt, sim.now);
        return t;
      }
      if (preload && beats) clock.preload(beats[seg + 1]?.url ?? null);
      return clock.step({ pass: `${seg}`, ...b }, t, dt, sim.now);
    },
  };
}

const sim = (o: Partial<Sim> = {}): Sim => ({ now: 0, load: 500, loadMs: {}, real: {}, els: [], ...o });

beforeEach(() => floor.reset()); // S13r: one floor for the page, shared by the tests

describe("S11c (before the fix): the defects heard", () => {
  it("a file that comes 500 ms late has its beginning cut", () => {
    const s = sim({ real: { a: 3 } });
    const r = run(s, [{ url: "a", duration: 3 }], legacy(s));
    expect(r.firstMissing("a")).toBeGreaterThan(0.25); // the drift correction jumped over it
  });

  it("an audio a little longer than announced, late, is said again or cut", () => {
    const s = sim({ real: { a: 2.15, b: 2.15 } });
    const beats = [{ url: "a", duration: 2 }, { url: "b", duration: 2 }];
    const r = run(s, beats, legacy(s));
    expect(r.repeated("b") + r.skipped("b")).toBeGreaterThan(0.2);
  });
});

describe("VoiceClock: the sound leads the time", () => {
  it("a file 500 ms late: the beat waits for it, nothing is cut", () => {
    const s = sim({ real: { a: 3 } });
    const { follow } = fixed(s);
    const r = run(s, [{ url: "a", duration: 3 }], follow);
    expect(r.firstMissing("a")).toBe(0);
    expect(r.skipped("a")).toBeLessThan(0.03);
    expect(r.repeated("a")).toBe(0);
  });

  it("audios longer than announced, at the end of the lesson: each said once, whole", () => {
    const s = sim({ real: { a: 2.15, b: 2.15, c: 2.15 } });
    const beats = [{ url: "a", duration: 2 }, { url: "b", duration: 2 }, { url: "c", duration: 2 }];
    const { follow } = fixed(s);
    const r = run(s, beats, (b, seg, t, dt) => follow(b, seg, t, dt, beats));
    for (const u of ["a", "b", "c"]) {
      expect(r.repeated(u)).toBe(0);
      expect(r.skipped(u)).toBeLessThan(0.03);
    }
  });

  it("the time does not move while the audio is not there, then follows it", () => {
    const s = sim({ real: { a: 3 } });
    const { clock } = fixed(s);
    const beat = { pass: "0", url: "a", duration: 3 };
    let t = 0;
    for (let k = 0; k < 20; k++) {
      s.now += FRAME;
      s.els.forEach((a) => a.tick(FRAME / 1000));
      t = clock.step(beat, t, FRAME / 1000, s.now);
    }
    expect(t).toBe(0);
    expect(clock.waiting).toBe(true);
    for (let k = 0; k < 60; k++) {
      s.now += FRAME;
      s.els.forEach((a) => a.tick(FRAME / 1000));
      t = clock.step(beat, t, FRAME / 1000, s.now);
    }
    expect(clock.waiting).toBe(false);
    expect(t).toBeCloseTo(s.els[0].currentTime, 5);
  });

  it("an audio that does not come in time: the beat goes on silent, its own duration", () => {
    const s = sim({ real: { a: 3 }, load: 60_000 });
    const { clock } = fixed(s);
    const beat = { pass: "0", url: "a", duration: 3 };
    let t = 0;
    while (s.now < VOICE_WAIT_MS + 1000) {
      s.now += FRAME;
      t = clock.step(beat, t, FRAME / 1000, s.now);
    }
    expect(t).toBeGreaterThan(0.9);
    expect(t).toBeLessThan(1.1);
    expect(clock.waiting).toBe(false);
  });

  it("the next beat's audio is loaded beforehand: it starts without delay", () => {
    const s = sim({ real: { a: 1, b: 1 } });
    const beats = [{ url: "a", duration: 1 }, { url: "b", duration: 1 }];
    const { follow } = fixed(s);
    let waitB = 0;
    run(s, beats, (b, seg, t, dt) => {
      const nt = follow(b, seg, t, dt, beats);
      if (seg === 1 && t < 1e8 && nt === t) waitB += dt;
      return nt;
    });
    expect(waitB).toBeLessThan(0.05);
  });

  it("an ended audio is said again only after a jump back (a new pass)", () => {
    const s = sim({ real: { a: 1 }, load: 0 });
    const { clock } = fixed(s);
    let t = 0;
    const go = (pass: string, frames: number) => {
      for (let k = 0; k < frames; k++) {
        s.now += FRAME;
        s.els.forEach((a) => a.tick(FRAME / 1000));
        t = clock.step({ pass, url: "a", duration: 1 }, t, FRAME / 1000, s.now);
      }
    };
    go("0", 90); // said, then the pause after it
    const once = s.els[0].heard.get("a")!.slice();
    expect(once.every((c) => c <= 1)).toBe(true);
    t = 0.2; // the clock put back a little (no jump): not said again
    go("0", 30);
    expect(s.els[0].heard.get("a")).toEqual(once);
    t = 0; // « previous beat »: a new pass
    go("0b", 90);
    expect(Math.max(...s.els[0].heard.get("a")!)).toBe(2);
  });

  it("a jump into the middle of a beat whose file is not loaded starts there once it came", () => {
    const s = sim({ real: { a: 4 } });
    const { clock } = fixed(s);
    let t = 2;
    for (let k = 0; k < 60; k++) {
      s.now += FRAME;
      s.els.forEach((a) => a.tick(FRAME / 1000));
      t = clock.step({ pass: "j", url: "a", duration: 4 }, t, FRAME / 1000, s.now);
    }
    expect(t).toBeGreaterThan(2);
    expect(s.els[0].heard.get("a")!.findIndex((c) => c > 0) * BIN).toBeCloseTo(2, 1);
  });

  it("a pause of the lesson pauses the sound; going on does not say it again", () => {
    const s = sim({ real: { a: 2 }, load: 0 });
    const { clock } = fixed(s);
    let t = 0;
    const beat = { pass: "0", url: "a", duration: 2 };
    const frames = (n: number, on: boolean) => {
      for (let k = 0; k < n; k++) {
        s.now += FRAME;
        s.els.forEach((a) => a.tick(FRAME / 1000));
        if (on) t = clock.step(beat, t, FRAME / 1000, s.now);
      }
    };
    frames(30, true);
    clock.setOn(false);
    frames(60, false);
    expect(s.els[0].paused).toBe(true);
    clock.setOn(true);
    frames(150, true);
    expect(s.els[0].heard.get("a")!.every((c) => c === 1)).toBe(true);
  });
});

describe("S13: the tutor's volume", () => {
  it("is halved while the student speaks, back to full after, and applies to the next audio", () => {
    const s = sim();
    const { clock, follow } = fixed(s);
    clock.setVolume(0.5);
    follow({ url: "/a.mp3", duration: 2 }, 0, 0, 0.016);
    expect(s.els.every((a) => (a as AudioEl).volume === 0.5)).toBe(true);
    clock.setVolume(1);
    expect(s.els.every((a) => (a as AudioEl).volume === 1)).toBe(true);
  });

  it("fades out then pauses (a sentence cut)", async () => {
    const s = sim();
    const { clock, follow } = fixed(s);
    follow({ url: "/a.mp3", duration: 2 }, 0, 0, 0.016);
    clock.fadeOut(30);
    await new Promise((r) => setTimeout(r, 80));
    const a = s.els[0] as AudioEl;
    expect(a.volume).toBe(0);
    expect(a.paused).toBe(true);
    clock.setVolume(1);
    expect(a.volume).toBe(1);
  });
});
