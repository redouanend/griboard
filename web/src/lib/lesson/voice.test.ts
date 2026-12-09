import { describe, expect, it } from "vitest";

import { advance, ACTIVE, buildLesson, type Segment } from "@/lib/board/timing";
import type { Scenario } from "@/lib/scenario/types";

import { audioCommand, drifted, readStepVoice, stepSig, voicedSteps, withVoice, type StepVoice } from "./voice";
import { saidCount, wordTimingsOf } from "./words";

const scenario = {
  header: { version: 1, lang: "fr", title: "T", mode: "exercise", plan: [{ id: "s1" }, { id: "s2" }] },
  steps: [
    {
      id: "s1",
      kind: "explain",
      beats: [
        { say: "Le volume vaut 12 m³.", do: [{ do: "draw", el: { type: "text", id: "t1", text: "V = 12" } }, { do: "draw", el: { type: "text", id: "t2", text: "h ?" } }, { do: "highlight", id: "t1" }] }, // SN3: not only writing, so said and written together
        { say: "On cherche la hauteur." },
      ],
    },
    { id: "s2", kind: "explain", beats: [{ say: "Fin." }] },
  ],
} as unknown as Scenario;

const s1 = scenario.steps[0] as unknown as Parameters<typeof stepSig>[0];
const voiceS1: StepVoice = {
  sig: stepSig(s1),
  beats: [
    { url: "/api/voix/lecon/a.mp3", duration: 2, words: [
      { word: "Le", start: 0, end: 0.2 }, { word: "volume", start: 0.2, end: 0.6 }, { word: "vaut", start: 0.6, end: 0.8 },
      { word: "12", start: 0.8, end: 1.1 }, { word: "m³.", start: 1.1, end: 1.9 },
    ] },
    null, // its synthesis failed: no sound
  ],
  solution: [],
};

describe("withVoice", () => {
  const lesson = buildLesson(scenario);
  const said = withVoice(lesson, new Map([["s1", voiceS1]]), 0.3);

  it("a said beat lasts its audio and a short pause", () => {
    expect(said[0].dur).toBeCloseTo(2.3);
    expect(said[0].audio).toEqual({ url: "/api/voix/lecon/a.mp3", duration: 2 });
  });

  it("the drawings of the beat share that duration", () => {
    const end = Math.max(...said[0].acts.map((a) => a.t1));
    expect(end).toBeCloseTo(2.3 * ACTIVE);
    expect(said[0].acts.map((a) => a.act)).toEqual(lesson[0].acts.map((a) => a.act));
  });

  it("the karaoke uses the real word timings", () => {
    const words = wordTimingsOf(said[0]);
    expect(words.map((w) => w.word)).toEqual(["Le", "volume", "vaut", "12", "m³."]);
    expect(saidCount(words, 0.7)).toBe(3);
  });

  it("a beat without sound, another step and the old lessons stay as they were", () => {
    expect(said[1]).toBe(lesson[1]);
    expect(said[2]).toBe(lesson[2]);
    expect(withVoice(lesson, undefined)).toBe(lesson);
    expect(withVoice(lesson, new Map([["s1", "none"]]))[0]).toBe(lesson[0]);
  });

  it("words missing: estimated over the audio", () => {
    const v = { ...voiceS1, beats: [{ url: "/x.mp3", duration: 3, words: null }] };
    const seg = withVoice(lesson, new Map([["s1", v]]))[0];
    const words = wordTimingsOf(seg);
    expect(words[words.length - 1].end).toBeCloseTo(3, 1);
  });

  it("the clock leaves the beat when its audio and pause are over", () => {
    const rules = { shown: new Set<string>(), decided: new Set<string>() };
    expect(advance(said, { seg: 0, t: 2.0 }, 0.2, rules).pos.seg).toBe(0);
    expect(advance(said, { seg: 0, t: 2.0 }, 0.4, rules).pos.seg).toBe(1);
  });
});

describe("voicedSteps", () => {
  const steps = scenario.steps as unknown as Parameters<typeof stepSig>[0][];
  const sigs = new Map(steps.map((s) => [s.id, stepSig(s)]));

  it("a step waits for its voice", () => {
    expect(voicedSteps(steps, new Map(), sigs)).toBe(0);
    expect(voicedSteps(steps, new Map([["s1", voiceS1]]), sigs)).toBe(1);
    expect(voicedSteps(steps, new Map<string, StepVoice | "none">([["s1", voiceS1], ["s2", "none"]]), sigs)).toBe(2);
  });

  it("a step written again waits for its new voice", () => {
    const old = { ...voiceS1, sig: "older texts" };
    expect(voicedSteps(steps, new Map([["s1", old]]), sigs)).toBe(0);
  });
});

describe("readStepVoice", () => {
  it("reads the API answer, a bad beat is a beat without sound", () => {
    const body = { type: "voice", beats: [{ url: "/a.mp3", duration: 1.5, words: null }, { url: "/b.mp3", duration: 0 }, null], solution: [] };
    const v = readStepVoice(body, "sig") as StepVoice;
    expect(v.beats).toEqual([{ url: "/a.mp3", duration: 1.5, words: null }, null, null]);
    expect(readStepVoice({ type: "none" }, "sig")).toBe("none");
  });
});

describe("audioCommand", () => {
  const seg = { audio: { url: "/a.mp3", duration: 2 } } as Pick<Segment, "audio">;

  it("plays from the player's time, stops on pause and after the speech", () => {
    expect(audioCommand(seg, 0.5, true)).toEqual({ do: "play", url: "/a.mp3", at: 0.5 });
    expect(audioCommand(seg, 0.5, false)).toEqual({ do: "stop" });
    expect(audioCommand(seg, 2.1, true)).toEqual({ do: "stop" }); // the pause after the beat
    expect(audioCommand({}, 0.5, true)).toEqual({ do: "stop" }); // a beat without sound
  });

  it("a jump back puts the sound back in place", () => {
    expect(drifted(1.8, 0.2)).toBe(true);
    expect(drifted(1.0, 1.1)).toBe(false);
  });
});
