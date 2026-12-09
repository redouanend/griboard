import { describe, expect, it } from "vitest";

import { MAX_AMPLITUDE, ROUGH_MARGIN, SHORT_RUN, maxDeviation, roughD, roughWidth, seedOf } from "./rough";
import { arcPoints, dimensionLines, shapeParts, waveRows } from "./shapes";
import type { Element } from "./state";

type Pt = [number, number];
const square: Pt[] = [[100, 100], [300, 100], [300, 300], [100, 300]];
const line: Pt[] = [[0, 0], [400, 50]];

describe("hand-drawn stroke", () => {
  it("is deterministic: same seed, same path", () => {
    const a = roughD(square, true, seedOf("cone"), 1);
    expect(roughD(square, true, seedOf("cone"), 1)).toBe(a);
    expect(roughD(square, true, seedOf("pont"), 1)).not.toBe(a);
  });

  it("stays within the validator's margin", () => {
    for (const id of ["a", "b", "truss", "water", "x9"]) {
      // open line: the wobble only; closed square: overshoots at the corners too
      expect(maxDeviation(line, roughD(line, false, seedOf(id), 1))).toBeLessThanOrEqual(MAX_AMPLITUDE + 1e-6);
      const ring = [...square, square[0]];
      expect(maxDeviation(ring, roughD(square, true, seedOf(id), 1))).toBeLessThanOrEqual(ROUGH_MARGIN + 1e-6);
    }
    // overshoot past a corner, along the edge: within the margin added to the ink
    const d = roughD(square, true, seedOf("corner"), 1);
    const xs = [...d.matchAll(/[ML](-?[\d.]+) (-?[\d.]+)/g)].map((m) => Number(m[1]));
    expect(Math.min(...xs)).toBeGreaterThanOrEqual(100 - ROUGH_MARGIN - MAX_AMPLITUDE);
    expect(Math.max(...xs)).toBeLessThanOrEqual(300 + ROUGH_MARGIN + MAX_AMPLITUDE);
  });

  it("splits at corners and overshoots them, not along smooth curves", () => {
    expect(roughD(square, true, 1, 1).match(/M/g)!.length).toBe(4);
    const circle: Pt[] = Array.from({ length: 48 }, (_, i) => [Math.cos((i * Math.PI) / 24) * 50, Math.sin((i * Math.PI) / 24) * 50]);
    expect(roughD(circle, true, 1, 1).match(/M/g)!.length).toBe(1);
  });

  it("keeps a small circle round (no polygon of 7 or 8 sides)", () => {
    for (const r of [6, 15, 30, 200]) {
      const circle: Pt[] = Array.from({ length: 48 }, (_, i) => [Math.cos((i * Math.PI) / 24) * r, Math.sin((i * Math.PI) / 24) * r]);
      const pts = [...roughD(circle, true, 3, 1).matchAll(/[ML](-?[\d.]+) (-?[\d.]+)/g)].map((m) => [Number(m[1]), Number(m[2])]);
      expect(pts.length).toBeGreaterThanOrEqual(48);
      // the chord between two samples stays close to the circle (a polygon's sag would not)
      for (let i = 1; i < pts.length; i++) {
        const mx = (pts[i][0] + pts[i - 1][0]) / 2, my = (pts[i][1] + pts[i - 1][1]) / 2; // prettier-ignore
        expect(Math.abs(Math.hypot(mx, my) - r)).toBeLessThan(2.2); // wobble (1.5) + overshoot, no sag
      }
    }
  });

  it("L3: leaves a short run straight (a minus sign, a small arrow head), not the long ones", () => {
    // a "−" of 10 px: no chevron
    expect(roughD([[0, 0], [10, 0]], false, seedOf("moins"), 1)).toBe("M0 0L10 0");
    // a small V arrow head: neither wobble nor overshoot past its tip
    const v: Pt[] = [[0, 0], [8, 4], [0, 8]];
    expect(roughD(v, false, seedOf("tete"), 1)).toBe("M0 0L8 4M8 4L0 8");
    // a short side next to a long one: only the short one stays straight
    const d = roughD([[0, 0], [10, 0], [10, 200]], false, seedOf("mixte"), 1);
    const runs = d.split("M").filter(Boolean);
    expect(runs[0]).toBe("0 0L10 0");
    expect(runs[1].split("L").length).toBeGreaterThan(10);
    expect(SHORT_RUN).toBeLessThanOrEqual(30);
  });

  it("intensity 0 is the plain polyline, width varies a little", () => {
    expect(roughD(line, false, 7, 0)).toBe("M0 0L400 50");
    expect(roughWidth(3, 7, 0)).toBe(3);
    const w = roughWidth(3, 7, 1);
    expect(Math.abs(w - 3)).toBeLessThanOrEqual(0.36 + 1e-9);
  });
});

describe("new primitives", () => {
  it("dimension: offset main line and extension lines", () => {
    const lines = dimensionLines(0, 0, 100, 0, 20);
    expect(lines[0]).toEqual([[0, -20], [100, -20]]);
    expect(lines).toHaveLength(3);
    expect(dimensionLines(0, 0, 0, 100, 0)).toHaveLength(1);
  });

  it("waves, arcs and force arrows", () => {
    const rows = waveRows(0, 100, 200, 3, 5, 40, 12);
    expect(rows).toHaveLength(3);
    for (const p of rows[1]) expect(Math.abs(p[1] - 112)).toBeLessThanOrEqual(5 + 1e-9);
    const arc = arcPoints(0, 0, 10, 0, 90);
    expect(arc[0][0]).toBeCloseTo(10);
    expect(arc[arc.length - 1][1]).toBeCloseTo(10);
    const parts = shapeParts({ type: "arrow", id: "p", x1: 0, y1: 0, x2: 0, y2: 80, style: "force", width: 5 } as Element, {}, () => undefined);
    expect(parts.some((p) => p.solid && p.fill === "p")).toBe(true);
    const water = shapeParts({ type: "polygon", id: "w", points: [[0, 0], [10, 0], [5, 10]], fill: "#6FA8DC", fill2: "#2F6FD0" } as Element, {}, () => undefined);
    expect(water.find((p) => p.fill)?.fill2).toBe("w");
    const guide = shapeParts({ type: "guide", id: "g", x1: 0, y1: 0, x2: 50, y2: 0 } as Element, {}, () => undefined);
    expect(guide[0].dots).toBe(true);
  });
});
