// S13u: Gribou asks by level unless the student chose; Gemini Live out of the lesson.
import { describe, expect, it } from "vitest";

import { gribouAsks, gribouByLevel } from "./gribou";
import { DEFAULT_SETTINGS, sanitizeSettings } from "./settings";

describe("S13u Gribou asks by level", () => {
  it("Gribou asks in lycée (or level unknown), the tutor in higher education", () => {
    expect(gribouByLevel("lycee")).toBe(true);
    expect(gribouByLevel(null)).toBe(true);
    for (const n of ["prepa_bts_but", "licence", "master"]) expect(gribouByLevel(n)).toBe(false);
    expect(gribouAsks("interactif", DEFAULT_SETTINGS, "licence")).toBe(false);
    expect(gribouAsks("interactif", DEFAULT_SETTINGS, "lycee")).toBe(true);
    expect(gribouAsks("expose", DEFAULT_SETTINGS, "lycee")).toBe(false);
  });

  it("the student's explicit choice wins over the level", () => {
    expect(gribouAsks("interactif", { gribou: true, gribouChoisi: true }, "master")).toBe(true);
    expect(gribouAsks("interactif", { gribou: false, gribouChoisi: true }, "lycee")).toBe(false);
  });

  it("an old saved « on » was the default; an old « off » was the student's choice", () => {
    expect(sanitizeSettings({ gribou: true }).gribouChoisi).toBe(false);
    expect(sanitizeSettings({ gribou: false })).toMatchObject({ gribou: false, gribouChoisi: true });
    expect(sanitizeSettings({ gribou: true, gribouChoisi: true }).gribouChoisi).toBe(true);
  });
});
