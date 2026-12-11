import { describe, expect, it } from "vitest";
import { pauseCardShown, type PauseState } from "./pause";

const base: PauseState = {
  cahier: true, started: true, paused: true, follow: true, barOpen: false, panel: false, waiting: false,
  stopped: false, fullNotebook: false, touring: false, hand: "", asking: false, pending: "",
};

describe("R6 (point 48): the « Petite pause » card", () => {
  it("shows for a pause of the student's own", () => {
    expect(pauseCardShown(base)).toBe(true);
  });
  it("never shows while the question box opens, is open or the student speaks", () => {
    expect(pauseCardShown({ ...base, hand: "waiting" })).toBe(false); // the tutor fades out, the box comes
    expect(pauseCardShown({ ...base, hand: "open" })).toBe(false);
    expect(pauseCardShown({ ...base, barOpen: true })).toBe(false);
    expect(pauseCardShown({ ...base, asking: true })).toBe(false);
    expect(pauseCardShown({ ...base, pending: "attends je" })).toBe(false); // words said, not sent yet
  });
});

import { scaleAsked } from "./confidence";

describe("R6 (point 51): « Où en es-tu ? » in the step-by-step mode only", () => {
  it("is asked step by step, with a tutor behind", () => {
    expect(scaleAsked({ stepMode: true, canAnswer: true, mode: "interactif" })).toBe(true);
  });
  it("is never asked in the other modes", () => {
    // A1: « Je participe » took it over (asked there without the step-by-step setting)
    expect(scaleAsked({ stepMode: false, canAnswer: true, mode: "interactif" })).toBe(true);
    expect(scaleAsked({ stepMode: false, canAnswer: true, mode: "expose" })).toBe(false);
    expect(scaleAsked({ stepMode: true, canAnswer: true, mode: "expose" })).toBe(false);
    expect(scaleAsked({ stepMode: true, canAnswer: false })).toBe(false); // an example: nobody answers
  });
});

import { DEFAULT_SETTINGS, sanitizeSettings } from "./settings";

describe("R6 (point 52): a lesson starts at 1× unless the student chose a speed", () => {
  it("drops a speed kept without the student's choice (« ralentir » said aloud, before R6)", () => {
    expect(sanitizeSettings({ speed: 0.75 }).speed).toBe(1);
    expect(DEFAULT_SETTINGS.speed).toBe(1);
  });
  it("keeps the speed the student chose", () => {
    const s = sanitizeSettings({ speed: 1.25, speedChosen: true });
    expect(s.speed).toBe(1.25);
    expect(s.speedChosen).toBe(true);
  });
});
