import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { PREPARE, prepareDelays, TRANSITION, transitionDelays, WaitPhrases } from "./transition";
import { RelancePicker, SITUATIONS, type Tutor } from "./tutors";

describe("Q7: phrases said in a silence", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("are cached situations of the tutors", () => {
    expect(SITUATIONS).toContain(TRANSITION);
    expect(SITUATIONS).toContain(PREPARE);
  });

  it("the rest not ready: one at 2 s, a second at 8 s, never more", () => {
    const said: number[] = [];
    const w = new WaitPhrases();
    w.start(transitionDelays(), () => said.push(Date.now()));
    vi.advanceTimersByTime(1999);
    expect(said).toHaveLength(0);
    vi.advanceTimersByTime(1);
    expect(said).toHaveLength(1);
    vi.advanceTimersByTime(30_000);
    expect(said).toHaveLength(2);
  });

  it("nothing once the step came (stop) or the wait is over", () => {
    let waiting = true;
    const w = new WaitPhrases();
    w.start(transitionDelays(), () => undefined, () => waiting);
    vi.advanceTimersByTime(2500);
    waiting = false;
    vi.advanceTimersByTime(10_000);
    expect(w.said).toBe(1);
    const v = new WaitPhrases();
    v.start(transitionDelays(), () => undefined);
    v.stop();
    vi.advanceTimersByTime(10_000);
    expect(v.said).toBe(0);
  });

  it("an answer prepared: only after the acknowledgement, never on top of it", () => {
    expect(prepareDelays(false, 1200)).toEqual([]);
    expect(prepareDelays(true, 1200)).toEqual([2800, 7800]);
    expect(prepareDelays(true, null)).toEqual([4000, 9000]);
    expect(prepareDelays(true, 20_000)).toEqual([0, 0]);
  });

  it("never the same variant twice in a row (6 variants)", () => {
    const tutor = { id: "lea", relances: { transition: 6 } } as unknown as Tutor;
    const picker = new RelancePicker(() => 0);
    const keys = Array.from({ length: 12 }, () => picker.key(tutor, TRANSITION));
    for (let i = 1; i < keys.length; i++) expect(keys[i]).not.toBe(keys[i - 1]);
  });
});
