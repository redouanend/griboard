// R32 (trial of 12/12, 5 h 55): a voice paused from outside (by the browser) never holds the floor
// for ever: before, every beat of the steps then went on without sound (and a beat being said
// froze: the lesson seemed paused by itself).
import { afterEach, describe, expect, it, vi } from "vitest";

import { floor, playing, START_GRACE_MS, VoiceFloor } from "./floor";
import { Speaker } from "./gribou";

class FakeAudio {
  src = "";
  paused = true;
  ended = false;
  currentTime = 0;
  onended: (() => void) | null = null;
  onerror: (() => void) | null = null;
  onplaying: (() => void) | null = null;
  onpause: (() => void) | null = null;
  play() {
    this.paused = false;
    return Promise.resolve();
  }
  pause() {
    this.paused = true;
    queueMicrotask(() => this.onpause?.());
  }
}

afterEach(() => floor.reset());

describe("R32: the floor", () => {
  it("lets go a holder whose voice is paused or ended unseen", () => {
    const f = new VoiceFloor();
    const audio = { paused: false, ended: false };
    let t = 0;
    const stop = vi.fn();
    f.claim({ stop, live: playing(audio, 0, () => t) });
    expect(f.busy()).toBe(true);
    audio.paused = true; // paused by the browser: its end never seen
    expect(f.busy()).toBe(true); // still starting (loading) for a while
    t = START_GRACE_MS + 1;
    expect(f.busy()).toBe(false);
    expect(stop).toHaveBeenCalledTimes(1); // its promise resolves
    expect(f.dropped).toBe(1);
  });

  it("keeps a voice that plays, and one without `live` (the step's voice)", () => {
    const f = new VoiceFloor();
    const audio = { paused: false, ended: false };
    f.claim({ stop: () => undefined, live: playing(audio, 0, () => 1e9) });
    expect(f.busy()).toBe(true);
    const g = new VoiceFloor();
    g.claim({ stop: () => undefined });
    expect(g.busy()).toBe(true);
  });
});

describe("R32: Gribou's phrase paused from outside", () => {
  it("ends (not a cut) and gives the floor back", async () => {
    const a = new FakeAudio();
    const sp = new Speaker(a as unknown as HTMLAudioElement);
    const said = sp.play("x.mp3");
    expect(floor.busy()).toBe(true);
    a.pause(); // the browser pauses it
    await expect(said).resolves.toBe(false);
    expect(sp.cut).toBe(false);
    expect(floor.busy()).toBe(false);
  });
});
