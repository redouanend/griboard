// R49: the way back from an aside (« Explique-moi ça », a question answered on the board):
// a bridge said and shown, the step the lesson goes back to, the zones faded.
import { describe, expect, it } from "vitest";

import { BRIDGE, BRIDGE_FALLBACK, BRIDGE_PAUSE_MS, bridgeLine, bridgeTarget, bridgeTitle, fadedCss, fadedElements, FADED_OPACITY } from "./reprise";

const plan = [
  { id: "s1", title: "1. Le sang et son rôle" },
  { id: "q1", title: "Explique-moi ça" },
  { id: "s2", title: "2) Le cœur, une double pompe qui pousse le sang dans tout le corps sans jamais s'arrêter" },
];

describe("R49: the bridge back to the lesson", () => {
  it("uses a phrase of the voice cache, never a new call, and a short pause", () => {
    expect(BRIDGE).toBe("continue");
    expect(BRIDGE_PAUSE_MS).toBeGreaterThanOrEqual(400);
    expect(BRIDGE_PAUSE_MS).toBeLessThanOrEqual(800);
  });
  it("names where the lesson was, without the number of the plan", () => {
    expect(bridgeTitle(plan, "s1")).toBe("Le sang et son rôle");
    expect(bridgeTitle(plan, "s2").length).toBeLessThanOrEqual(61);
    expect(bridgeTitle(plan, "s2").startsWith("Le cœur")).toBe(true);
    expect(bridgeTitle(plan, undefined)).toBe("");
    expect(bridgeLine("Je reprends.", "Le sang et son rôle")).toBe("Je reprends. On en était à : Le sang et son rôle.");
    expect(bridgeLine("", "")).toBe(BRIDGE_FALLBACK);
  });
  it("goes back to the step cut, else the next step out of the zones", () => {
    const lesson = [{ stepId: "s1" }, { stepId: "q1" }, { stepId: "s1t" }, { stepId: "s2" }];
    const inZone = (id: string) => id === "q1";
    expect(bridgeTarget(lesson, 1, 0, inZone)).toBe("s1");
    expect(bridgeTarget(lesson, 1, null, inZone)).toBe("s1t");
    expect(bridgeTarget([{ stepId: "s1" }, { stepId: "q1" }], 1, null, inZone)).toBe("s1");
  });
});

describe("R49: the inset of an aside, faded once the lesson goes on", () => {
  const steps = [
    { id: "s1", beats: [{ do: [{ do: "draw", el: { id: "t_role" } }] }] },
    { id: "q1", beats: [{ do: [{ do: "draw", el: { id: "q1_cle" } }, { do: "draw", el: { id: "bad id\"]" } }] }, { do: null }] },
  ];
  it("fades only what the closed zones wrote, and only while the camera follows", () => {
    expect(fadedElements(steps, new Set(["q1"]), true)).toEqual(["q1_cle"]);
    expect(fadedElements(steps, new Set(["q1"]), false)).toEqual([]);
    expect(fadedElements(steps, new Set(), true)).toEqual([]);
  });
  it("builds a safe style", () => {
    const css = fadedCss(["q1_cle"], ["q1", "x\"]{}"]);
    expect(css).toContain('[data-el="q1_cle"],[data-annex="q1"]{');
    expect(css).toContain(`opacity:${FADED_OPACITY}`);
    expect(css).not.toContain("x\"]{}");
    expect(fadedCss([], [])).toBe("");
  });
});
