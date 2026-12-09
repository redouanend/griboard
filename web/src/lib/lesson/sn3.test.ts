// SN3: voice and writing one after the other, the pace of each tutor.
import { describe, expect, it } from "vitest";

import { MUTE_MAX, WRITE_CPS, type Action, type Segment } from "@/lib/board/timing";

import { PAUSES, readRhythm, RHYTHM, staggerOf, STAGGER_WRITE_MAX, tutorPause, VOICE_PAUSE, withVoice, type Pauses, type Rhythm, type VoiceMap } from "./voice";

const write = (text: string): Action => ({ do: "draw", el: { type: "text", id: "t", text } }) as Action;
const box: Action = { do: "box", id: "t" } as Action;
const seg = (index: number, say: string, acts: Action[] = [], over: Partial<Segment> = {}): Segment => ({
  step: 0, stepId: "e1", kind: "beat", index, say, dur: 3, acts: acts.map((act) => ({ act, t0: 0, t1: 1 })), ...over,
});
const voices = (durations: number[]): VoiceMap =>
  new Map([["e1", { sig: "", beats: durations.map((duration, i) => ({ url: `/b${i}.mp3`, duration, words: [{ word: "mot", start: 0.1, end: 0.4 }] })), solution: [] }]]);
const play = (lesson: Segment[], durations: number[], rhythm?: Rhythm) =>
  withVoice(lesson, voices(durations), VOICE_PAUSE, 1.2, rhythm ? { ...PAUSES, rhythm } : PAUSES);
const SHORT = "x = 3"; // 5 characters: about 0.36 s for the hand

describe("voice and writing one after the other (SN3)", () => {
  it("chooses from the length of the sentence and of the text", () => {
    expect(staggerOf(2, 0.5, [write(SHORT)])).toBe("speak-first");
    expect(staggerOf(5, 0.5, [write(SHORT)])).toBe("write-first");
    expect(staggerOf(3, 0.5, [write(SHORT)])).toBe("together");
    expect(staggerOf(5, STAGGER_WRITE_MAX + 0.1, [write(SHORT)])).toBe("together"); // a long text
    expect(staggerOf(5, 0.5, [write(SHORT), box])).toBe("together"); // not only writing
    expect(staggerOf(5, 0, [])).toBe("together");
  });

  it("writes first in silence, then the voice starts, the words follow", () => {
    const [s] = play([seg(0, "Une longue phrase qui commente.", [write(SHORT)]), seg(1, "Suite.")], [5, 1]);
    const lead = s.audio!.at!;
    expect(lead).toBeGreaterThan(0.3);
    expect(lead).toBeLessThanOrEqual(MUTE_MAX);
    expect(s.acts[0].t1).toBeLessThanOrEqual(lead);
    expect(s.words![0].start).toBeCloseTo(0.1 + lead);
    expect(s.dur).toBeCloseTo(lead + 5 + VOICE_PAUSE);
  });

  it("speaks first, then writes in silence, never more than 1.5 s", () => {
    for (const text of [SHORT, "a".repeat(Math.floor(WRITE_CPS * STAGGER_WRITE_MAX))]) {
      const [s] = play([seg(0, "On obtient.", [write(text)]), seg(1, "Suite.")], [2, 1]);
      expect(s.audio!.at).toBeUndefined();
      expect(s.acts[0].t0).toBeGreaterThanOrEqual(2);
      expect(s.acts[0].t1 - 2).toBeLessThanOrEqual(MUTE_MAX + 1e-9);
      expect(s.dur).toBeGreaterThanOrEqual(s.acts[0].t1);
    }
  });

  it("leaves the other beats as before", () => {
    const lesson = [seg(0, "Phrase moyenne.", [write(SHORT)]), seg(1, "Rien à écrire."), seg(2, "Un très long texte.", [write("a".repeat(200))]), seg(3, "Fin.")];
    const out = play(lesson, [3, 5, 2, 1]);
    expect(out[0].dur).toBeCloseTo(3 + VOICE_PAUSE);
    expect(out[0].acts[0].t1).toBeCloseTo((3 + VOICE_PAUSE) * 0.85);
    expect(out[1].dur).toBeCloseTo(5 + VOICE_PAUSE);
    expect(out[2].dur).toBeCloseTo(2 + VOICE_PAUSE + MUTE_MAX); // silent writing capped
    expect(out.every((s) => s.audio!.at === undefined)).toBe(true);
  });

  it("never staggers a beat said in a group", () => {
    const v: VoiceMap = new Map([["e1", { sig: "", beats: [{ url: "/g.mp3", duration: 5, words: null, start: 0, gap: 0.2 }], solution: [] }]]);
    const [s] = withVoice([seg(0, "Une longue phrase.", [write(SHORT)]), seg(1, "Suite.")], v);
    expect(s.audio!.at).toBeUndefined();
  });
});

describe("the pace of each tutor (SN3)", () => {
  const lea: Rhythm = { pauses: 1.15, writing: 0.9, silences: 1.15, variation: 0 };
  const hugo: Rhythm = { pauses: 0.85, writing: 1.15, silences: 0.85, variation: 0 };

  it("keeps the factors in their bounds", () => {
    expect(readRhythm(undefined)).toEqual(RHYTHM);
    expect(readRhythm({ pauses: 5, writing: 0.1, silences: "x", variation: 2 })).toEqual({ pauses: 1.25, writing: 0.8, silences: 1, variation: 0.3 });
  });

  it("scales the pauses without leaving those of SN1", () => {
    const p = (rhythm: Rhythm): Pauses => ({ ...PAUSES, rhythm });
    expect(tutorPause(0.5, 0, VOICE_PAUSE, PAUSES)).toBe(0.5);
    expect(tutorPause(0.5, 0, VOICE_PAUSE, p(lea))).toBeCloseTo(0.575);
    expect(tutorPause(0.5, 0, VOICE_PAUSE, p(hugo))).toBeCloseTo(0.425);
    expect(tutorPause(PAUSES.before, 0, VOICE_PAUSE, p(lea))).toBe(PAUSES.before); // never longer
    expect(tutorPause(PAUSES.linked, 0, VOICE_PAUSE, p(hugo))).toBe(PAUSES.linked); // never shorter
    const ines = p({ pauses: 0.95, writing: 1.05, silences: 0.9, variation: 0.25 });
    const got = [0, 1, 2, 3, 4].map((i) => tutorPause(0.5, i, VOICE_PAUSE, ines));
    expect(new Set(got.map((x) => x.toFixed(3))).size).toBeGreaterThan(3);
    expect(got.every((x) => x >= PAUSES.linked && x <= PAUSES.before)).toBe(true);
  });

  it("gives a calm tutor a longer lesson than a lively one, the same audio", () => {
    const lesson = [seg(0, "On dérive.", [write("a".repeat(120))]), seg(1, "Le niveau change."), seg(0, "Autre étape.", [], { stepId: "e2" })];
    const total = (r?: Rhythm) => play(lesson, [3, 3], r).reduce((a, s) => a + s.dur, 0);
    expect(total(lea)).toBeGreaterThan(total());
    expect(total(hugo)).toBeLessThan(total());
    expect(play(lesson, [3, 3], lea).map((s) => s.audio)).toEqual(play(lesson, [3, 3]).map((s) => s.audio));
  });

  it("a fast hand ends its writing earlier, silent writing still capped", () => {
    const lesson = [seg(0, "Une phrase.", [write("a".repeat(300))]), seg(1, "Fin.")];
    const base = play(lesson, [3, 1])[0];
    const fast = play(lesson, [3, 1], hugo)[0];
    expect(fast.acts[0].t1).toBeLessThan(base.acts[0].t1);
    expect(fast.dur).toBeLessThanOrEqual(3 + 0.7 + MUTE_MAX);
  });
});
