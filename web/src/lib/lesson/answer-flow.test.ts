import { describe, expect, it } from "vitest";

import type { Segment } from "@/lib/board/timing";

import { afterAnswer, RESUME_PAUSE_MS, runAfterAnswer, type FlowHooks } from "./answer-flow";
import { SOLUTION_TAIL, withVoice, type StepVoice } from "./voice";

it("the last beat of a solution said ends on a longer pause (≈ 0.8 s)", () => {
  const sg = (kind: Segment["kind"], index: number) =>
    ({ step: 0, stepId: "s1", kind, index, say: "x", dur: 1, acts: [], words: [] }) as unknown as Segment;
  const lesson = [sg("beat", 0), sg("ask", 0), sg("solution", 0), sg("solution", 1)];
  const b = { url: "/a.mp3", duration: 1, words: null };
  const v: StepVoice = { sig: "", beats: [b], solution: [b, b] };
  const out = withVoice(lesson, new Map([["s1", v]]), 0.3);
  expect(out.map((s) => s.dur)).toEqual([1.3, 1, 1.3, 1.3 + SOLUTION_TAIL]);
});

function hooks(alive = () => true) {
  const log: string[] = [];
  const h: FlowHooks = {
    say: async (s) => {
      log.push(`say:${s}`);
    },
    wait: async (ms) => {
      log.push(`wait:${ms}`);
    },
    alive,
    go: (sol) => log.push(sol ? "go:solution" : "go:on"),
  };
  return { h, log };
}

describe("after an answer, the lesson goes on by itself (S11e)", () => {
  it("the relance and the solution by answer", () => {
    expect(afterAnswer({ kind: "qcm", correct: true })).toEqual({ say: "bonne", solution: false });
    expect(afterAnswer({ kind: "qcm", correct: false })).toEqual({ say: "erreur", solution: true });
    expect(afterAnswer({ kind: "ne_sais_pas" })).toEqual({ say: "ne_sais_pas", solution: true });
    expect(afterAnswer({ kind: "libre" })).toEqual({ say: null, solution: true });
  });

  it("right choice: relance, pause, then on", async () => {
    const { h, log } = hooks();
    expect(await runAfterAnswer({ kind: "qcm", correct: true }, h)).toBe(true);
    expect(log).toEqual(["say:bonne", `wait:${RESUME_PAUSE_MS}`, "go:on"]);
  });

  it("wrong choice and « Je ne sais pas »: relance, pause, then the solution", async () => {
    for (const a of [{ kind: "qcm", correct: false } as const, { kind: "ne_sais_pas" } as const]) {
      const { h, log } = hooks();
      await runAfterAnswer(a, h);
      expect(log.at(-1)).toBe("go:solution");
      expect(log[0]).toMatch(/^say:/);
    }
  });

  it("free answer: no relance, the solution after the pause", async () => {
    const { h, log } = hooks();
    await runAfterAnswer({ kind: "libre" }, h);
    expect(log).toEqual([`wait:${RESUME_PAUSE_MS}`, "go:solution"]);
  });

  it("the relance is said in full before anything else plays", async () => {
    const order: string[] = [];
    let end = () => undefined as void;
    const said = new Promise<void>((r) => (end = r));
    const run = runAfterAnswer({ kind: "qcm", correct: true }, {
      say: () => said.then(() => void order.push("said")),
      wait: async () => void order.push("wait"),
      alive: () => true,
      go: () => order.push("go"),
    });
    await Promise.resolve();
    expect(order).toEqual([]);
    end();
    await run;
    expect(order).toEqual(["said", "wait", "go"]);
  });

  it("the student moved meanwhile (Passer, Voir la solution, retour): nothing more", async () => {
    let n = 0;
    const { h, log } = hooks(() => ++n < 2);
    expect(await runAfterAnswer({ kind: "qcm", correct: true }, h)).toBe(false);
    expect(log).not.toContain("go:on");
  });
});
