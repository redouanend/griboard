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

import { matchOrder } from "./orders";

describe("R32: « retourne à l'étape une » (point 4)", () => {
  it.each([
    ["Retourne à l'étape une", 1],
    ["retourne à l'étape numéro une", 1],
    ["retourne à la une", 1],
    ["reviens à la première", 1],
    ["retourne à la première étape", 1],
    ["reviens à la deux", 2],
  ])("%s → step %i", (said, step) => {
    expect(matchOrder(said)).toEqual({ ordre: "etape", etape: step });
  });
});

import { planVerdict } from "./answer-flow";

describe("R32: « je sais pas » is never « Pas tout à fait » (point 1)", () => {
  it("a hint without sound: the cached « indice », never « erreur »", () => {
    const plan = planVerdict({ type: "verdict", verdict: "faux", by: "modele", relance: "Regarde le rayon.", voice: null, sais_pas: true });
    expect(plan.say).toBe("indice");
    expect(plan.next).toBe("hint");
    expect(plan.message).toBe("Regarde le rayon.");
  });
  it("an ordinary wrong answer keeps « erreur »", () => {
    expect(planVerdict({ type: "verdict", verdict: "faux", by: "modele", relance: "", voice: null }).say).toBe("erreur");
  });
  it("its hint with sound: the hint only", () => {
    expect(planVerdict({ type: "verdict", verdict: "faux", relance: "Regarde.", voice: { url: "/api/voix/lecon/a.mp3" }, sais_pas: true }).say).toBe(null);
  });
});
