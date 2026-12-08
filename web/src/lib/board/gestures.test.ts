// SN2: the gestures of the pen and of the brush (pure parts).
import { describe, expect, it } from "vitest";
import { CAP_GAP_MS, ERASER_MS, PEN_JUMP_PX, PEN_TRAVEL_MS, capChange, eraserMs, penAt, travelMs, wipedZone } from "./gestures";
import type { Box } from "./prepared";

describe("SN2: the pen glides between two writings", () => {
  it("does not glide for a small move, nor when less animation is asked", () => {
    expect(travelMs(PEN_JUMP_PX)).toBe(0);
    expect(travelMs(800, true)).toBe(0);
  });
  it("glides for a bounded time, longer when it goes farther", () => {
    expect(travelMs(60)).toBe(PEN_TRAVEL_MS.min);
    expect(travelMs(400)).toBeGreaterThan(travelMs(100));
    expect(travelMs(5000)).toBe(PEN_TRAVEL_MS.max);
  });
  it("goes from one place to the other without jumping", () => {
    expect(penAt([0, 0], [100, 50], 0)).toEqual([0, 0]);
    expect(penAt([0, 0], [100, 50], 1)).toEqual([100, 50]);
    expect(penAt([0, 0], [100, 50], 2)).toEqual([100, 50]);
    const [x, y] = penAt([0, 0], [100, 50], 0.5);
    expect(x).toBeGreaterThan(50);
    expect(x).toBeLessThan(100);
    expect(y).toBeCloseTo(x / 2);
  });
});

describe("SN2: the brush", () => {
  const before = new Map<string, Box>([["a", [10, 10, 100, 20]], ["b", [50, 40, 200, 30]], ["c", [0, 100, 40, 40]]]);
  it("wipes the union of what a step back removes", () => {
    expect(wipedZone(before, new Set(["a"]), true)).toEqual([0, 40, 250, 100]);
    expect(wipedZone(before, new Set(["a", "c"]), true)).toEqual([50, 40, 200, 30]);
  });
  it("does nothing when the lesson goes on or when nothing went away", () => {
    expect(wipedZone(before, new Set(["a"]), false)).toBeNull();
    expect(wipedZone(before, new Set(["a", "b", "c"]), true)).toBeNull();
  });
  it("lasts 0.6 to 0.9 s, much less when less animation is asked", () => {
    expect(ERASER_MS).toBeGreaterThanOrEqual(600);
    expect(ERASER_MS).toBeLessThanOrEqual(900);
    expect(eraserMs(true)).toBeLessThan(200);
  });
});

describe("SN2: the cap noise", () => {
  it("only when the colour really changes, and not too often", () => {
    expect(capChange("#1A77B2", "#008343", CAP_GAP_MS)).toBe(true);
    expect(capChange("#1A77B2", "#1a77b2", 9999)).toBe(false);
    expect(capChange(null, "#008343", 9999)).toBe(false);
    expect(capChange("#1A77B2", null, 9999)).toBe(false);
    expect(capChange("#1A77B2", "#008343", CAP_GAP_MS - 1)).toBe(false);
  });
});

describe("SN2: colour of the pen and cap noise", () => {
  it("reads the colour of the ink being written, and stays silent without a sound context", async () => {
    const { FeltSound, penColor } = await import("@/lib/lesson/felt");
    const el = (draw: number, color?: string, fade = false) => ({ draw, fade, isAsk: false, erase: 0, el: { type: "text", text: "a", color } });
    const st = (els: unknown[]) => ({ els }) as unknown as Parameters<typeof penColor>[0];
    expect(penColor(st([el(1, "#008343"), el(0.4, "#1A77B2")]))).toBe("#1A77B2");
    expect(penColor(st([el(0.4)]))).toBe("default");
    expect(penColor(st([el(1, "#008343"), el(0.5, "#1A77B2", true)]))).toBeNull();
    expect(() => new FeltSound().cap(0.01)).not.toThrow();
  });
});
