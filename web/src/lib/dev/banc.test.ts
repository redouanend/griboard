import { describe, expect, it } from "vitest";

import { benchName, benchSource, visualLine } from "./banc";

describe("M1 bench page", () => {
  it("asks only names the API accepts", () => {
    expect(benchSource("visuel-haiku-2026-12-13", "visuel-cone")).toBe("/api/scenario/banc/visuel-haiku-2026-12-13/visuel-cone");
    expect(benchSource("../secrets", "visuel-cone")).toBeNull();
    expect(benchSource("a/b", "visuel-cone")).toBeNull();
    expect(benchSource("visuel", "Cone")).toBeNull();
    expect(benchSource("visuel", "cone")).toBeNull(); // an id is « domaine-… »
  });

  it("keeps one resume key per lesson of a folder", () => {
    expect(benchName("visuel-opus-2026-12-13", "visuel-rag")).toBe("banc-visuel-opus-2026-12-13-visuel-rag");
  });

  it("says the visual measures in one line", () => {
    expect(
      visualLine({ figures: 2, animated_figures: ["cone"], linked_curves: ["h"], gestures: 6, refusals_about: 1, refusal_kinds: { vars: 1 } }),
    ).toBe("2 figures · 1 animée · 1 courbe liée · 6 gestes · 1 refus sur figure animée (vars 1) · 0 animé retiré");
    expect(visualLine({})).toBe("0 figure · 0 animée · 0 courbe liée · 0 geste · 0 refus sur figure animée · 0 animé retiré");
  });
});
