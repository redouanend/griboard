// D3: « C'est plus clair ? » followed by silence resumes the lesson (S13y); Gribou's question
// written (no sound) stays in its bubble until the answer.
import { describe, expect, it } from "vitest";

import { afterHand, holdsAfterCheck } from "./answer-flow";
import { keepsWritten } from "./gribou-turn";

describe("D3: after the check « C'est plus clair ? »", () => {
  it("the check was the question that held the lesson: it resumes", () => {
    const r = { hold: true, asks: true, check: true };
    expect(afterHand(false, r)).toBe("check");
    expect(holdsAfterCheck(afterHand(false, r), r)).toBe(false);
  });
  it("asked to wait (a pause, « attends »): it stays paused", () => {
    const r = { hold: true, asks: false, check: true };
    expect(holdsAfterCheck(afterHand(false, r), r)).toBe(true);
  });
  it("a question asked without a check: still the box kept (R10), never resumed", () => {
    const r = { hold: true, asks: true };
    expect(afterHand(false, r)).toBe("await");
    expect(holdsAfterCheck("await", r)).toBe(true);
  });
  it("nothing held: it resumes as before", () => {
    expect(holdsAfterCheck("resume", {})).toBe(false);
  });
});

describe("D3: Gribou's written question stays until the answer", () => {
  it("written, the lesson still at it, nothing being judged: kept", () => {
    expect(keepsWritten("ecrit", true, false)).toBe(true);
  });
  it("an answer being judged, or the lesson gone from the question: it goes", () => {
    expect(keepsWritten("ecrit", true, true)).toBe(false);
    expect(keepsWritten("ecrit", false, false)).toBe(false);
  });
  it("said aloud, cut or never asked: as before (gone once said)", () => {
    for (const how of ["gribou", "coupee", "rien", undefined] as const) expect(keepsWritten(how, true, false)).toBe(false);
  });
});
