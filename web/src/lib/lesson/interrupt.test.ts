import { describe, expect, it } from "vitest";
import { FINISH_MAX_S, isEcho, soundsOf, stretchDistance, rms, stopPoint, TUTOR_LEVEL_FACTOR, VOICE_LEVEL, VoiceDetector } from "./interrupt";
import type { WordTiming } from "./words";

/** Words of 0.3 s each, one after the other, from 0. */
function timed(text: string, each = 0.3): WordTiming[] {
  return text.split(" ").map((word, i) => ({ word, start: i * each, end: (i + 1) * each }));
}

describe("stopPoint (S13: the tutor ends its sentence)", () => {
  const words = timed("On remplit le cône. Le volume monte, puis la hauteur monte aussi vite que le débit le permet.");

  it("stops at the end of the sentence when it ends within 2 s, and resumes at the next one", () => {
    const plan = stopPoint(words, 0.4); // in « On remplit le cône. » (ends at 1.2 s)
    expect(plan).toEqual({ kind: "fin", at: 1.2, resumeAt: 1.2, resumeNext: true });
  });

  it("else stops at the next natural pause within 2 s, and resumes at the start of the sentence", () => {
    const plan = stopPoint(words, 1.3); // « Le volume monte, » ends at 2.1 s; the sentence much later
    expect(plan.kind).toBe("pause");
    expect(plan.at).toBeCloseTo(2.1);
    expect(plan.resumeAt).toBeCloseTo(1.2);
    expect(plan.resumeNext).toBe(false);
  });

  it("else fades out now and resumes at the start of the sentence cut", () => {
    const plan = stopPoint(words, 2.2); // after the comma, the end is more than 2 s away
    expect(plan.kind).toBe("fondu");
    expect(plan.at).toBe(2.2);
    expect(plan.resumeAt).toBeCloseTo(1.2);
  });

  it("the last word of the beat counts as an end, and silence after the speech stops at once", () => {
    const short = timed("Regarde bien ce schéma");
    expect(stopPoint(short, 0.5).kind).toBe("fin");
    expect(stopPoint(short, 5)).toEqual({ kind: "silence", at: 5, resumeAt: 5, resumeNext: true });
    expect(stopPoint([], 1).kind).toBe("silence");
  });

  it("uses the limit given (word timings from the voice)", () => {
    expect(stopPoint(words, 0.4, 0.5).kind).toBe("fondu");
    expect(FINISH_MAX_S).toBe(2);
  });
});

describe("VoiceDetector (S13: local voice detection)", () => {
  const run = (levels: number[], tutor = false, stepMs = 50) => {
    const d = new VoiceDetector();
    return levels.map((l, i) => d.feed(l, i * stepMs, tutor));
  };

  it("detects a voice above the threshold for 200 ms, once (S13i: was 300 ms)", () => {
    const out = run(Array(8).fill(0.05));
    expect(out.indexOf(true)).toBe(4); // 0 → 200 ms
    expect(out.filter(Boolean)).toHaveLength(1);
  });

  it("ignores a short noise (a click, a cough under 200 ms)", () => {
    expect(run([0.2, 0.2, 0, 0, 0, 0, 0, 0.2, 0.2]).some(Boolean)).toBe(false);
  });

  it("forgives a short dip inside a word", () => {
    const out = run([0.05, 0.05, 0.05, 0.01, 0.05, 0.05, 0.05, 0.05]);
    expect(out.some(Boolean)).toBe(true);
  });

  it("asks a louder voice while the tutor speaks (its voice in the room)", () => {
    const tutorLevel = VOICE_LEVEL * 1.5; // heard over the echo cancellation
    expect(run(Array(10).fill(tutorLevel), true).some(Boolean)).toBe(false);
    expect(run(Array(10).fill(VOICE_LEVEL * TUTOR_LEVEL_FACTOR * 1.2), true).some(Boolean)).toBe(true);
  });

  it("computes the RMS of a frame", () => {
    expect(rms([0.5, -0.5, 0.5, -0.5])).toBeCloseTo(0.5);
    expect(rms([])).toBe(0);
  });
});

describe("isEcho (S13: the tutor's own voice heard)", () => {
  const said = "Le volume du cône vaut un tiers de pi r carré h.";
  it("a transcript that repeats the tutor's sentence is an echo", () => {
    expect(isEcho("le volume du cône", said)).toBe(true);
    expect(isEcho("Volume du cône vaut un tiers", said)).toBe(true);
  });
  it("what the student says is not", () => {
    expect(isEcho("pourquoi un tiers ?", said)).toBe(false);
    expect(isEcho("je comprends pas le volume", said)).toBe(false);
    expect(isEcho("", said)).toBe(false);
  });
});

describe("isEcho S13r: the tutor misheard (sounds alike)", () => {
  const said = "Aujourd'hui, on voit l'effet Doppler.";
  it("takes the misheard tutor for an echo", () => {
    for (const h of ["on voit les fêtes", "on voit les fêtes de pleins", "aujourd'hui on voit les fêtes de plaire", "on voit l'effet doppler"]) {
      expect(isEcho(h, said), h).toBe(true);
    }
    expect(isEcho("le volume du cone vos un tiers", "Le volume du cône vaut un tiers de la base fois la hauteur.")).toBe(true);
  });
  it("never takes the student for an echo", () => {
    const cone = "Le volume du cône vaut un tiers de la base fois la hauteur.";
    for (const h of ["pourquoi un tiers ?", "je comprends pas le volume", "tu m'entends ?", "c'est quoi l'effet doppler", "attends je comprends pas pourquoi la base"]) {
      expect(isEcho(h, cone), h).toBe(false);
    }
    for (const h of ["tu m'entends ?", "c'est quoi une onde", "pourquoi le son change", "attends répète"]) {
      expect(isEcho(h, said), h).toBe(false);
    }
  });
  it("gives the same sound to « l'effet » and « les fêtes »", () => {
    expect(stretchDistance(soundsOf("l'effet").join(""), soundsOf("les fêtes").join(""))).toBeLessThanOrEqual(2);
  });
});
