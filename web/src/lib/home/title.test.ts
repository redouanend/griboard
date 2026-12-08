import { describe, expect, it } from "vitest";

import { revealRows, TITLE, TITLE_PX, TITLE_WAIT_MS, titleFrame, titlePx, titleRows, UNDERLINE_MS, wrapTitle, writeMs } from "./title";

const measure = (s: string) => s.length * 10;

describe("S14: the title written with the felt pen", () => {
  it("the text first, then the underline, then done", () => {
    const n = TITLE.length;
    const w = writeMs(n);
    expect(w).toBeGreaterThan(1500);
    expect(w).toBeLessThan(3500);
    expect(titleFrame(0, n)).toEqual({ write: 0, underline: 0, done: false });
    expect(titleFrame(TITLE_WAIT_MS + w / 2, n).write).toBeCloseTo(0.5);
    expect(titleFrame(TITLE_WAIT_MS + w / 2, n).underline).toBe(0);
    const mid = titleFrame(TITLE_WAIT_MS + w + UNDERLINE_MS / 2, n);
    expect(mid.write).toBe(1);
    expect(mid.underline).toBeCloseTo(0.5);
    expect(mid.done).toBe(false);
    expect(titleFrame(TITLE_WAIT_MS + w + UNDERLINE_MS, n).done).toBe(true);
  });

  it("font size between the phone and the desktop sizes", () => {
    expect(titlePx(320)).toBe(TITLE_PX.min);
    expect(titlePx(840)).toBe(TITLE_PX.max);
    expect(titlePx(600)).toBeGreaterThan(TITLE_PX.min);
  });

  it("one line when it fits, several on a phone, « ? » never alone", () => {
    expect(wrapTitle(TITLE, 1000, measure)).toHaveLength(1);
    const lines = wrapTitle(TITLE, 200, measure);
    expect(lines.length).toBeGreaterThan(1);
    expect(lines.at(-1)).toMatch(/apprendre \?$/);
    expect(lines.join(" ").replace(/ /g, " ")).toBe(TITLE);
  });

  it("rows centred; the reveal goes row after row with the pen at the end of the ink", () => {
    const { rows, height } = titleRows(TITLE, 200, 40, measure);
    expect(rows.every((r) => Math.abs(r.x + r.w / 2 - 100) < 0.01)).toBe(true);
    expect(height).toBeGreaterThan(rows.length * 40);
    expect(revealRows(rows, 0)).toEqual({ shown: rows.map(() => 0), tip: null });
    const part = revealRows(rows, 0.75);
    expect(part.shown[0]).toBe(rows[0].w);
    expect(part.shown.at(-1)).toBeGreaterThan(0);
    expect(part.shown.at(-1)).toBeLessThan(rows.at(-1)!.w);
    expect(part.tip).toEqual([rows.at(-1)!.x + part.shown.at(-1)!, rows.at(-1)!.base]);
    expect(revealRows(rows, 1)).toEqual({ shown: rows.map((r) => r.w), tip: null });
  });
});
