import { describe, expect, it } from "vitest";

import { keepText, NARROW_MIN_W, narrowView, stepTexts, uncut } from "./cadrage";
import { cameraShots } from "./camera";
import type { Block, Box, Cahier } from "./prepared";
import type { Segment } from "./timing";

// the cahier columns of the API: text 24..648, figures 672..1232
const FIG: Box = [672, 300, 560, 400];
// zoom_view of the API on that figure (x 1.4): 1143 wide, centred on it, the text cut at x 381
const ZOOM: Box = [380.57, 213.14, 1142.86, 642.86];
const whole = (v: Box, b: Box) => b[0] >= v[0] - 0.01 && b[0] + b[2] <= v[0] + v[2] + 0.01 && b[1] >= v[1] - 0.01 && b[1] + b[3] <= v[1] + v[3] + 0.01;
const cut = (v: Box, b: Box) => (b[0] < v[0] && b[0] + b[2] > v[0]) || (b[0] < v[0] + v[2] && b[0] + b[2] > v[0] + v[2]);

describe("M5: the camera on a figure keeps the text of its step", () => {
  it("the text block of the step and the figure both whole when they fit", () => {
    const text: Box = [24, 320, 624, 140];
    const blocks: Block[] = [{ id: "t1", kind: "text", box: text }];
    expect(cut(ZOOM, text)).toBe(true); // the trial: the text cut at the left edge
    const v = keepText(ZOOM, FIG, [text], blocks);
    expect(whole(v, text) && whole(v, FIG)).toBe(true);
    expect(v[2]).toBeLessThanOrEqual(1600); // never wider than the page
    expect(v[2]).toBeGreaterThanOrEqual(ZOOM[2]); // never closer than the API's view
    expect(v[2] / v[3]).toBeCloseTo(16 / 9);
  });

  it("a text too tall to fit: the figure framed without a block cut in the middle", () => {
    const tall: Box = [24, 0, 624, 1400];
    const v = keepText(ZOOM, FIG, [tall], [{ id: "t1", kind: "text", box: tall }]);
    expect(whole(v, FIG)).toBe(true);
    expect(cut(v, tall)).toBe(false);
    expect(v[2]).toBeCloseTo(ZOOM[2]); // the same zoom, moved sideways
  });

  it("a view that cuts nothing is unchanged", () => {
    expect(uncut(ZOOM, FIG, [[700, 0, 100, 50]])).toEqual(ZOOM);
    expect(keepText(ZOOM, FIG, [], [])).toEqual(ZOOM);
  });

  it("only the texts the step has written so far, in the text column", () => {
    const seg = (stepId: string, ids: [string, string | null][]): Segment =>
      ({ step: 0, stepId, kind: "beat", index: 0, say: "", dur: 2, acts: ids.map(([id, inn], k) => ({ act: { do: "draw", el: { type: "text", id, text: "x", in: inn } }, t0: k * 0.1 })) }) as unknown as Segment;
    const lesson = [seg("s1", [["a", null]]), seg("s2", [["b", null], ["lbl", "fig"]]), seg("s2", [["c", null]])];
    const blocks: Block[] = ["a", "b", "c"].map((id, k) => ({ id, kind: "text", box: [24, k * 100, 600, 80] as Box }));
    expect(stepTexts(lesson, 1, blocks)).toEqual([[24, 100, 600, 80]]);
    expect(stepTexts(lesson, 2, blocks)).toHaveLength(2);
  });

  it("cameraShots uses it for a zoomed beat only", () => {
    const text: Box = [24, 320, 624, 140];
    const lesson = [
      { step: 0, stepId: "s1", kind: "beat", index: 0, say: "", dur: 2, acts: [{ act: { do: "draw", el: { type: "text", id: "t1", text: "x" } }, t0: 0 }] },
      { step: 0, stepId: "s1", kind: "beat", index: 1, say: "", dur: 2, acts: [] },
    ] as unknown as Segment[];
    const cahier = {
      height: 1200,
      columns: { text: [24, 624], figures: [672, 560], full: [24, 1552] },
      blocks: [{ id: "t1", kind: "text", box: text }],
      camera: [
        { step: "s1", beat: "beats[0]", focus: text, view: [0, 0, 1600, 900] },
        { step: "s1", beat: "beats[1]", focus: FIG, view: ZOOM, zoom: true },
      ],
    } as unknown as Cahier;
    const shots = cameraShots(lesson, cahier);
    expect(shots[0].view).toEqual([0, 0, 1600, 900]);
    expect(whole(shots[1].view, text) && whole(shots[1].view, FIG)).toBe(true);
  });
});

describe("MOB1: narrowView", () => {
  it("keeps a wide screen's view", () => {
    expect(narrowView([0, 0, 1600, 900], [[100, 100, 300, 40]], 16 / 9)).toEqual([0, 0, 1600, 900]);
  });
  it("narrows to what the beat writes, at least NARROW_MIN_W, inside the view", () => {
    const v = narrowView([0, 0, 1600, 900], [[1000, 200, 400, 300]], 390 / 600);
    expect(v[2]).toBe(NARROW_MIN_W);
    expect(v[0] + v[2]).toBeLessThanOrEqual(1600);
    expect(v[0]).toBeLessThanOrEqual(976);
    expect(v[0] + v[2]).toBeGreaterThanOrEqual(1424);
  });
  it("shows a block wider than the minimum whole, and the start of the lines when nothing is written", () => {
    expect(narrowView([0, 0, 1600, 900], [[80, 100, 1200, 40]], 0.5)).toEqual([56, 0, 1248, 900]);
    expect(narrowView([0, 900, 1600, 900], [], 0.5)).toEqual([0, 900, NARROW_MIN_W, 900]);
  });
});
