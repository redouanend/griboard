import { describe, expect, it } from "vitest";
import { FELT_MAX, FELT_VOLUME, feltGain, strokeAt } from "./felt";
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

describe("S13p: the felt noise follows the stroke", () => {
  const text = "le cône, ici";
  const curve = Array.from({ length: 240 }, (_, k) => strokeAt(text, (k + 0.5) / 240));
  const at = (i: number, f = 0.4) => strokeAt(text, (i + f) / text.length);
  it("is silent on the spaces and when the pen lifts between two letters", () => {
    expect(at(2)).toBe(0); // the space after « le »
    expect(at(8)).toBe(0);
    expect(at(0, 0.9)).toBeLessThan(0.2);
  });
  it("rubs on each letter, softer on a comma, with a slight variation", () => {
    expect(at(0)).toBeGreaterThan(0.6);
    expect(at(7)).toBeLessThan(0.45); // the comma
    const letters = [0, 3, 4, 5, 9, 10].map((i) => at(i));
    expect(new Set(letters.map((x) => x.toFixed(3))).size).toBeGreaterThan(2);
  });
  it("goes up and down along the text (never one flat level)", () => {
    const rises = curve.filter((v, k) => k > 0 && v > curve[k - 1] + 0.05).length;
    expect(rises).toBeGreaterThanOrEqual(text.replace(/[ ]/g, "").length - 1);
  });
  it("another stroke rubs evenly and lifts at its end", () => {
    expect(strokeAt(null, 0.5)).toBe(1);
    expect(strokeAt(null, 0.99)).toBeLessThan(0.5);
  });
});
