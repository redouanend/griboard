import { describe, expect, it } from "vitest";

import { metric, nextScene, SCENE_MS, SCENES, sceneUrl, WATERMARK_OPACITY } from "./scenes";

describe("S14: the scenes of the watermark", () => {
  it("3 or 4 existing examples of different subjects", () => {
    expect(SCENES.length).toBeGreaterThanOrEqual(3);
    expect(SCENES.length).toBeLessThanOrEqual(4);
    expect(new Set(SCENES.map((s) => s.subject)).size).toBe(SCENES.length);
    for (const s of SCENES) expect(sceneUrl(s)).toBe(`/api/scenario/exemples/${s.example}`);
    expect(sceneUrl({ example: "inconnu", subject: "x", step: 0 })).toBeNull();
  });

  it("they take turns about every 7 s, very light", () => {
    expect(SCENE_MS).toBe(7000);
    expect(WATERMARK_OPACITY).toBeCloseTo(0.18);
    expect([0, 1, 2, 3].map((i) => nextScene(i, 4))).toEqual([1, 2, 3, 0]);
    expect(nextScene(0, 0)).toBe(0);
  });

  it("C2: the cone example is shown in metres on the home page", () => {
    const json = JSON.stringify({ unit: "ft/min", text: "Débit : 2 ft³/min", say: "dix pieds de haut, deux pieds cubes par minute, un pied", soft: "softly" });
    expect(JSON.parse(metric(json))).toEqual({ unit: "m/min", text: "Débit : 2 m³/min", say: "dix mètres de haut, deux mètres cubes par minute, un mètre", soft: "softly" });
    expect(SCENES.find((s) => s.example === "cone")?.metric).toBe(true);
  });
});
