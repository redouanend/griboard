import { describe, expect, it } from "vitest";
import type { Block } from "@/lib/board/prepared";
import type { ElState } from "@/lib/board/state";
import { boardItems, pointedBlocks, pointTimes, POINT_MIN_MS, spokenMs } from "./pointing";

const el = (id: string, e: Record<string, unknown>, more: Partial<ElState> = {}): ElState =>
  ({ id, el: { id, ...e }, isAsk: false, board: 0, order: 0, seg: 0, draw: 1, fade: false, erase: 0, hl: null, ...more }) as unknown as ElState;

const ELS = [
  el("t1", { type: "text", text: "Volume   d'un cône" }),
  el("f1", { type: "math", tex: "V = \\frac{1}{3} \\pi r^2 h" }),
  el("fig", { type: "figure", w: 300, h: 200 }),
  el("lab", { type: "text", text: "h", in: "fig" }),
  el("later", { type: "math", tex: "x" }, { draw: 0 }),
  el("q", { type: "text", text: "À toi" }, { isAsk: true }),
];

describe("S13v: the board sent with an intervention", () => {
  it("lists what is drawn: id, type, short text; a figure gets the texts drawn in it", () => {
    expect(boardItems(ELS)).toEqual([
      { id: "t1", type: "texte", texte: "Volume d'un cône" },
      { id: "f1", type: "formule", texte: "V = \\frac{1}{3} \\pi r^2 h" },
      { id: "fig", type: "figure", texte: "h" },
    ]);
  });
  it("keeps the 40 most recent, texts cut at 160", () => {
    const many = Array.from({ length: 50 }, (_, i) => el(`e${i}`, { type: "text", text: "a".repeat(300) }));
    const out = boardItems(many);
    expect(out).toHaveLength(40);
    expect(out[0].id).toBe("e10");
    expect(out[0].texte).toHaveLength(160);
  });
});

describe("S13v: the elements pointed at while the tutor answers", () => {
  const blocks: Block[] = [
    { id: "f1", kind: "text", box: [0, 400, 300, 60] },
    { id: "fig", kind: "figure", box: [600, 100, 300, 200] },
  ];
  it("an element inside a figure is its figure; unknown ids dropped, each block once", () => {
    expect(pointedBlocks(["lab", "nope", "f1", "fig"], ELS, blocks).map((b) => b.id)).toEqual(["fig", "f1"]);
  });
  it("moves evenly through the answer, at least POINT_MIN_MS on each", () => {
    expect(pointTimes(1, 5000)).toEqual([0]);
    expect(pointTimes(2, 6000)).toEqual([0, 3000]);
    expect(pointTimes(3, 1000)).toEqual([0, POINT_MIN_MS, 2 * POINT_MIN_MS]);
    expect(spokenMs("un deux trois quatre cinq six sept huit neuf dix onze douze treize")).toBe(5000);
  });
});
