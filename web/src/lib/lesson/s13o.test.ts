import { describe, expect, it } from "vitest";
import { SPEEDS, speedLabel } from "@/lib/board/speeds";
import { sanitizeSettings } from "./settings";

describe("S13o: speed ×1,25", () => {
  it("is offered, kept when saved and shown the French way", () => {
    expect(SPEEDS).toEqual([0.5, 0.75, 1, 1.25, 1.5, 2]);
    expect(sanitizeSettings({ speed: 1.25 }).speed).toBe(1.25);
    expect(sanitizeSettings({ speed: 1.3 }).speed).toBe(1);
    expect(speedLabel(1.25)).toBe("1,25×");
    expect(speedLabel(2)).toBe("2×");
  });
});
