import { describe, expect, it } from "vitest";
import type { ElState } from "@/lib/board/state";
import { elementNow, elementsNow, presentedNow, SAID_MAX } from "./presented";

const el = (id: string, draw: number, more: Partial<ElState> & { within?: string } = {}): ElState =>
  ({ id, el: { type: "math", ...(more.within ? { in: more.within } : {}) }, isAsk: false, board: 0, order: 0, seg: 0, draw, fade: false, erase: 0, hl: null, strike: 0, ...more }) as unknown as ElState;

describe("I1: the state really presented (browser part)", () => {
  it("keeps only the sentences already said, the last one being the sentence cut", () => {
    const says = ["Un.", "", "Deux.", null, "Trois.", "Quatre.", "Cinq.", "Pas encore dite."];
    const out = presentedNow(says, 6, []);
    expect(out.dites).toEqual(["Deux.", "Trois.", "Quatre.", "Cinq."]);
    expect(out.dites).toHaveLength(SAID_MAX);
    expect(presentedNow(says, 0, []).dites).toEqual(["Un."]);
    expect(presentedNow(says, -1, []).dites).toEqual(["Un."]);
  });

  it("clips a long sentence and squeezes its spaces", () => {
    const out = presentedNow([`a  b\n${"x".repeat(900)}`], 0, []);
    expect(out.dites[0].startsWith("a b x")).toBe(true);
    expect(out.dites[0]).toHaveLength(400);
  });

  it("names the element being written, else the last one written", () => {
    expect(elementNow([])).toBe("");
    expect(elementNow([el("t1", 1), el("f1", 1)])).toBe("f1");
    expect(elementNow([el("t1", 1), el("f1", 0.4), el("f2", 0)])).toBe("f1");
    // erased, not drawn yet or a question « À toi »: never the element in progress
    expect(elementNow([el("t1", 1), el("f1", 1, { erase: 1 }), el("q", 0.5, { isAsk: true })])).toBe("t1");
    // a label inside a figure counts as the figure
    expect(elementNow([el("t1", 1), el("lab", 0.5, { within: "fig1" })])).toBe("fig1");
  });

  it("carries the question awaited, if any", () => {
    expect(presentedNow(["Un."], 0, [], " Que vaut  delta ? ").question).toBe("Que vaut delta ?");
    expect(presentedNow(["Un."], 0, [], null).question).toBe("");
  });

  it("I3: tells the element being written apart from the last one finished", () => {
    expect(elementsNow([el("t1", 1), el("f1", 0.4)])).toEqual({ writing: "f1", written: "t1" });
    expect(elementsNow([el("t1", 1), el("f1", 1)])).toEqual({ writing: "", written: "f1" });
    const p = presentedNow(["Un."], 0, [el("b13", 1), el("b14", 0.5)]);
    expect([p.en_cours, p.fini]).toEqual(["b14", "b13"]);
  });
});
