import { describe, expect, it } from "vitest";
import { replay, replayText, type MicRecording } from "./micReplay";

const TUTOR = "Le filtre fait trois sur trois : il glisse sur l'image, et le cône s'élargit vers le haut.";

function recording(): MicRecording {
  const levels: MicRecording["levels"] = [];
  // 3 s of quiet, the tutor speaks from 3 s to 9 s (its echo: 0.012), the student from 6 s to 7.5 s
  for (let t = 0; t < 12_000; t += 50) {
    const tutor = t >= 3000 && t < 9000 ? 1 : 0;
    const student = t >= 6000 && t < 7500;
    levels.push([t, student ? 0.08 : tutor ? 0.012 : 0.002, 0, tutor]);
  }
  return {
    version: 1, startedAt: "2026-12-07T19:00:00.000Z", durationMs: 12_000, mime: "audio/webm", audio: "",
    levels,
    said: [{ t: 3000, end: 9000, text: TUTOR }],
    heard: [
      // the tutor heard back, a word misheard
      { t: 3600, rec: 1, text: "le filtre" },
      { t: 3900, rec: 1, text: "le filtre fait trois sur" },
      { t: 4200, rec: 1, text: "le filtre fait trois sur trois" },
      // the student, reusing a word of the tutor
      { t: 6200, rec: 2, text: "attends" },
      { t: 6500, rec: 2, text: "attends pourquoi" },
      { t: 6800, rec: 2, text: "attends pourquoi le cône" },
      // two words only, over the tutor's voice: never thrown away
      { t: 8000, rec: 3, text: "pourquoi ça" },
    ],
    events: [{ t: 6810, what: "cut", detail: "attends pourquoi le" }],
  };
}

describe("S13y: a tuning recording replayed in the detector and the echo filter", () => {
  it("the tutor's echo is put aside, the student's question cuts, a short sentence cuts at its end", () => {
    const r = replay(recording());
    expect(r.echoes).toBeGreaterThan(0);
    expect(r.lines.filter((l) => l.kind === "coupe").map((l) => l.text)).toEqual(["attends pourquoi le cône"]);
    expect(r.lines.filter((l) => l.kind === "coupe (fin de parole)").map((l) => l.text)).toEqual(["pourquoi ça"]);
    expect(r.cuts).toBe(2);
    expect(r.recordedCuts).toBe(1);
  });

  it("the levels: the student's voice is detected over the tutor's (the words then decide)", () => {
    const r = replay(recording());
    const voices = r.lines.filter((l) => l.kind === "voix");
    expect(voices.length).toBeGreaterThan(0);
    expect(voices.some((l) => l.t >= 6000 && l.t < 7600)).toBe(true);
    expect(voices.every((l) => l.t >= 3000)).toBe(true); // never in the quiet
    expect(r.peakTutor).toBeCloseTo(0.08);
    expect(r.noise).toBeCloseTo(0.002);
  });

  it("prints one line per decision", () => {
    const text = replayText(recording());
    expect(text).toContain("coupe");
    expect(text).toContain("Bruit de fond");
  });
});
