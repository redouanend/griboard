import { describe, expect, it } from "vitest";

import { faster, readDecision, resumesAlone, slower } from "./chat";

describe("I2: the decision read in the browser", () => {
  it("reads a valid decision", () => {
    const d = readDecision({ reponse: "taire", reprise: "hold", actions: ["pause", "danser"] });
    expect(d).toEqual({ reponse: "taire", reprise: "hold", actions: ["pause"], intentions: [] });
    expect(resumesAlone(d)).toBe(false);
    expect(resumesAlone(readDecision({ reponse: "repondre", reprise: "auto", actions: ["ralentir"] }))).toBe(true);
  });
  it("anything missing or unknown does nothing and never resumes alone", () => {
    for (const raw of [undefined, null, {}, { reponse: "repondre" }, { reponse: "x", reprise: "auto", actions: [] }, { reponse: "repondre", reprise: "auto" }]) {
      const d = readDecision(raw);
      expect(d.actions).toEqual([]);
      expect(resumesAlone(d)).toBe(false);
    }
    expect(resumesAlone(readDecision({ reponse: "repondre", reprise: "auto", actions: ["pause"] }))).toBe(false);
  });
  it("speed one notch lower or higher", () => {
    expect(slower(1, [0.75, 1, 1.25])).toBe(0.75);
    expect(faster(1, [0.75, 1, 1.25])).toBe(1.25);
    expect(faster(1.25, [0.75, 1, 1.25])).toBe(1.25);
  });
});
