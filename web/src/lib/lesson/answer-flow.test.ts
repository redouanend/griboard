import { describe, expect, it } from "vitest";

import type { Segment } from "@/lib/board/timing";

import {
  afterAnswer, NO_TRIES, OFF_TOPIC, planVerdict, RESUME_PAUSE_MS, runAfterAnswer, runVerdict,
  type FlowHooks, type Judged, type Verdict, type VerdictHooks,
} from "./answer-flow";
import { SOLUTION_TAIL, withVoice, type StepVoice } from "./voice";

it("the last beat of a solution said ends on a longer pause (≈ 0.8 s)", () => {
  const sg = (kind: Segment["kind"], index: number) =>
    ({ step: 0, stepId: "s1", kind, index, say: "x", dur: 1, acts: [], words: [] }) as unknown as Segment;
  const lesson = [sg("beat", 0), sg("ask", 0), sg("solution", 0), sg("solution", 1)];
  const b = { url: "/a.mp3", duration: 1, words: null };
  const v: StepVoice = { sig: "", beats: [b], solution: [b, b] };
  const out = withVoice(lesson, new Map([["s1", v]]), 0.3);
  // SN1: the beat before the « À toi » ends on the pause « before a question » (0.7 s)
  expect(out.map((s) => s.dur)).toEqual([1.7, 1, 1.3, 1.3 + SOLUTION_TAIL]);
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

describe("S12: the suite of a judged answer", () => {
  const v = (verdict: Verdict | null, extra: Partial<Extract<Judged, { type: "verdict" }>> = {}): Judged => ({ type: "verdict", verdict, ...extra });

  it("juste: a short relance, the lesson goes on without the solution", () => {
    const p = planVerdict(v("juste"));
    expect(p).toMatchObject({ say: "bonne", next: "continue", ok: true, correct: true });
    expect(planVerdict(v("juste", { voice: { url: "/r.mp3" } }))).toMatchObject({ say: null, voiceUrl: "/r.mp3" });
  });

  it("presque: what is missing, one more try, then the solution", () => {
    const first = planVerdict(v("presque", { missing: "Vérifie l'unité." }));
    expect(first).toMatchObject({ say: "presque", next: "retry", message: "Vérifie l'unité.", correct: false });
    expect(planVerdict(v("presque"), first.tries)).toMatchObject({ next: "solution" });
  });

  it("faux: a hint first, then the solution", () => {
    const first = planVerdict(v("faux"));
    expect(first).toMatchObject({ say: "erreur", next: "hint" });
    expect(planVerdict(v("faux"), first.tries)).toMatchObject({ next: "solution", say: "solution" });
    // presque then faux: a hint; faux again: the solution
    const p = planVerdict(v("presque"));
    const f = planVerdict(v("faux"), p.tries);
    expect(f.next).toBe("hint");
    expect(planVerdict(v("presque"), f.tries).next).toBe("solution");
  });

  it("hors sujet: « Revenons à la question… », the box stays open, no try used", () => {
    const p = planVerdict(v("hors_sujet"));
    expect(p).toMatchObject({ next: "retry", message: OFF_TOPIC, tries: NO_TRIES, correct: null });
  });

  it("not judged, or the cap reached: the solution, the lesson goes on", () => {
    expect(planVerdict(v(null)).next).toBe("solution");
    const cap = planVerdict({ type: "plafond", message: "On a beaucoup échangé : je continue la leçon." });
    expect(cap).toMatchObject({ next: "solution", message: expect.stringContaining("je continue") });
  });

  it("runs: relance, then a hint and the bar stays, or a pause and on", async () => {
    const log: string[] = [];
    const h: VerdictHooks = {
      say: (s) => void log.push(`say:${s}`),
      play: (u) => void log.push(`play:${u}`),
      wait: async (ms) => void log.push(`wait:${ms}`),
      alive: () => true,
      hint: () => void log.push("hint"),
      go: (sol) => void log.push(sol ? "go:solution" : "go:on"),
    };
    expect(await runVerdict(planVerdict(v("faux")), h)).toBe("hint");
    expect(log).toEqual(["say:erreur", "hint"]);
    log.length = 0;
    await runVerdict(planVerdict(v("juste", { voice: { url: "/b.mp3" } })), h);
    expect(log).toEqual(["play:/b.mp3", `wait:${RESUME_PAUSE_MS}`, "go:on"]);
    log.length = 0;
    await runVerdict(planVerdict(v("juste")), h, true); // step by step: the student clicks
    expect(log).toEqual(["say:bonne"]);
  });
});

describe("R28: « je sais pas » a second time", () => {
  it("fin: the answer explained (the solution), whatever the wrong answers counted", () => {
    const j: Judged = { type: "verdict", verdict: "faux", relance: "Je te montre la réponse.", fin: true };
    const p = planVerdict(j, NO_TRIES, 2);
    expect(p.next).toBe("solution");
    expect(p.message).toBe("Je te montre la réponse.");
    // without `fin`, the first wrong answer only gives a hint (as before)
    expect(planVerdict({ ...j, fin: undefined }, NO_TRIES, 2).next).toBe("hint");
  });
});
