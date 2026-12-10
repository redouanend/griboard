// SG1: the rules of Gribou's own acts (how often, when, where it never stands).
import { describe, expect, it } from "vitest";

import { PEEK_EVERY_S, PEEK_FIRST_S, PEEK_SHOWN, WALK_GAP_S, allows, circleSpot, isBig, mayCircle, mayPeek, mayWalk, nextPeekAt, peekSpot, waitPose, walkSpot } from "./gribou-anim";
import { overlaps, type Rect } from "./gribou-place";

const area: Rect = { x: 0, y: 0, w: 1280, h: 720 };
const base = { level: "anime" as const, reduced: false, now: 100, dueAt: 90, betweenSentences: true, writesFormula: false, busy: false };

describe("how often Gribou peeks", () => {
  it("one peek every 1 to 2 min at most, the first one 20 to 35 s into the lesson", () => {
    expect(PEEK_EVERY_S).toEqual([60, 120]);
    for (const r of [0, 0.5, 0.999]) {
      expect(nextPeekAt(10, r) - 10).toBeGreaterThanOrEqual(60);
      expect(nextPeekAt(10, r) - 10).toBeLessThanOrEqual(120);
      expect(nextPeekAt(0, r, true)).toBeGreaterThanOrEqual(PEEK_FIRST_S[0]);
      expect(nextPeekAt(0, r, true)).toBeLessThanOrEqual(PEEK_FIRST_S[1]);
    }
  });
  it("only when due, between two sentences, never while a formula is written nor while it is busy", () => {
    expect(mayPeek(base)).toBe(true);
    expect(mayPeek({ ...base, now: 89 })).toBe(false);
    expect(mayPeek({ ...base, dueAt: null })).toBe(false);
    expect(mayPeek({ ...base, betweenSentences: false })).toBe(false);
    expect(mayPeek({ ...base, writesFormula: true })).toBe(false);
    expect(mayPeek({ ...base, busy: true })).toBe(false);
  });
  it("reduced motion, « discret » and « caché »: no peek, walk nor traced loop; a still pose while waiting", () => {
    expect(mayPeek({ ...base, reduced: true })).toBe(false);
    expect(mayPeek({ ...base, level: "discret" })).toBe(false);
    expect(mayPeek({ ...base, level: "cache" })).toBe(false);
    for (const act of ["peek", "walk", "circle"] as const) expect(allows("anime", true, act)).toBe(false);
    expect(allows("anime", true, "wait")).toBe(true);
    expect(allows("discret", false, "wait")).toBe(true);
    expect(allows("cache", false, "wait")).toBe(false);
  });
  it("walks are spaced, a loop is traced with it once per step at most", () => {
    const w = { level: "anime" as const, reduced: false, busy: false };
    expect(mayWalk({ ...w, now: 50, lastAt: null })).toBe(true);
    expect(mayWalk({ ...w, now: 50, lastAt: 50 - WALK_GAP_S + 1 })).toBe(false);
    expect(mayWalk({ ...w, now: 50, lastAt: 50 - WALK_GAP_S })).toBe(true);
    expect(mayWalk({ ...w, busy: true, now: 50, lastAt: null })).toBe(false);
    expect(mayCircle({ ...w, stepId: "s1", done: new Set() })).toBe(true);
    expect(mayCircle({ ...w, stepId: "s1", done: new Set(["s1"]) })).toBe(false);
    expect(mayCircle({ ...w, stepId: "s2", done: new Set(["s1"]) })).toBe(true);
    expect(mayCircle({ ...w, reduced: true, stepId: "s2", done: new Set() })).toBe(false);
  });
  it("its visit sometimes bigger; G2: while waiting, it scratches its head", () => {
    expect([0, 1, 2, 3, 4].map(isBig)).toEqual([false, true, false, false, true]);
    expect([0, 1, 2, 3].map(waitPose)).toEqual(["scratch", "scratch", "scratch", "scratch"]);
  });
});

describe("where Gribou never stands", () => {
  const size = 74;
  const seen = (p: { x: number; y: number }): Rect => ({ x: Math.max(0, p.x), y: p.y, w: Math.min(p.x + size, area.w) - Math.max(0, p.x), h: size });
  it("its head leans in from an edge: only a part of it shows, out of the screen before and after", () => {
    const p = peekSpot(area, size, [])!;
    expect(p.edge).toBe("gauche");
    expect(seen(p).w).toBeCloseTo(size * PEEK_SHOWN);
    expect(p.from + size).toBeLessThan(0);
    const r = peekSpot(area, size, [], "droite")!;
    expect(r.edge).toBe("droite");
    expect(r.from).toBeGreaterThan(area.w);
  });
  it("never over the interface nor the text: another height, the other edge, else no peek", () => {
    const text: Rect = { x: 0, y: 250, w: 600, h: 120 }; // written against the left edge
    const p = peekSpot(area, size, [text])!;
    expect(overlaps(seen(p), text)).toBe(false);
    const left: Rect = { x: 0, y: 0, w: 100, h: 720 };
    expect(peekSpot(area, size, [left])!.edge).toBe("droite");
    expect(peekSpot(area, size, [left, { x: 1180, y: 0, w: 100, h: 720 }])).toBeNull();
  });
  it("walks to beside the element shown, never on a text, the subtitle nor a pill; no place: no walk", () => {
    const target: Rect = { x: 300, y: 300, w: 200, h: 40 };
    const s = walkSpot(target, size, area, [])!;
    expect(s.side).toBe("droite");
    const right: Rect = { x: 500, y: 250, w: 400, h: 140 };
    const l = walkSpot(target, size, area, [right])!;
    expect(l.side).toBe("gauche");
    expect(overlaps({ x: l.x, y: l.y, w: size, h: size }, target)).toBe(false);
    const around: Rect[] = [{ x: 0, y: 0, w: 1280, h: 295 }, { x: 0, y: 345, w: 1280, h: 375 }, { x: 0, y: 0, w: 295, h: 720 }, { x: 505, y: 0, w: 775, h: 720 }];
    expect(walkSpot(target, size, area, around)).toBeNull(); // text all around
    // the figure the element is a part of is no obstacle
    expect(walkSpot(target, size, area, [{ x: 100, y: 100, w: 900, h: 500 }])!.side).toBe("droite");
  });
  it("beside a traced loop: the circled piece does not count, its neighbours do", () => {
    const loop: Rect = { x: 350, y: 510, w: 56, h: 72 };
    const line: Rect = { x: 130, y: 530, w: 220, h: 36 }; // « Cherche : » on its left
    const circled: Rect = { x: 360, y: 520, w: 36, h: 52 };
    const after: Rect = { x: 410, y: 530, w: 100, h: 36 }; // « quand h = 2 » on its right
    const s = circleSpot(loop, 64, area, [], [line, circled, after])!;
    expect(["dessus", "dessous"]).toContain(s.side);
    for (const r of [line, after, loop]) expect(overlaps({ x: s.x, y: s.y, w: 64, h: 64 }, r)).toBe(false);
    expect(circleSpot(loop, 64, area, [{ x: 0, y: 0, w: 1280, h: 720 }], [])).toBeNull();
  });
});
