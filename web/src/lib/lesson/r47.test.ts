// R47 (review V5, point 6): the step written ahead is asked without its voice (`attendu: false`)
// until the student waits for it or the step being played reaches its last seconds.
import { describe, expect, it } from "vitest";
import { askAgainNearEnd, awaitedNow } from "./ahead";

describe("R47: a step asked ahead is not awaited", () => {
  it("is awaited when the student waits for it (an answer, a question, a new plan)", () => {
    expect(awaitedNow(true, new Set(), "s2")).toBe(true);
  });
  it("is not awaited when the step before it has just started", () => {
    expect(awaitedNow(false, new Set(), "s2")).toBe(false);
    expect(awaitedNow(false, new Set(["s1"]), "s2")).toBe(false);
  });
  it("is awaited once the step being played is in its last seconds", () => {
    expect(awaitedNow(false, new Set(["s2"]), "s2")).toBe(true);
  });
  it("is asked again near the end only while the call ahead has not answered", () => {
    expect(askAgainNearEnd(new Set(["s2"]), "s2")).toBe(true);
    expect(askAgainNearEnd(new Set(), "s2")).toBe(false);
    expect(askAgainNearEnd(new Set(["s1"]), "s2")).toBe(false);
  });
});
