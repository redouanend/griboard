// R18 (DECISIONS 10/12 23 h 15): the answer page is a rough sheet (a question asked while it is
// open is written on it), and « On reprend ? » is read by the tutor's decision.
import { describe, expect, it } from "vitest";

import type { Annex } from "@/lib/board/prepared";
import type { Segment } from "@/lib/board/timing";
import type { Scenario } from "@/lib/scenario/types";

import { keptAnnexes, pageOfSteps } from "./annex";
import { miniRank } from "./annex-hold";
import { FIL_START, filAnswer, filReducer, filScenario, type FilState } from "./fil";
import { inTime, RESUME_DECIDE_MS, resumeChoice, resumeOfDecision } from "./resume-ask";

type Step = Scenario["steps"][number];
const step = (id: string): Step => ({ id, kind: "explain", beats: [{ say: id, do: [] }] }) as unknown as Step;
const header = { title: "T", plan: ["s1", "q1", "q1t", "s2"].map((id) => ({ id, title: id, kind: "explain", dur: 10 })) } as unknown as Scenario["header"];

describe("R18: « On reprend ? » decided by the tutor (simulated decisions)", () => {
  it("reads the API's `reprendre`", () => {
    expect(resumeOfDecision("oui")).toBe("go");
    expect(resumeOfDecision("non")).toBe("hold");
    expect(resumeOfDecision("question")).toBe("ask");
    expect(resumeOfDecision("")).toBeNull();
    expect(resumeOfDecision(undefined)).toBeNull();
  });

  it("the decision wins over the keywords", () => {
    // « non, vas-y » would be « hold » for the keywords: the tutor understood « go »
    expect(resumeChoice("go", "non, vas-y")).toBe("go");
    expect(resumeChoice("hold", "oui mais je veux revoir")).toBe("hold");
    expect(resumeChoice("ask", "attends, encore une chose : pourquoi un cône ?")).toBe("ask");
  });

  it("without a decision (failed, late), the keywords are the fallback", () => {
    expect(resumeChoice(null, "oui")).toBe("go");
    expect(resumeChoice(null, "vas-y")).toBe("go");
    expect(resumeChoice(null, "non")).toBe("hold");
    expect(resumeChoice(undefined, "pourquoi le cône ?")).toBe("ask");
  });

  it("the decision is waited for 4 s at most", async () => {
    expect(RESUME_DECIDE_MS).toBe(4000);
    const now = (n: number) => (n >= 0 ? Promise.resolve() : new Promise<void>(() => undefined));
    const never = new Promise<string>(() => undefined);
    expect(await inTime(never, RESUME_DECIDE_MS, now)).toBeNull(); // late
    expect(await inTime(Promise.reject(new Error("500")), RESUME_DECIDE_MS, () => new Promise<void>(() => undefined))).toBeNull(); // failed
    expect(await inTime(Promise.resolve("oui"), RESUME_DECIDE_MS, () => new Promise<void>(() => undefined))).toBe("oui");
  });
});

describe("R18: the mini-step written on the open page", () => {
  const base: FilState = { ...FIL_START, id: "x", header, steps: [step("s1"), step("q1"), step("q1t")] };

  it("goes right after the page's last mini-step, the rest of the lesson kept", () => {
    const body = { type: "step", step: step("q2"), plan: header.plan, page: "q1", apres: "q1" };
    const st = filReducer(base, filAnswer("question", "q1", body, true));
    expect(st.steps.map((s) => s.id)).toEqual(["s1", "q1", "q2", "q1t"]);
    expect(st.pages).toEqual({ q2: "q1" });
    const third = filReducer(st, filAnswer("question", "q2", { type: "step", step: step("q3"), page: "q1" }, true));
    expect(third.steps.map((s) => s.id)).toEqual(["s1", "q1", "q2", "q3", "q1t"]);
    // sent to the layout with the lesson
    expect(filScenario(third)?.fil.pages).toEqual({ q2: "q1", q3: "q1" });
  });

  it("a mini-step without a page still replaces what follows (as before)", () => {
    const st = filReducer(base, filAnswer("question", "q1", { type: "step", step: step("q2") }, true));
    expect(st.steps.map((s) => s.id)).toEqual(["s1", "q1", "q2"]);
    expect(filScenario(st)?.fil.pages).toBeUndefined();
  });

  it("a page holds all its mini-steps; it is kept once the last one is over", () => {
    const annexes: Annex[] = [{ step: "q1", title: "Ta question", box: [0, 100000, 1600, 900], steps: ["q1", "q2"] }];
    expect([...pageOfSteps(annexes)]).toEqual([["q1", "q1"], ["q2", "q1"]]);
    const lesson = ["s1", "q1", "q2", "q1t"].map((stepId) => ({ stepId }) as unknown as Segment);
    expect(keptAnnexes(annexes, lesson, 2)).toEqual([]); // q2 not over
    expect(keptAnnexes(annexes, lesson, 3)).toHaveLength(1);
    expect(miniRank("q12")).toBe(12);
    expect(miniRank("q1t")).toBe(0);
  });
});
