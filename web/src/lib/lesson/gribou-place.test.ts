import { describe, expect, it } from "vitest";

import { EDGE, GAP, gribouSpot, type Rect } from "./gribou-place";

const SCREEN: Rect = { x: 0, y: 0, w: 1280, h: 720 };
const PHONE: Rect = { x: 0, y: 0, w: 390, h: 760 };
const SIZE = 74;
const BAR: Rect = { x: 260, y: 560, w: 760, h: 56 }; // the answer bar
const SUBTITLE: Rect = { x: 200, y: 630, w: 880, h: 40 };
const PILL: Rect = { x: 1000, y: 660, w: 270, h: 48 };
const HARD = [BAR, SUBTITLE, PILL];

const overlaps = (a: Rect, b: Rect) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
const square = (s: { x: number; y: number }): Rect => ({ x: s.x, y: s.y, w: SIZE, h: SIZE });

describe("S13h: Gribou joins the « À toi » box", () => {
  it("stands on the right of the box, its middle on the box's middle", () => {
    const box = { x: 300, y: 300, w: 500, h: 120 };
    const s = gribouSpot(box, SIZE, SCREEN, HARD)!;
    expect(s.side).toBe("droite");
    expect(s.x).toBe(box.x + box.w + GAP);
    expect(s.y + SIZE / 2).toBe(box.y + box.h / 2);
  });

  it("on the left when the box touches the right edge", () => {
    const box = { x: 700, y: 200, w: 560, h: 120 };
    expect(gribouSpot(box, SIZE, SCREEN, HARD)!.side).toBe("gauche");
  });

  it("phone, a box as wide as the screen: above, else below; never on the box nor the bar", () => {
    const box = { x: 12, y: 300, w: 366, h: 140 };
    const above = gribouSpot(box, SIZE, PHONE, [])!;
    expect(above.side).toBe("dessus");
    expect(above.y + SIZE).toBe(box.y - GAP);
    expect(above.x + SIZE).toBeLessThanOrEqual(box.x + box.w); // at the right end of the box
    const top = { ...box, y: 20 }; // no room above
    const below = gribouSpot(top, SIZE, PHONE, [])!;
    expect(below.side).toBe("dessous");
    for (const b of [box, top]) {
      const s = gribouSpot(b, SIZE, PHONE, [])!;
      expect(overlaps(square(s), b)).toBe(false);
      expect(s.x).toBeGreaterThanOrEqual(EDGE);
    }
  });

  it("never covers the subtitle, the bar or the controls", () => {
    const box = { x: 330, y: 470, w: 620, h: 80 }; // just above the bar, right of it the pill
    const s = gribouSpot(box, SIZE, SCREEN, HARD)!;
    for (const h of [...HARD, box]) expect(overlaps(square(s), h)).toBe(false);
  });

  it("keeps clear of the text on the board if it can, else only of the interface", () => {
    const box = { x: 300, y: 300, w: 500, h: 120 };
    const text = { x: 810, y: 280, w: 300, h: 160 }; // a figure on the right
    const s = gribouSpot(box, SIZE, SCREEN, HARD, [text])!;
    expect(s.side).toBe("gauche");
    const everywhere = [{ x: 0, y: 0, w: 1280, h: 720 }];
    expect(gribouSpot(box, SIZE, SCREEN, HARD, everywhere)!.side).toBe("droite");
  });

  it("no room anywhere, or the box off screen: it stays in its corner", () => {
    const full = { x: 4, y: 4, w: 1272, h: 712 };
    expect(gribouSpot(full, SIZE, SCREEN, [])).toBeNull();
    expect(gribouSpot({ x: 300, y: 900, w: 400, h: 100 }, SIZE, SCREEN, [])).toBeNull();
  });

  it("follows the box when the camera moves", () => {
    const box = { x: 300, y: 300, w: 500, h: 120 };
    const a = gribouSpot(box, SIZE, SCREEN, HARD)!;
    const b = gribouSpot({ ...box, y: box.y - 100 }, SIZE, SCREEN, HARD)!;
    expect(b.side).toBe(a.side);
    expect(a.y - b.y).toBe(100);
  });
});
