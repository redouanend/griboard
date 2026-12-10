// S13zb: the plan follows what the student wants: the « Au programme » keeps its first lines,
// the useless ones are struck, the new ones are written in a second list under it.
import { describe, expect, it } from "vitest";

import { asideMarks } from "@/lib/board/state";

import { FIL_START, filReducer, type FilState } from "./fil";
import { openingScenario } from "./opening";

const plan = (ids: string[], title = (id: string) => `Titre ${id}`) => ids.map((id) => ({ id, title: title(id), kind: "explain", dur: 30 }));
const header = { version: 1, lang: "fr", layout: "cahier", title: "Suites", mode: "notion", plan: plan(["s1", "s2", "s3"]) };
const step = (id: string) => ({ id, kind: "explain", beats: [{ say: "Bonjour.", do: [] }] });

describe("a change of plan", () => {
  const base: FilState = filReducer(filReducer({ ...FIL_START, id: "x" }, { type: "header", header: header as never }), { type: "step", step: step("s1") as never });
  const withNext = filReducer(base, { type: "next", after: "s1", step: step("s2") as never });

  it("rewrites the plan, throws away the steps received after the step played", () => {
    const out = filReducer(withNext, { type: "replan", after: "s1", plan: plan(["s1", "s2", "s3"], (id) => `Nouveau ${id}`) as never });
    expect(out.steps.map((s) => s.id)).toEqual(["s1"]);
    expect(out.header!.plan.map((p) => p.title)).toEqual(["Nouveau s1", "Nouveau s2", "Nouveau s3"]);
    expect(out.rev).toBeGreaterThan(withNext.rev);
  });

  it("keeps the first lines of the « Au programme »", () => {
    const out = filReducer(withNext, { type: "replan", after: "s1", plan: plan(["s1", "s2"], (id) => `Nouveau ${id}`) as never });
    const sc = openingScenario(out, { hello: "Bonjour !", start: ["Aujourd'hui.", "Au programme."] }, { mode: "notion" })!;
    const prog = sc.steps[1].beats[1].do!.find((a) => a.do === "draw" && a.el.type === "list") as { el: { items: string[] } };
    expect(prog.el.items).toEqual(["Titre s1", "Titre s2", "Titre s3"]);
  });

  it("B0g: another notion asked: same board, its title updated", () => {
    const out = filReducer(withNext, { type: "replan", after: "s1", plan: plan(["s1", "s4"]) as never, title: "Le boosting" });
    expect(out.header!.title).toBe("Le boosting");
    const same = filReducer(withNext, { type: "replan", after: "s1", plan: plan(["s1", "s4"]) as never });
    expect(same.header!.title).toBe("Suites");
  });

  it("an unknown step changes nothing", () => {
    expect(filReducer(withNext, { type: "replan", after: "zz", plan: plan(["s1"]) as never })).toBe(withNext);
  });
});

describe("the « Au programme » read across lists", () => {
  it("skips the struck lines: ticks and the line in progress follow the ranks", () => {
    // g_prog: s1 done, s2 and s3 struck; g_prog2: 2 new lines (ranks 1 and 2)
    const first = asideMarks({ current: 1, p: 1, ended: false, ranks: [0, null, null] }, 3);
    expect(first).toEqual({ ticks: [1, 0, 0], current: null });
    const second = asideMarks({ current: 1, p: 1, ended: false, ranks: [1, 2] }, 2);
    expect(second).toEqual({ ticks: [0, 0], current: 0 });
    const plain = asideMarks({ current: 1, p: 0.5, ended: false }, 3);
    expect(plain).toEqual({ ticks: [0.5], current: 1 });
  });
});
