// S13d: after any interruption, the step shown, the « Au programme » and the plan stay in step:
// the mini-steps (`q1`) and the rests of cut steps (`q1t`) are not steps of the plan.
import { describe, expect, it } from "vitest";

import { stateAt } from "@/lib/board/state";
import { buildLesson } from "@/lib/board/timing";
import type { Scenario } from "@/lib/scenario/types";

import { planStates } from "./cahier";
import { isMini, isPiece, planPlace } from "./sync";
import { passages, withTransitions } from "./transitions";

const programme = { do: "draw", el: { type: "list", id: "prog", items: ["Le problème", "Le calcul", "La conclusion"], aside: true } };
const sec = (title: string) => ({ do: "section", title });
/** A lesson with an interruption after each kind of step: an oral answer changes nothing; a
 * mini-step on the board after s1 (`q1`, with its own title, as a model may write one); « Autrement » in
 * s2, cut after its first beat (head s2, mini-step q2, rest q2t which opens the 2nd section of s2);
 * a mini-step after the question of s3 (`q3`). */
const scenario = {
  header: {
    version: 1, lang: "fr", layout: "cahier", title: "T", mode: "exercise",
    plan: [
      { id: "s1", title: "Le problème" }, { id: "q1", title: "Ta question" },
      { id: "s2", title: "Le calcul" }, { id: "q2", title: "Autrement" }, { id: "q2t", title: "Le calcul" },
      { id: "s3", title: "La conclusion" }, { id: "q3", title: "Ta question" },
    ],
  },
  steps: [
    { id: "s1", kind: "explain", beats: [{ say: "On commence.", do: [sec("1. Le problème"), programme] }, { say: "Voilà." }] },
    { id: "q1", kind: "explain", beats: [{ say: "Ta question.", do: [sec("Ta question")] }] },
    { id: "s2", kind: "explain", beats: [{ say: "On calcule.", do: [sec("2. Le calcul")] }] },
    { id: "q2", kind: "explain", beats: [{ say: "Autrement.", do: [sec("Autrement")] }] },
    { id: "q2t", kind: "explain", beats: [{ say: "On vérifie.", do: [sec("3. Vérifier")] }, { say: "Fini." }] },
    { id: "s3", kind: "ask", beats: [{ say: "Conclusion.", do: [sec("4. La conclusion")] }], question: { ask: "Alors ?", hints: [], solution: [{ say: "Voilà la solution." }], answer: { kind: "text", text: "x" } } },
    { id: "q3", kind: "explain", beats: [{ say: "Réponse.", do: [sec("Encore")] }] },
  ],
} as unknown as Scenario;

describe("isMini / isPiece", () => {
  it("tells the mini-steps and the rests from the steps of the plan", () => {
    expect(["q1", "q12", "q1t", "s1", "q", "qa"].map(isMini)).toEqual([true, true, false, false, false, false]);
    expect(["q1", "q1t", "s1"].map(isPiece)).toEqual([true, true, false]);
  });
});

describe("planPlace (S13d: « Étape N sur M » after an interruption)", () => {
  const ids = scenario.header.plan.map((p) => p.id);
  it("a mini-step and a rest show the step they belong to; the total does not grow", () => {
    const at = (i: number) => planPlace(scenario.steps, i, 0, ids);
    expect(at(0)).toEqual({ owner: 0, n: 1, total: 3, mini: false });
    expect(at(1)).toEqual({ owner: 0, n: 1, total: 3, mini: true }); // q1
    expect(at(2)).toMatchObject({ owner: 2, n: 2 }); // s2
    expect(at(3)).toMatchObject({ owner: 2, n: 2, mini: true }); // q2
    expect(at(4)).toMatchObject({ owner: 2, n: 2, mini: false }); // q2t: the rest of s2
    expect(at(5)).toMatchObject({ owner: 5, n: 3 });
    expect(at(6)).toMatchObject({ owner: 5, n: 3, total: 3, mini: true });
  });
  it("counts the plan announced when steps are still to be written, and the opening is left out", () => {
    const steps = [{ id: "accueil" }, { id: "programme" }, { id: "s1" }, { id: "q1" }];
    const place = planPlace(steps, 3, 2, ["accueil", "programme", "s1", "q1", "s2", "s3"]);
    expect(place).toEqual({ owner: 2, n: 1, total: 3, mini: true });
  });
});

describe("the « Au programme » and the plan after each interruption", () => {
  const lesson = withTransitions(buildLesson(scenario), scenario, true);
  const segOf = (stepId: string) => lesson.findIndex((s) => s.stepId === stepId && s.kind === "beat");
  const aside = (seg: number) => stateAt(scenario, lesson, { seg, t: 5 }, new Set()).els.find((e) => e.id === "prog")!.aside!;

  it("no passage through the plan for a mini-step; the rest of a cut step has its own", () => {
    const pass = passages(scenario);
    expect(pass.map((x) => scenario.steps[x.step].id)).toEqual(["s2", "q2t", "s3"]);
    expect(pass[1]).toMatchObject({ beat: 0, title: "Vérifier" });
  });

  it("the section highlighted follows the plan, mini-steps or not", () => {
    // the section in progress (0-based) at each step, after its own title
    const expected: Record<string, number> = { s1: 0, q1: 0, s2: 1, q2: 1, q2t: 2, s3: 3, q3: 3 };
    for (const [id, cur] of Object.entries(expected)) expect([id, aside(segOf(id)).current]).toEqual([id, cur]);
  });

  it("the plan panel marks the step of the plan in progress during its mini-steps", () => {
    const shown = (stepId: string) => {
      const states = planStates(scenario, lesson, segOf(stepId), false);
      return scenario.header.plan.map((p, i) => [p.id, states[i]] as const).filter(([id]) => !isPiece(id)).map(([, st]) => st);
    };
    expect(shown("q1")).toEqual(["current", "todo", "todo"]);
    expect(shown("q2")).toEqual(["done", "current", "todo"]);
    expect(shown("q2t")).toEqual(["done", "current", "todo"]);
    expect(shown("q3")).toEqual(["done", "done", "current"]);
  });
});
