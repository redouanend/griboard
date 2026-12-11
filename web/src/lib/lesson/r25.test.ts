// R25 (test of 11/12): « recommence la vallée » plays the element named again in place, and the
// « Petite pause » card never shows while an answer is awaited.
import { describe, expect, it } from "vitest";
import { CONFIRM, CONFIRM_TEXT, matchOrder, needsApi, redrawTarget, type RedrawEl } from "./orders";
import { pauseCardShown, type PauseState } from "./pause";
import { SITUATIONS } from "./tutors";

const el = (id: string, seg: number, e: Record<string, unknown>, more: Partial<RedrawEl> = {}): RedrawEl => ({ id, seg, draw: 1, erase: 0, order: seg, el: { id, ...e }, ...more });

describe("R25: « recommence <élément> »", () => {
  it("is a direct order, played without the API when the element is on the board", () => {
    expect(matchOrder("Recommence la vallée")).toEqual({ ordre: "redessiner", cible: "vallee" });
    expect(needsApi({ ordre: "redessiner", cible: "vallee" })).toBe(false);
    expect(matchOrder("Pourquoi on recommence ?")).toBeNull();
    expect(matchOrder("Refais-le autrement")).toBeNull();
    expect(CONFIRM.redessiner).toBe("recommence");
    expect(SITUATIONS).toContain("recommence");
    expect(CONFIRM_TEXT.redessiner).not.toMatch(/sport/i);
  });

  const board: RedrawEl[] = [
    el("section:s1:0", 0, { type: "text", text: "1. Une bille dans un bol" }),
    el("t1", 1, { type: "text", text: "La pente de la vallée est nulle en bas." }),
    el("n1", 2, { type: "note", title: "La vallée", lines: ["Une parabole en U."] }),
    el("f1", 3, { type: "figure" }),
    el("c1", 3, { type: "path", in: "f1" }),
    el("lab", 4, { type: "text", text: "minimum", at: { near: "c1" } }),
    el("section:s2:0", 5, { type: "text", text: "2. La dérivée" }),
    el("t2", 6, { type: "text", text: "On dérive." }),
  ];
  const stepOf = (k: number) => (k < 5 ? "s1" : "s2");

  it("finds the element named: its title first, else the latest text that names it", () => {
    expect(redrawTarget(board, [], "vallee", stepOf)).toEqual({ id: "n1", from: 2, to: 2 });
    expect(redrawTarget(board, ["n1"], "vallee", stepOf)).toEqual({ id: "t1", from: 1, to: 1 }); // erased: not there
    expect(redrawTarget(board, [], "pente", stepOf)).toEqual({ id: "t1", from: 1, to: 1 });
  });

  it("plays a figure with its labels, and a section title with its step", () => {
    expect(redrawTarget(board, [], "minimum", stepOf)).toEqual({ id: "lab", from: 3, to: 4 });
    expect(redrawTarget(board, [], "schema", stepOf)).toEqual({ id: "f1", from: 3, to: 4 });
    expect(redrawTarget(board, [], "derivee", stepOf)).toEqual({ id: "section:s2:0", from: 5, to: 6 });
  });

  it("finds nothing for a word not on the board (the step is played again instead)", () => {
    expect(redrawTarget(board, [], "tableau de valeurs", stepOf)).toBeNull();
    expect(redrawTarget(board, [], "", stepOf)).toBeNull();
  });
});

describe("R25: no « Petite pause » while an answer is awaited", () => {
  const base: PauseState = {
    cahier: true, started: true, paused: true, follow: true, barOpen: false, panel: false, waiting: false,
    stopped: false, fullNotebook: false, touring: false, hand: "", asking: false, pending: "",
  };
  it("shows for a pause of the student's own", () => {
    expect(pauseCardShown(base)).toBe(true);
  });
  it("never while /bloc or /intervention prepares the answer (« Encore plus simple »)", () => {
    expect(pauseCardShown({ ...base, busy: true })).toBe(false);
  });
});
