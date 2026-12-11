// T4: the red and green loops round the choices, and the camera that never moves while
// something is written (the clock waits for its glide).
import { readFileSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

import type { Scenario } from "@/lib/scenario/types";

import { choiceLoops, loopPath, RIGHT_INK, WRONG_INK } from "./Board";
import { beatLabel, cameraShots, movesWhileWriting, settleTimes } from "./camera";
import type { Box, Cahier } from "./prepared";
import { buildLesson } from "./timing";

const examples = join(__dirname, "../../../../api/app/scenario/exemples");
const load = (name: string): Scenario => JSON.parse(readFileSync(join(examples, `${name}.json`), "utf8"));

describe("a choice question answered (T4)", () => {
  it("a wrong choice is circled in red and the right one in green", () => {
    expect(choiceLoops({ index: 0, correct: false, right: 2 })).toEqual([
      { index: 0, verdict: "faux" },
      { index: 2, verdict: "juste" },
    ]);
  });
  it("the right one is circled in green, always (found by the student too)", () => {
    expect(choiceLoops({ index: 1, correct: true, right: 1 })).toEqual([{ index: 1, verdict: "juste" }]);
    expect(choiceLoops({ index: 1, correct: true })).toEqual([{ index: 1, verdict: "juste" }]);
    expect(choiceLoops(undefined)).toEqual([]);
  });
  it("our red and green, a loop drawn round the chip", () => {
    expect([WRONG_INK, RIGHT_INK]).toEqual(["#D2553F", "#2E9E5B"]);
    const d = loopPath(100, 50, 120, 40);
    expect(d.startsWith("M")).toBe(true);
    const xs = [...d.matchAll(/([\d.]+) ([\d.]+)/g)].map((m) => Number(m[1]));
    expect(Math.min(...xs)).toBeLessThan(100);
    expect(Math.max(...xs)).toBeGreaterThan(220);
  });
});

describe("the camera never moves while something is written (T4)", () => {
  const scenario = load("cone-cahier");
  const lesson = buildLesson(scenario);
  const v = (y: number): Box => [0, y, 1600, 900];
  // every beat a view further down: a glide at each beat (the worst case)
  const cahier = {
    height: 20000, columns: { text: [24, 624], figures: [672, 560], full: [24, 1552] }, blocks: [],
    camera: lesson.map((s, i) => ({ step: s.stepId, beat: beatLabel(s), focus: v(i * 700), view: v(i * 700) })),
  } as unknown as Cahier;
  const shots = cameraShots(lesson, cahier);

  it("without waiting, the camera would move during writings", () => {
    const none = lesson.map(() => 0);
    expect(movesWhileWriting(lesson, shots, none).length).toBeGreaterThan(0);
  });
  it("the clock waits for the glide: never a move while writing", () => {
    const settle = settleTimes(lesson, shots);
    expect(settle.some((s) => s > 0)).toBe(true);
    expect(Math.max(...settle)).toBeLessThanOrEqual(1.2); // at most the longest glide
    expect(movesWhileWriting(lesson, shots, settle)).toEqual([]);
  });
  it("a camera that stays: no wait", () => {
    const still = { ...cahier, camera: cahier.camera.map((c) => ({ ...c, view: v(0), focus: v(0) })) } as Cahier;
    const s = cameraShots(lesson, still);
    expect(settleTimes(lesson, s).every((x) => x === 0)).toBe(true);
  });
});
