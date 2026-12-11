// R25 (test of 11/12): a text never goes out of its card or zone.
import { describe, expect, it } from "vitest";
import { overflowScale } from "./fit";

const line = (w: number) => ({ text: "x", y: 0, h: 30, w });

describe("overflowScale", () => {
  it("leaves a block that fits as it is", () => {
    expect(overflowScale([line(200), line(280)], 288, 4)).toBe(1);
    expect(overflowScale([line(281)], 288, 4)).toBe(1); // within the slack
  });

  it("reduces a line wider than its card to the card's width", () => {
    // « Ok, on reprend, je te réécris la vallée. » wrapped at 624 px, drawn on a 288 px card
    const k = overflowScale([line(549)], 288, 4);
    expect(k).toBeLessThan(1);
    expect(549 * k).toBeCloseTo(280, 5);
  });

  it("counts a list's marks", () => {
    expect(overflowScale([line(270)], 288, 4, 20)).toBeCloseTo(280 / 290, 5);
  });

  it("ignores an empty block", () => {
    expect(overflowScale([], 288, 4)).toBe(1);
  });
});
