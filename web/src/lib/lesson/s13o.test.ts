import { describe, expect, it } from "vitest";
import { SPEEDS, speedLabel } from "@/lib/board/speeds";
import { sanitizeSettings } from "./settings";

describe("S13o: speed ×1,25", () => {
  it("is offered, kept when saved and shown the French way", () => {
    expect(SPEEDS).toEqual([0.5, 0.75, 1, 1.25, 1.5, 2]);
    expect(sanitizeSettings({ speed: 1.25, speedChosen: true }).speed).toBe(1.25); // R6: chosen by the student
    expect(sanitizeSettings({ speed: 1.3, speedChosen: true }).speed).toBe(1);
    expect(speedLabel(1.25)).toBe("1,25×");
    expect(speedLabel(2)).toBe("2×");
  });
});

import { mayAskNow } from "./gribou";

describe("S13o: no question about the notebook during an annex page", () => {
  const base = { on: true, started: true, playing: true, hand: "", handUp: null, onAnnex: false, annexPending: null };
  it("waits while the annex page is open or being written, then asks", () => {
    expect(mayAskNow(base)).toBe(true);
    expect(mayAskNow({ ...base, onAnnex: true })).toBe(false);
    expect(mayAskNow({ ...base, annexPending: "Ta question" })).toBe(false);
    expect(mayAskNow({ ...base, hand: "answering" })).toBe(false);
  });
});
