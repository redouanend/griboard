// T1 (simulated acceptance test): the final scenarios of the lessons replayed by the API with a
// scripted model that returns the defects of the trial of 15/12 (`api/tests/test_t1_recette.py`
// writes `__fixtures__/t1-*.json`, and fails when they are out of date). Here the reader's side
// of the same invariants: what the student reads and hears from these scenarios.
// How to add a case: `docs/recette/RECETTE_SIMULEE.md`.
import { describe, expect, it } from "vitest";

import { ANIM_MIN } from "@/lib/board/vars";
import type { Question, Scenario } from "@/lib/scenario/types";

import chute from "./__fixtures__/t1-chute-libre.json";
import sang from "./__fixtures__/t1-circulation-sang.json";
import { askNextAtStart } from "./ahead";
import { answerMark, markLine } from "./answer";
import { listPrefix, unprefixed } from "./titres";
import { nextText } from "./transitions";

type Fixture = { cas: string; mode: string; fil: string; reponses: Record<string, string>; reponses_fausses: Record<string, string>; scenario: unknown };
const CASES = [chute, sang] as unknown as Fixture[];
const scenarioOf = (f: Fixture) => f.scenario as Scenario;

/** Every object of a JSON tree. */
function* walk(node: unknown): Generator<Record<string, unknown>> {
  if (Array.isArray(node)) for (const v of node) yield* walk(v);
  else if (node && typeof node === "object") {
    yield node as Record<string, unknown>;
    for (const v of Object.values(node)) yield* walk(v);
  }
}
const DOUBLE = /[?!:;…]\s*\.(?!\.)|(?<!\.)\.\.(?!\.)/; // « ?. », « !. », « .. »
const LIST = /(?:^|\s)\(?\d{1,2}\)\s/; // « 1) »

describe.each(CASES.map((c) => [c.cas, c] as const))("T1 %s: what the reader shows", (_name, fixture) => {
  const scenario = scenarioOf(fixture);
  const plan = scenario.header.plan;

  it("the programme and the passages never show a list prefix, never « ?. »", () => {
    const programme = plan.map((p) => unprefixed(p.title)); // opening.ts: the list « Au programme »
    const passages = plan.map((p) => nextText(p.title));
    for (const line of [...programme, ...passages]) {
      expect(listPrefix(line), line).toBe("");
      expect(LIST.test(line), line).toBe(false);
      expect(DOUBLE.test(line), line).toBe(false);
    }
    // the sections of the board: the number of the programme at most (« 2. … »), never « 1) »
    const sections = [...walk(scenario.steps)].filter((a) => a.do === "section").map((a) => String(a.title));
    expect(sections.length).toBeGreaterThan(0);
    for (const title of sections) expect(LIST.test(title), title).toBe(false);
  });

  it("every question answered gets its stamp on the card", () => {
    const asked = scenario.steps.filter((s) => s.question);
    expect(asked.length).toBeGreaterThanOrEqual(3);
    for (const step of asked) {
      const q = step.question as Question;
      expect(fixture.reponses[step.id], `the case answers ${step.id}`).toBeTruthy();
      const right = answerMark(q, true, true);
      expect(markLine(right)).toMatch(/^✓ Bonne réponse : \S/); // with the expected value
      expect(markLine(answerMark(q, false, false))).toBe("✗ Pas tout à fait"); // a try goes on: no value
      expect(markLine(answerMark(q, null, true))).toMatch(/^Réponse attendue : \S/);
    }
  });

  it("an animation lasts 3 s at least", () => {
    for (const act of walk(scenario.steps)) if (act.do === "animate") expect(Number(act.dur)).toBeGreaterThanOrEqual(ANIM_MIN);
  });

  it("the step after each step is asked as soon as it starts", () => {
    const ids = scenario.steps.map((s) => s.id);
    for (const id of ids) expect(askNextAtStart(ids, id)).toBe(true);
  });
});

describe("T1: the lessons of the trial of 15/12", () => {
  it("free fall: the plan in order, one ball, an axis that covers the fall", () => {
    const s = scenarioOf(chute as unknown as Fixture);
    expect(s.header.plan.map((p) => p.id)).toEqual(["s1", "s2", "s4", "s5", "s3", "s6", "s7"]);
    const s2 = s.steps[1];
    const acts = s2.beats.flatMap((b) => (b.do ?? []) as unknown as Record<string, unknown>[]);
    const moving = acts.findIndex((a) => (a.el as { id?: string } | undefined)?.id === "ball_t");
    expect(acts[moving - 1]).toEqual({ do: "erase", ids: ["ball"] });
    const axes = [...walk(s2)].find((el) => el.type === "axes") as { xr: number[] };
    expect(axes.xr[1]).toBeGreaterThanOrEqual(3.03);
  });

  it("blood circulation, « Je participe »: a question at step 2, then at every step but the last", () => {
    const s = scenarioOf(sang as unknown as Fixture);
    expect(s.steps.map((st) => !!st.question)).toEqual([false, true, true, true, false]);
  });
});
