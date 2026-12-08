// SN2: a figure is built step by step (axes, curves, points, labels), in a bounded time.
import { describe, expect, it } from "vitest";
import { ACTIVE, FIGURE_BUILD_MAX_S, FIGURE_STAGE_S, splitBeat, stageFigure, type Action, type Timed } from "./timing";

const draw = (el: Record<string, unknown>, fade = true): Action => ({ do: "draw", el, ...(fade ? { fade } : {}) }) as unknown as Action;
const FIG: Action[] = [
  draw({ type: "figure", id: "f", w: 300, h: 200 }, false),
  draw({ type: "text", id: "lb", text: "S", in: "f", at: { center: [5, 5] } }),
  draw({ type: "dot", id: "d", x: 1, y: 1, in: "f" }),
  draw({ type: "curve", id: "c", axes: "ax", fn: "x^2", in: "f" }),
  draw({ type: "axes", id: "ax", x: 0, y: 0, w: 200, h: 150, xr: [0, 4], yr: [0, 9], in: "f" }),
  draw({ type: "text", id: "t", text: "La parabole monte de plus en plus vite." }, false),
];
const byId = (timed: Timed[]) => Object.fromEntries(timed.map((t) => [(t.act as { el: { id: string } }).el.id, t]));

describe("SN2: figures step by step", () => {
  it("draws the axes, then the curve, the points, at last the labels, whatever the written order", () => {
    const t = byId(splitBeat(FIG, 12));
    expect(t.ax.t0).toBeLessThan(t.c.t0);
    expect(t.c.t0).toBeLessThan(t.d.t0);
    expect(t.d.t0).toBeLessThan(t.lb.t0);
    expect(t.c.t0).toBeCloseTo(t.ax.t1);
    expect(t.lb.t0).toBeCloseTo(t.d.t1);
  });

  it("keeps the same actions, the same start and the slots of everything else", () => {
    const flat = splitBeat(FIG, 12, false);
    const staged = splitBeat(FIG, 12);
    expect(staged.map((t) => t.act)).toEqual(flat.map((t) => t.act));
    expect(staged[0]).toEqual(flat[0]);
    expect(staged[5]).toEqual(flat[5]);
    expect(Math.min(...staged.slice(1, 5).map((t) => t.t0))).toBe(flat[1].t0);
  });

  it("is bounded: never longer than FIGURE_BUILD_MAX_S, never past the active part of the beat", () => {
    for (const dur of [1, 3, 12, 60]) {
      const staged = splitBeat(FIG, dur).slice(1, 5);
      const flat = splitBeat(FIG, dur, false)[1];
      const start = Math.min(...staged.map((t) => t.t0));
      const end = Math.max(...staged.map((t) => t.t1));
      expect(end - start).toBeLessThanOrEqual(Math.max(flat.t1 - flat.t0, Math.min(FIGURE_BUILD_MAX_S, 4 * FIGURE_STAGE_S)) + 1e-9);
      expect(end).toBeLessThanOrEqual(Math.max(flat.t1, dur * ACTIVE) + 1e-9);
    }
  });

  it("leaves alone a figure made of one kind of drawing, or of one drawing", () => {
    const run: Timed[] = [0, 1].map((i) => ({ act: draw({ type: "circle", id: `c${i}`, in: "f" }), t0: 1, t1: 2 }));
    stageFigure(run, 10);
    expect(run.map((t) => [t.t0, t.t1])).toEqual([[1, 2], [1, 2]]);
    const one: Timed[] = [{ act: draw({ type: "axes", id: "a", in: "f" }), t0: 1, t1: 2 }];
    stageFigure(one, 10);
    expect(one[0]).toMatchObject({ t0: 1, t1: 2 });
  });
});
