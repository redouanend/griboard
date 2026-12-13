// R34 (essai du 13/12, point 5): a step's voice that does not come never holds the board.
import { describe, expect, it, vi } from "vitest";

import { lateVoice, orLate, stepSig, STEP_VOICE_WAIT_MS, type StepVoice } from "./voice";

const beat = (url: string) => ({ url, duration: 1, words: null });

describe("R34: a late voice", () => {
  it("keeps the sound of the beats already said (same text), the others without sound", () => {
    const partial = { id: "s8", beats: [{ say: "Avant de calculer :" }, { say: "on fait quoi ?" }] };
    const old: StepVoice = { sig: stepSig(partial), beats: [beat("a"), beat("b")], solution: [] };
    const whole = {
      id: "s8",
      beats: [{ say: "Avant de calculer :" }, { say: "on fait quoi, d'après toi ?" }, { say: "Choisis." }],
      question: { solution: [{ say: "La vitesse moyenne." }] },
    };
    const v = lateVoice(whole, stepSig(whole), old) as StepVoice;
    expect(v.sig).toBe(stepSig(whole));
    expect(v.beats).toEqual([beat("a"), null, null]);
    expect(v.solution).toEqual([null]);
  });

  it("is none when nothing can be kept", () => {
    const step = { id: "s8", beats: [{ say: "Autre chose." }] };
    expect(lateVoice(step, stepSig(step), undefined)).toBe("none");
    expect(lateVoice(step, stepSig(step), "none")).toBe("none");
    const old: StepVoice = { sig: stepSig({ id: "s8", beats: [{ say: "Avant." }] }), beats: [beat("a")], solution: [] };
    expect(lateVoice(step, stepSig(step), old)).toBe("none");
  });

  it("waits STEP_VOICE_WAIT_MS at most, the fetch going on", async () => {
    vi.useFakeTimers();
    const never = new Promise<string>(() => undefined);
    const got = orLate(never, STEP_VOICE_WAIT_MS);
    vi.advanceTimersByTime(STEP_VOICE_WAIT_MS);
    await expect(got).resolves.toBe("late");
    const soon = orLate(Promise.resolve("voix"), STEP_VOICE_WAIT_MS);
    await expect(soon).resolves.toBe("voix");
    vi.useRealTimers();
    expect(STEP_VOICE_WAIT_MS).toBeLessThan(45_000); // well before the stop card
  });
});
