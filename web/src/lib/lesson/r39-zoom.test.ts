// R39 (test of 14/12 18:50): between two steps, the camera sometimes zoomed on the graph instead
// of the « Au programme ». Cause: the step ended on a view zoomed in on a figure (`zoom_view` of
// the API: a figure animated or explained alone, a figure taken up again); the passage kept that
// zoom (S13n) centred on the page's middle, which cut the plan's card in the margin and showed
// the figure column beside it. A lesson « au fil » waiting on the plan was even moved from the
// plan to that view when the step came.
import { describe, expect, it } from "vitest";

import { cameraAt, cameraShots, planShot, VIEW_H, VIEW_W } from "@/lib/board/camera";
import type { Box, Cahier, Layout } from "@/lib/board/prepared";
import { buildLesson } from "@/lib/board/timing";
import type { Scenario } from "@/lib/scenario/types";

import { programmeView, TICK, TRANSITION_TAIL, withTransitions } from "./transitions";

const programme = { do: "draw", el: { type: "list", id: "prog", items: ["La situation", "La courbe", "Le bilan"], aside: true } };
const curve = { do: "draw", el: { type: "graph", id: "g", fns: [] } };
const scenario = {
  header: {
    version: 1, lang: "fr", layout: "cahier", title: "T", mode: "exercise",
    plan: [{ id: "s1", title: "La situation" }, { id: "s2", title: "La courbe" }, { id: "s3", title: "Le bilan" }],
  },
  steps: [
    { id: "s1", kind: "explain", beats: [{ say: "On commence.", do: [{ do: "section", title: "1. La situation" }, programme, curve] }, { say: "Regarde la courbe bouger." }] },
    { id: "s2", kind: "explain", beats: [{ say: "On reprend.", do: [{ do: "section", title: "2. La courbe" }] }, { say: "Elle monte." }] },
    { id: "s3", kind: "explain", beats: [{ say: "Bilan.", do: [{ do: "section", title: "3. Le bilan" }] }] },
  ],
} as unknown as Scenario;

// the « Au programme » in the margin (1256..1576), the graph in the figure column (672..1232)
const card: Box = [1256, 40, 320, 200];
const layout = {
  boards: [],
  els: { prog: { kind: "list", box: [1272, 56, 288, 168], aside: card, px: 0 } },
  cahier: { height: 4000, columns: { text: [24, 624], figures: [672, 560], full: [24, 1552] }, camera: [], blocks: [] },
} as unknown as Layout;

// zoom 1.4 on the graph (api layout.zoom_view), then the next step written lower
const zoomed: Box = [672 + 280 - 1600 / 1.4 / 2, 0, 1600 / 1.4, 900 / 1.4];
const s2View: Box = [0, 700, VIEW_W, VIEW_H];
const cahier = {
  ...(layout.cahier as Cahier),
  camera: [
    { step: "s1", beat: "beats[0]", view: [0, 0, VIEW_W, VIEW_H] },
    { step: "s1", beat: "beats[1]", view: zoomed },
    { step: "s2", beat: "beats[0]", view: s2View },
  ],
} as unknown as Cahier;

const contains = (v: Box, b: Box) => b[0] >= v[0] - 0.5 && b[1] >= v[1] - 0.5 && b[0] + b[2] <= v[0] + v[2] + 0.5 && b[1] + b[3] <= v[1] + v[3] + 0.5;

describe("R39: the passage's camera is on the « Au programme », whatever the view before it", () => {
  const plan = programmeView(scenario, layout, VIEW_W, VIEW_H)!;
  const lesson = withTransitions(buildLesson(scenario), scenario, true);
  const shots = cameraShots(lesson, cahier, { view: plan, back: TRANSITION_TAIL });
  const i = lesson.findIndex((s) => s.kind === "transition" && s.stepId === "s2");

  it("after a step ending zoomed in on a figure, the passage shows the plan's card whole", () => {
    expect(lesson[i - 1].stepId).toBe("s1");
    expect(shots[i - 1].view).toEqual(zoomed); // the step ends zoomed in on the graph
    for (const t of [0.1, TICK[0], TICK[1], lesson[i].dur - TRANSITION_TAIL - 0.05]) {
      const v = cameraAt(lesson, shots, i, t);
      expect(contains(v, card)).toBe(true); // before R39: [229, …, 1143 wide]: the card cut, the graph shown
      expect(v).toEqual(plan); // the view waited on « au fil » (S13g): no move when the step comes
    }
    expect(cameraAt(lesson, shots, i, lesson[i].dur - 0.05)).toEqual(s2View); // then back to the writing
  });

  it("a view at the plan's zoom or wider keeps its zoom (S13n), the card whole", () => {
    expect(planShot(plan, [0, 2000, VIEW_W, VIEW_H])).toEqual(plan);
    const wide = planShot(plan, [-141, 2000, 1882, 1059]); // zoomed out (0.85)
    expect(wide[2]).toBeCloseTo(1882);
    expect(contains(wide, card)).toBe(true);
  });

  it("the way back goes straight to where the next beat starts (its far figure first)", () => {
    const look: Box = [600, 0, 1000, 562];
    const withLook = shots.map((s, k) => (k === i + 1 ? { ...s, look, lookUntil: 1 } : s));
    expect(cameraAt(lesson, withLook, i, lesson[i].dur - 0.05)).toEqual(look);
  });
});
