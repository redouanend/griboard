// S13m: the annex board (a mini-step on a page of its own: the camera jumps there, stays inside,
// and comes back exactly where it was), the stack « Tes questions ».
import { describe, expect, it } from "vitest";
import { ANNEX_Y0, cameraShots, clampPaged, inAnnex, moveDuration, pageOf } from "@/lib/board/camera";
import type { Box, Cahier } from "@/lib/board/prepared";
import type { Segment } from "@/lib/board/timing";
import { annexAnim, keptAnnexes } from "./annex";

const seg = (stepId: string, index = 0): Segment =>
  ({ stepId, step: 0, kind: "beat", index, start: 0, dur: 2, acts: [] }) as unknown as Segment;

const page: Box = [0, ANNEX_Y0, 1600, 1200];
const cahier = (camera: Cahier["camera"]): Cahier => ({
  height: 2000,
  columns: { text: [0, 1000], figures: [1000, 600], full: [0, 1600] },
  camera,
  blocks: [],
  annexes: [{ step: "q1", title: "Ta question", box: page }],
});
const cam = (step: string, beat: string, view: Box) => ({ step, beat, focus: view, view });

describe("S13m annex board", () => {
  it("knows a view on an annex page and which page", () => {
    expect(inAnnex([0, 800, 1600, 900])).toBe(false);
    expect(inAnnex([0, ANNEX_Y0, 1600, 900])).toBe(true);
    expect(pageOf([0, ANNEX_Y0 + 200, 1600, 900], [page])).toEqual(page);
    expect(pageOf([0, 400, 1600, 900], [page])).toBeNull();
  });

  it("jumps on or off a page, never a long move", () => {
    expect(moveDuration([0, 800, 1600, 900], [0, ANNEX_Y0, 1600, 900])).toBe(0);
    expect(moveDuration([0, ANNEX_Y0, 1600, 900], [0, 800, 1600, 900])).toBe(0);
    expect(moveDuration([0, 0, 1600, 900], [0, 800, 1600, 900])).toBeGreaterThan(0);
  });

  it("comes back exactly where it was after the page", () => {
    const lesson = [seg("s1", 0), seg("s1", 1), seg("q1", 0), seg("q1t", 0)];
    const shots = cameraShots(
      lesson,
      cahier([cam("s1", "beats[0]", [0, 0, 1600, 900]), cam("s1", "beats[1]", [0, 640, 1600, 900]), cam("q1", "beats[0]", [0, ANNEX_Y0, 1600, 900])]),
    );
    expect(shots[2].view[1]).toBe(ANNEX_Y0);
    expect(shots[3].view).toEqual([0, 640, 1600, 900]); // the rest writes nothing new: same view
  });

  it("keeps the student's moves inside the page", () => {
    const pages = [page];
    const up = clampPaged([0, ANNEX_Y0 - 3000, 1600, 900], 2000, [0, 0], pages);
    expect(up[1]).toBeGreaterThanOrEqual(ANNEX_Y0 - 900);
    const down = clampPaged([0, ANNEX_Y0 + 5000, 1600, 900], 2000, [0, 0], pages);
    expect(down[1]).toBe(ANNEX_Y0 + 1200 - 900);
    expect(clampPaged([0, 5000, 1600, 900], 2000, [0, 0], pages)[1]).toBe(2000 - 900);
  });

  it("opens, then closes, with a short animation", () => {
    expect(annexAnim(false, true)).toBe("open");
    expect(annexAnim(true, false)).toBe("close");
    expect(annexAnim(true, true)).toBe("none");
    // S13zg: the window was already open (the page being written): taken over, not opened again
    expect(annexAnim(false, true, true)).toBe("over");
    expect(annexAnim(true, false, true)).toBe("close");
    expect(annexAnim(false, false, true)).toBe("none");
  });

  it("keeps the pages played in « Tes questions »", () => {
    const lesson = [seg("s1"), seg("q1"), seg("q1t"), seg("s2")];
    const { annexes } = cahier([]);
    expect(keptAnnexes(annexes, lesson, 1)).toEqual([]); // being played
    expect(keptAnnexes(annexes, lesson, 2).map((a) => a.title)).toEqual(["Ta question"]);
    expect(keptAnnexes(undefined, lesson, 3)).toEqual([]);
  });
});
