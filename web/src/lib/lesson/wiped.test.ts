import { describe, expect, it } from "vitest";
import type { BoardState, ElState, MarkState } from "@/lib/board/state";
import { readErase, wipedBoard } from "./wiped";

const el = (id: string, within?: string): ElState =>
  ({ id, el: { type: "math", ...(within ? { in: within } : {}) }, isAsk: false, board: 0, order: 0, seg: 0, draw: 1, fade: false, erase: 0, hl: null, strike: 0 }) as unknown as ElState;
const board = (els: ElState[], marks: string[] = []): BoardState =>
  ({ board: 0, seg: 0, say: "", time: 0, values: {}, env: {}, moving: false, els, marks: marks.map((t) => ({ key: t, act: {}, target: t, p: 1 }) as unknown as MarkState) }) as BoardState;

describe("I3: what the tutor says it erases is erased", () => {
  it("reads the ids of the decision strictly", () => {
    expect(readErase(["b14", "b14", 3, "", "x".repeat(61)])).toEqual(["b14"]);
    expect(readErase(null)).toEqual([]);
  });

  it("takes the elements off the board, with what is drawn inside a figure and their marks", () => {
    const st = board([el("b13"), el("b14"), el("fig"), el("lab", "fig")], ["b14", "b13"]);
    const out = wipedBoard(st, ["b14", "fig"]);
    expect(out.els.map((e) => e.id)).toEqual(["b13"]);
    expect(out.marks.map((m) => m.target)).toEqual(["b13"]);
    expect(wipedBoard(st, [])).toBe(st);
    expect(wipedBoard(st, ["absent"])).toBe(st);
  });
});
