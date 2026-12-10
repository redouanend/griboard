// R2 (test of 10/12, point 30): the old « Au programme » is struck where the student sees it:
// the camera looks at it while its lines are struck, then comes down to write the new list.
import { describe, expect, it } from "vitest";

import { cameraShots, moveDuration } from "./camera";
import type { Box, Cahier } from "./prepared";
import type { Segment } from "./timing";

describe("the change of plan, seen", () => {
  it("a strike of list lines is part of the look, the new list is written after it", () => {
    const strike = { do: "strike", ids: ["g_prog"], items: [1, 2] };
    const head = { do: "draw", el: { type: "text", id: "g_prog2_t", text: "**Nouveau programme**", aside: true } };
    const seg = {
      step: 0, stepId: "s8", kind: "beat", index: 0, say: "Je barre.", dur: 6,
      acts: [{ act: strike, t0: 0, t1: 1 }, { act: head, t0: 3, t1: 4 }],
    } as unknown as Segment;
    const look: Box = [0, 0, 1600, 900];
    const view: Box = [0, 2400, 1600, 900];
    const cahier = { height: 4000, blocks: [], camera: [{ step: "s8", beat: "beats[0]", focus: view, view, look }] } as unknown as Cahier;
    const [shot] = cameraShots([seg], cahier);
    expect(shot.look).toEqual(look);
    expect(shot.lookUntil).toBeCloseTo(3 - moveDuration(look, view)); // until the new list is written
  });
});
