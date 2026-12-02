import { describe, expect, it } from "vitest";
import { FELT_MAX, FELT_VOLUME, feltGain } from "./felt";
import { DEFAULT_SETTINGS, sanitizeSettings } from "./settings";

describe("S11g2: a softer felt pen", () => {
  it("the default volume is a quarter of the old one", () => {
    expect(FELT_VOLUME).toBeCloseTo(0.035 / 4);
    expect(feltGain(DEFAULT_SETTINGS.felt, true, false)).toBeCloseTo(0.035 / 4);
  });

  it("lowered while the tutor speaks, silent when not drawing or at 0", () => {
    expect(feltGain(0.25, true, true)).toBeCloseTo(feltGain(0.25, true, false) / 2);
    expect(feltGain(0.25, false, false)).toBe(0);
    expect(feltGain(0, true, false)).toBe(0);
    expect(feltGain(1, true, false)).toBe(FELT_MAX);
  });

  it("the slider is kept; an old unticked box means off", () => {
    expect(sanitizeSettings({ felt: 0.6 }).felt).toBe(0.6);
    expect(sanitizeSettings({ felt: 3 }).felt).toBe(DEFAULT_SETTINGS.felt);
    expect(sanitizeSettings({ sound: false }).felt).toBe(0);
    expect(sanitizeSettings({ sound: true }).felt).toBe(DEFAULT_SETTINGS.felt);
  });
});
