// S13j: a voice interrupts on its first words (no false-alarm wait), the delays of an
// intervention measured, Gribou's phrases preloaded, the tutor's « D'accord… » while it thinks.
import { describe, expect, it } from "vitest";
import { freshWords, SPEECH_END_MS } from "./interrupt";
import { GribouPicker, gribouDelays, markDelay } from "./gribou";
import { SITUATIONS } from "./tutors";
import { SpokenLog } from "./spoken";

describe("S13j", () => {
  it("keeps only the words after the echo", () => {
    const heard = "on divise par deux attends pourquoi";
    expect(freshWords(heard, "on divise par deux".length)).toBe("attends pourquoi");
    expect(freshWords("  bonjour   toi ")).toBe("bonjour toi");
    expect(SPEECH_END_MS).toBeLessThanOrEqual(1500); // S13x: 1.2 to 1.5 s (0.7 s cut long sentences)
  });

  it("an echo of the tutor is ignored, the student's words are not", () => {
    let t = 0;
    const log = new SpokenLog(() => t);
    const done = log.start("On divise par deux pour trouver la moyenne.");
    t = 500;
    expect(log.isEcho("on divise par deux")).toBe(true);
    expect(log.isEcho("je comprends pas")).toBe(false);
    done();
  });

  it("measures from the end of the speech without losing the mark", () => {
    markDelay("speechEnd");
    markDelay("sent", "speechEnd", "speechToText", true);
    markDelay("answer", "speechEnd", "speechToAnswer", true);
    expect(gribouDelays.speechToText).toBeGreaterThanOrEqual(0);
    expect(gribouDelays.speechToAnswer).toBeGreaterThanOrEqual(0);
    markDelay("tutorEnd");
    markDelay("gribouStart", "tutorEnd", "tutorToGribou");
    expect(gribouDelays.firstGribou).toBe(gribouDelays.tutorToGribou);
  });

  it("lists every phrase of Gribou to preload", () => {
    const keys = new GribouPicker({ entree: 2, reactions: { juste: 2, presque: 1, faux: 0, hors_sujet: 1 } }).keys();
    expect(keys).toEqual(["entree.0", "entree.1", "juste.0", "juste.1", "presque.0", "hors_sujet.0"]);
  });

  it("has the tutor's « D'accord… » situation", () => {
    expect(SITUATIONS).toContain("ecoute");
  });
});
