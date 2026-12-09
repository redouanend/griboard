// SN4: the end of the student's speech, adaptive, on simulated recordings.
import { describe, expect, it } from "vitest";
import { DEFAULT_END_TUNING, END_TUNING_KEY, endTuningOf, parseEndTuning, readEndTuning, speechEnd } from "./endpoint";
import { SPEECH_END_LONG_MS, SPEECH_END_MS, speechEndMs } from "./interrupt";
import { replay, replayEnds, replayText, type MicRecording } from "./micReplay";

const OVER = [
  "oui", "non", "d'accord", "c'est bon", "j'ai compris", "douze", "42 mètres", "ça fait trois virgule cinq", "la B", "la deuxième",
  "explique autrement", "je suis perdu", "je saurais le refaire", "pourquoi le filtre fait trois sur trois",
  "comment on trouve le rayon du cône", "est-ce que la hauteur monte moins vite ?", "tu peux répéter la dernière phrase",
];
const OPEN = [
  "j'ai pas compris pourquoi", "le rayon c'est euh", "et donc", "parce que", "en fait je", "c'est-à-dire", "bah", "du coup",
  "est-ce que", "c'est quoi le", "pourquoi", "attends", "je voulais dire que", "le débit est de trois mètres cubes et", "la haut-",
];

describe("speech end (SN4)", () => {
  it("is short when the sentence is clearly over, in a final result only", () => {
    for (const t of OVER) {
      expect(speechEnd(t, { final: true }), t).toEqual({ ms: DEFAULT_END_TUNING.doneMs, why: "finie" });
      expect(speechEnd(t, { final: false }).ms, t).toBe(SPEECH_END_MS); // provisional: never « over »
    }
    expect(DEFAULT_END_TUNING.doneMs).toBeGreaterThanOrEqual(200);
    expect(DEFAULT_END_TUNING.doneMs).toBeLessThanOrEqual(500); // DECISIONS 07/12: 200 to 500 ms
  });
  it("never makes a sentence clearly over wait longer than before", () => {
    for (const t of OVER) for (const final of [true, false]) expect(speechEnd(t, { final }).ms, t).toBeLessThanOrEqual(speechEndMs(t));
    // nor any sentence the old rule ended at the base delay, unless it visibly goes on
    for (const t of ["le rayon vaut douze", "je pense que ça diminue", "la hauteur monte moins vite"]) {
      expect(speechEnd(t, { final: true }).ms, t).toBeLessThanOrEqual(SPEECH_END_MS);
    }
  });
  it("waits longer when the sentence goes on (linking word, hesitation, question just opened)", () => {
    for (const t of OPEN) for (const final of [true, false]) expect(speechEnd(t, { final }), t).toEqual({ ms: SPEECH_END_LONG_MS, why: "ouverte" });
  });
  it("an answer awaited never waits longer than the base, and « je sais pas » is whole (S13zd)", () => {
    expect(speechEnd("je sais pas", { final: true, answer: true })).toEqual({ ms: 500, why: "finie" });
    expect(speechEnd("je sais pas", { final: false, answer: true }).ms).toBe(SPEECH_END_MS);
    expect(speechEnd("je pense que", { final: true, answer: true }).ms).toBe(SPEECH_END_MS);
    expect(speechEnd("douze", { final: true, answer: true }).ms).toBe(500);
  });
  it("has tunable delays, bounded and ordered; an invalid value keeps its default", () => {
    expect(endTuningOf({ doneMs: 300, baseMs: 1500, openMs: 2600 })).toEqual({ doneMs: 300, baseMs: 1500, openMs: 2600 });
    expect(endTuningOf({ doneMs: 5, baseMs: "vite", openMs: 99_999 })).toEqual(DEFAULT_END_TUNING);
    expect(endTuningOf(null)).toEqual(DEFAULT_END_TUNING);
    expect(endTuningOf({ doneMs: 1200, baseMs: 800, openMs: 1000 })).toEqual({ doneMs: 800, baseMs: 800, openMs: 1000 });
    expect(parseEndTuning("400,1200,2400")).toEqual({ doneMs: 400, baseMs: 1200, openMs: 2400 });
    expect(parseEndTuning("400")).toEqual({ ...DEFAULT_END_TUNING, doneMs: 400 });
    expect(parseEndTuning("")).toEqual(DEFAULT_END_TUNING);
    const store = { getItem: (k: string) => (k === END_TUNING_KEY ? '{"doneMs":350}' : null) };
    expect(readEndTuning(store).doneMs).toBe(350);
    expect(readEndTuning({ getItem: () => "{pas du json" })).toEqual(DEFAULT_END_TUNING);
    expect(speechEnd("oui", { final: true, tuning: endTuningOf({ doneMs: 300 }) }).ms).toBe(300);
  });
});

function recording(heard: MicRecording["heard"]): MicRecording {
  return { version: 1, startedAt: "2026-12-09T10:00:00.000Z", durationMs: 20_000, mime: "audio/webm", audio: "", levels: [], said: [], heard, events: [] };
}

describe("replay of the end of speech (SN4, npm run micro:rejeu)", () => {
  // 1: a whole question; 2: a sentence with a 1.6 s pause after « parce que »; 3: a hesitation
  // then a 1.7 s pause; 4: « oui »
  const rec = recording([
    { t: 1000, rec: 1, text: "pourquoi" },
    { t: 1400, rec: 1, text: "pourquoi le cône" },
    { t: 1900, rec: 1, text: "pourquoi le cône s'élargit vers le haut" },
    { t: 6000, rec: 2, text: "j'ai compris parce que" },
    { t: 7600, rec: 2, text: "j'ai compris parce que le débit reste le même" },
    { t: 11_000, rec: 3, text: "le rayon c'est euh" },
    { t: 12_700, rec: 3, text: "le rayon c'est euh la moitié du diamètre" },
    { t: 15_000, rec: 4, text: "oui" },
  ]);
  it("ends a sentence clearly over sooner, and cuts no sentence at a pause", () => {
    const r = replay(rec);
    expect(r.ends).toBe(4);
    expect(r.early).toBe(0); // the pauses after « parce que » and « euh » are waited for
    expect(r.endMs).toBeLessThan(r.endMsBefore);
    expect(r.endMs).toBe(Math.round((500 + 1300 + 1300 + 500) / 4));
    expect(r.endMsBefore).toBe(1300);
    const ends = r.lines.filter((l) => l.kind === "fin de parole");
    expect(ends.map((l) => l.text.match(/attente (\d+) ms \((\w+)\)/)?.slice(1, 3))).toEqual([["500", "finie"], ["1300", "neutre"], ["1300", "neutre"], ["500", "finie"]]);
  });
  it("shows what other delays would do (tunable, replayable)", () => {
    const tight = endTuningOf({ doneMs: 300, baseMs: 1000, openMs: 1500 });
    const r = replay(rec, tight);
    expect(r.early).toBe(2); // 1.6 s and 1.7 s pauses > 1.5 s: both sentences would be cut
    expect(r.lines.filter((l) => l.kind === "fin trop tôt")).toHaveLength(2);
    const text = replayText(rec, tight);
    expect(text).toContain("Fin de parole (attentes 300 / 1000 / 1500 ms");
    expect(text).toContain("phrases coupées à une pause : 2");
    expect(replayText(rec)).toContain("phrases coupées à une pause : 0 (avant SN4 : 0)");
  });
  it("a pause longer than the wait on a provisional result is reported", () => {
    const e = replayEnds([{ t: 0, text: "le rayon vaut" }, { t: 1500, text: "le rayon vaut douze" }]);
    expect(e.early).toBe(1);
    expect(e.earlyBefore).toBe(1); // as before SN4: nothing says the sentence goes on
    expect(e.end).toBe(1300);
  });
});
