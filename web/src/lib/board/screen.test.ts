// S11h: the notebook in full screen: the camera's view fills the screen, the text in progress
// stays out of the zones the floating controls cover, the drag bounds follow.
import { describe, expect, it } from "vitest";

import { clampView, elasticView, READ_SCALE_MAX, ROOM_BOTTOM, ROOM_TOP, screenEdges, screenView, viewBounds, type Insets, tuckedUnderTop } from "./camera";

type Box = [number, number, number, number];
const INSETS: Insets = { top: 60, right: 0, bottom: 120, left: 0 };

/** Screen rectangle (px) where a box of the notebook lands for this full-screen view. */
function onScreen(box: Box, view: Box, screen: [number, number]): Box {
  const s = screen[0] / view[2];
  return [(box[0] - view[0]) * s, (box[1] - view[1]) * s, box[2] * s, box[3] * s];
}
/** The text part of a camera view (between the API's top margin and its subtitle band). */
const textOf = (t: Box): Box => [t[0], t[1] + t[3] * ROOM_TOP, t[2], t[3] * (1 - ROOM_TOP - ROOM_BOTTOM)];

describe("screenView", () => {
  const cases: [string, [number, number]][] = [
    ["laptop 16:9", [1280, 720]],
    ["tall window", [1200, 1100]],
    ["phone landscape", [844, 390]],
    ["ultra wide", [3440, 1440]],
  ];
  const targets: Box[] = [
    [0, 0, 1600, 900],
    [0, 1840, 1600, 900],
    [520, 700, 800, 450], // zoomed on a figure
  ];
  for (const [name, screen] of cases) {
    it(`${name}: the view has the screen's proportions, the text stays uncovered`, () => {
      for (const t of targets) {
        const v = screenView(t, screen, INSETS);
        expect(v[2] / v[3]).toBeCloseTo(screen[0] / screen[1], 6);
        const [x, y, w, h] = onScreen(textOf(t), v, screen);
        expect(y).toBeGreaterThanOrEqual(INSETS.top - 1e-6);
        expect(y + h).toBeLessThanOrEqual(screen[1] - INSETS.bottom + 1e-6);
        expect(x).toBeGreaterThanOrEqual(-1e-6);
        expect(x + w).toBeLessThanOrEqual(screen[0] + 1e-6);
      }
    });
  }

  it("a tall screen: the notebook's width fills the screen, more notebook shows below", () => {
    const v = screenView([0, 0, 1600, 900], [1200, 1100], INSETS);
    expect(v[0]).toBeCloseTo(0);
    expect(v[2]).toBeCloseTo(1600);
    expect(v[3]).toBeGreaterThan(900);
  });

  it("a very wide screen: a comfortable reading width, the paper goes on at the sides", () => {
    const v = screenView([0, 0, 1600, 900], [3440, 1440], INSETS);
    expect(3440 / v[2]).toBeLessThanOrEqual(READ_SCALE_MAX + 1e-9);
    expect(v[0]).toBeLessThan(0); // centred: paper on the left too
    expect(v[0] + v[2] / 2).toBeCloseTo(800);
  });

  it("without a measured screen the target is kept", () => {
    expect(screenView([0, 0, 1600, 900], [0, 0], INSETS)).toEqual([0, 0, 1600, 900]);
  });
});

describe("drag bounds in full screen", () => {
  const screen: [number, number] = [1280, 720];
  const edges = screenEdges(screen, INSETS);
  const v = screenView([0, 0, 1600, 900], screen, INSETS);

  it("the top of the notebook may come just below the top pills, its end above the bar", () => {
    const b = viewBounds(v, 3000, edges);
    expect(b.y[0]).toBeCloseTo(-v[3] * (60 / 720));
    expect(b.y[1]).toBeCloseTo(3000 - v[3] + v[3] * (120 / 720));
    // the live view at the top of the lesson is inside the bounds: no jump when dragging
    clampView(v, 3000, edges).forEach((x, i) => expect(x).toBeCloseTo(v[i], 6));
  });

  it("a wide view is centred across, past the edges it resists", () => {
    const b = viewBounds(v, 3000, edges);
    expect(b.x[0]).toBe(b.x[1]);
    const pulled = elasticView([v[0], b.y[0] - 400, v[2], v[3]], 3000, edges);
    expect(pulled[1]).toBeLessThan(b.y[0]);
    expect(pulled[1]).toBeGreaterThan(b.y[0] - 400);
  });

  it("without edges the bounds are those of before (pages, tests)", () => {
    expect(viewBounds([0, 0, 1600, 900], 3000).y).toEqual([0, 2100]);
    expect(screenEdges([0, 0], INSETS)).toEqual([0, 0]);
  });
});

describe("C3: a card left as a strip behind the top pills", () => {
  // a screen 720 px high showing 1080 notebook px: 2/3 screen px per notebook px
  const view = (y: number): [number, number, number, number] => [0, y, 1920, 1080];
  const card: [number, number, number, number] = [1400, 20, 320, 500]; // bottom at 520
  it("is tucked when the top of the screen cuts it and its end lies behind the pills", () => {
    expect(tuckedUnderTop(card, view(420), 720, 60)).toBe(true); // 67 px left, pills 60 + slack
  });
  it("is not when it is whole, gone, or still readable under the pills", () => {
    expect(tuckedUnderTop(card, view(-90), 720, 60)).toBe(false); // whole
    expect(tuckedUnderTop(card, view(600), 720, 60)).toBe(false); // gone above the screen
    expect(tuckedUnderTop(card, view(200), 720, 60)).toBe(false); // 213 px of it show
    expect(tuckedUnderTop(card, view(420), 0, 60)).toBe(false);
  });
});
