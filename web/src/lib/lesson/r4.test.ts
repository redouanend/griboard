// R4: night test of 10/12 (points 38, 39, 41, 44, 45).
import { describe, expect, it } from "vitest";

import { FIL_START, filReducer, readCut } from "./fil";
import { otherNotions } from "./live";
import { notationPieces, plainNotation } from "./notation";
import { planPlace, restartOf } from "./sync";

const step = (id: string, n = 2, first: unknown[] = []) => ({
  id, kind: "explain", beats: Array.from({ length: n }, (_, k) => ({ say: `${id} ${k}`, do: k ? [] : first })),
}) as never;

describe("R4: another notion in the middle of the lesson", () => {
  it("cuts the step being played after the sentence said (point 38)", () => {
    let st = filReducer(FIL_START, { type: "header", header: { title: "Le bagging", plan: [{ id: "s1" }, { id: "s2" }, { id: "s3" }] } as never });
    st = filReducer(st, { type: "step", step: step("s1") });
    st = filReducer(st, { type: "next", after: "s1", step: step("s2", 5) });
    st = filReducer(st, { type: "next", after: "s2", step: step("s3") });
    const cut = readCut({ step: step("s2", 2), beat: 1 }, "s2");
    expect(cut?.beat).toBe(1);
    expect(readCut({ step: step("s3"), beat: 1 }, "s2")).toBeNull();
    st = filReducer(st, { type: "replan", after: "s2", plan: [{ id: "s1" }, { id: "s2" }, { id: "s8" }] as never, title: "Le boosting", cut: cut!.step });
    expect(st.steps.map((s) => s.id)).toEqual(["s1", "s2"]);
    expect(st.steps[1].beats).toHaveLength(2);
    expect(st.titles).toEqual(["Le bagging", "Le boosting"]);
  });

  it("counts the new programme after the steps before it, as the board does (R27), never past its total (point 39)", () => {
    const head = { do: "draw", el: { type: "text", id: "g_prog2_n", text: "**Nouveau programme**" } };
    const steps = [step("accueil"), step("programme"), step("s1"), step("s2"), step("s8", 2, [head]), step("s9"), step("s10")];
    const plan = ["accueil", "programme", "s1", "s2", "s8", "s9", "s10", "s11"];
    expect(restartOf(steps)).toBe(4);
    expect(planPlace(steps, 4, 2, plan)).toMatchObject({ n: 3, total: 6 });
    expect(planPlace(steps, 6, 2, plan)).toMatchObject({ n: 5, total: 6 });
    expect(planPlace(steps, 3, 2, plan)).toMatchObject({ n: 2, total: 6 });
    // the same notion (heading `_t`): one count for the whole plan
    const same = [step("accueil"), step("programme"), step("s1"), step("s8", 2, [{ do: "draw", el: { type: "text", id: "g_prog2_t", text: "x" } }])];
    expect(restartOf(same)).toBe(-1);
    for (let i = 0; i < 4; i++) {
      const p = planPlace(same, i, 2, ["accueil", "programme", "s1", "s8"]);
      expect(p.n).toBeLessThanOrEqual(p.total);
    }
  });

  it("never offers the notion of the start nor the one taken (point 41)", () => {
    const notions = ["Boosting", "Bagging (bootstrap aggregating)", "Forêts aléatoires (random forests)", "Arbres de décision"];
    expect(otherNotions(notions, ["C'est quoi le bagging ?", "Le bagging", "Le boosting"])).toEqual(["Forêts aléatoires (random forests)", "Arbres de décision"]);
    expect(otherNotions(notions, ["Les forêts aléatoires"])).toEqual(["Boosting", "Bagging (bootstrap aggregating)", "Arbres de décision"]);
    expect(otherNotions(notions, [""])).toEqual(notions);
  });
});

describe("R4: notation outside the board (points 44, 45)", () => {
  it("writes indices and exponents", () => {
    expect(notationPieces("x_j^(i)")).toEqual([{ text: "x", sub: "j", sup: "(i)" }]);
    expect(notationPieces("x_{j}^{(i)}")).toEqual([{ text: "x", sub: "j", sup: "(i)" }]);
    expect(notationPieces("le poids θ_j.")).toEqual([{ text: "le poids " }, { text: "θ", sub: "j" }, { text: "." }]);
    expect(notationPieces("ε^(i)")).toEqual([{ text: "ε", sup: "(i)" }]);
    expect(notationPieces("$\\theta_j$")).toEqual([{ text: "θ", sub: "j" }]);
    expect(notationPieces("x^(i)_j")).toEqual([{ text: "x", sub: "j", sup: "(i)" }]);
    expect(notationPieces("snake_case et x^2")).toEqual([{ text: "snake_case et " }, { text: "x", sup: "2" }]);
  });

  it("never shows markdown marks", () => {
    expect(plainNotation("le *bootstrap aggregating* et **gras**")).toBe("le bootstrap aggregating et gras");
    expect(plainNotation("*bootstrap")).toBe("bootstrap");
    expect(plainNotation("aggregating*,")).toBe("aggregating,");
    expect(plainNotation("2 * 3 = 6")).toBe("2 * 3 = 6");
  });
});
