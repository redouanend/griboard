// A2 (« tableau sans fin »): an answer is written in a zone of the lesson's board right of the
// notebook; the camera glides there (0.6 s) and back; zoom buttons (40 to 100 %), the whole board.
import { describe, expect, it } from "vitest";
import {
  ANNEX_X0, ANNEX_Y0, boardHeight, boardWidth, cameraShots, clampPaged, inAnnex, inZone, moveDuration, pageOf, VIEW_W, ZONE_GLIDE,
} from "@/lib/board/camera";
import type { Box, Cahier } from "@/lib/board/prepared";
import type { Segment } from "@/lib/board/timing";
import { endsOnQuestion, overviewBox, zoomStepped } from "./annex";

const seg = (stepId: string, index = 0, say = ""): Segment =>
  ({ stepId, step: 0, kind: "beat", index, start: 0, dur: 2, acts: [], say }) as unknown as Segment;

const zone: Box = [ANNEX_X0, 400, 1600, 900];
const cahier = (camera: Cahier["camera"]): Cahier => ({
  height: 2000,
  columns: { text: [0, 1000], figures: [1000, 600], full: [0, 1600] },
  camera,
  blocks: [],
  annexes: [{ step: "q1", title: "Ta question", box: zone }],
});
const cam = (step: string, beat: string, view: Box) => ({ step, beat, focus: view, view });

describe("A2 answer zones on the board", () => {
  it("knows a view on a zone, on the board itself (no page)", () => {
    expect(ANNEX_X0).toBeGreaterThan(VIEW_W);
    expect(inZone([ANNEX_X0, 400, 1600, 900])).toBe(true);
    expect(inAnnex([ANNEX_X0, 400, 1600, 900])).toBe(true);
    expect(inZone([0, 400, 1600, 900])).toBe(false);
    expect(pageOf([ANNEX_X0, 400, 1600, 900], [zone])).toBeNull();
    // an old layout (a page far below) is still read
    expect(inAnnex([0, ANNEX_Y0, 1600, 900])).toBe(true);
    expect(inZone([0, ANNEX_Y0, 1600, 900])).toBe(false);
  });

  it("glides to the zone and back in 0.6 s, never a cut", () => {
    expect(ZONE_GLIDE).toBe(0.6);
    expect(moveDuration([0, 400, 1600, 900], zone)).toBe(0.6);
    expect(moveDuration(zone, [0, 400, 1600, 900])).toBe(0.6);
    expect(moveDuration([0, 800, 1600, 900], [0, ANNEX_Y0, 1600, 900])).toBe(0); // old pages
  });

  it("comes back where the lesson was after the zone", () => {
    const lesson = [seg("s1", 0), seg("s1", 1), seg("q1", 0), seg("q1t", 0)];
    const shots = cameraShots(
      lesson,
      cahier([cam("s1", "beats[0]", [0, 0, 1600, 900]), cam("s1", "beats[1]", [0, 640, 1600, 900]), cam("q1", "beats[0]", zone)]),
    );
    expect(shots[2].view).toEqual(zone);
    expect(shots[3].view).toEqual([0, 640, 1600, 900]);
  });

  it("lets the student move over the whole board, zones included", () => {
    expect(boardWidth([zone])).toBe(ANNEX_X0 + 1600);
    expect(boardWidth([])).toBe(VIEW_W);
    expect(boardWidth([[0, ANNEX_Y0, 1600, 900]])).toBe(VIEW_W);
    expect(boardHeight(1000, [zone])).toBe(1300);
    const right = clampPaged([9000, 0, 1600, 900], 2000, [0, 0], [zone]);
    expect(right[0]).toBe(ANNEX_X0); // the zone's right edge
    expect(clampPaged([9000, 0, 1600, 900], 2000, [0, 0], [])[0]).toBe(0); // no zone: the notebook
  });

  it("zooms by notches between 40 and 100 %, and shows the whole board", () => {
    expect(zoomStepped(1, -1)).toBeCloseTo(0.8);
    expect(zoomStepped(0.45, -1)).toBe(0.4);
    expect(zoomStepped(0.4, -1)).toBe(0.4);
    expect(zoomStepped(0.8, 1)).toBe(1);
    expect(zoomStepped(1, 1)).toBe(1);
    expect(zoomStepped(1.4, -1)).toBe(1); // a closer view: back to 100 % first
    const all = overviewBox([0, 0, 3360, 2000]);
    expect(all[2] / all[3]).toBeCloseTo(16 / 9);
    expect(all[2]).toBeGreaterThanOrEqual(3360);
    expect(all[3]).toBeGreaterThanOrEqual(2000);
  });

  it("asks « C'est plus clair ? » only when the answer ends on a question", () => {
    const lesson = [seg("q1", 0, "Tu vois, 2 + 3 = 5."), seg("q1", 1, "C'est plus clair ?"), seg("q2", 0, "Voilà.")];
    expect(endsOnQuestion(lesson, "q1")).toBe(true);
    expect(endsOnQuestion(lesson, "q2")).toBe(false);
    expect(endsOnQuestion(lesson, "q3")).toBe(false);
  });
});
