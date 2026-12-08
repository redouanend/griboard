// S13ze: the sentence cut comes after an answer on the board; a lost answer is asked again.
import { describe, expect, it } from "vitest";
import { advance, type Segment } from "@/lib/board/timing";
import { afterDetour, detourFrom } from "./detour";
import { lostAnswer, lostCause } from "./early";

const seg = (step: string, start: number, dur = 4) => ({ step, start, dur });

describe("S13ze: the detour by the annex page", () => {
  // s2 cut after its 2nd beat: head (2 beats), the mini-step q1 (2 beats), the tail q1t
  const cutStep = [seg("s1", 0), seg("s2", 4), seg("s2", 8), seg("q1", 12), seg("q1", 16), seg("q1t", 20), seg("s3", 24)];

  it("goes to the annex page right after the segment cut, then back to the sentence cut", () => {
    const d = detourFrom(cutStep, 2, 9.5);
    expect(d).toEqual({ seg: 2, at: 9.5, mini: "q1", first: 3, phase: "annex" });
    // the sentence said again to the end of its segment: then what follows the page
    expect(afterDetour(cutStep, d!)).toEqual({ to: 5 });
  });

  it("waits at the end of the page while what follows is not written", () => {
    const short = cutStep.slice(0, 5);
    expect(afterDetour(short, detourFrom(short, 2, 9.5)!)).toEqual({ end: 4 });
  });

  it("keeps the old way when the answer does not play right after the segment cut", () => {
    expect(detourFrom(cutStep, 1, 5)).toBeNull(); // the same step goes on
    expect(detourFrom(cutStep, 0, 1)).toBeNull(); // the next step is not an annex page
    expect(detourFrom(cutStep, 6, 25)).toBeNull(); // nothing after
    expect(detourFrom(cutStep, 4, 17)).toBeNull(); // on the page: its tail is not a page
  });

  it("skips the segments that are not played", () => {
    const hidden = [seg("s2", 0), seg("s2", Number.NaN), seg("q1", 4), seg("q1t", 8)];
    expect(detourFrom(hidden, 0, 1)?.first).toBe(2);
  });
});

describe("S13ze: the player halts at the end of the sentence said again", () => {
  const beat = (stepId: string, step: number): Segment => ({ kind: "beat", stepId, step, index: 0, dur: 2, acts: [] }) as unknown as Segment;
  const lesson = [beat("s2", 0), beat("q1", 1), beat("q1t", 2)];
  const rules = { shown: new Set<string>(), decided: new Set<string>() };

  it("stops at the end of the segment asked, never in the next one", () => {
    expect(advance(lesson, { seg: 0, t: 1.9 }, 0.5, { ...rules, haltAt: 0 })).toEqual({ pos: { seg: 0, t: 2 }, stop: "beat" });
    expect(advance(lesson, { seg: 0, t: 1.9 }, 0.5, rules).pos.seg).toBe(1);
  });
});

describe("S13ze: an answer lost on its way", () => {
  it("is a stream that did not end with the answer", () => {
    expect(lostAnswer({ type: "intervention", dit: "Oui." })).toBe(false);
    expect(lostAnswer({ type: "plafond", message: "…" })).toBe(false);
    expect(lostAnswer({ type: "error", reason: "erreur 502" })).toBe(true);
    expect(lostAnswer({ type: "reformule", text: "Tu demandes… ?" })).toBe(true);
  });

  it("names its cause", () => {
    expect(lostCause({ type: "error", reason: "erreur RuntimeError" })).toBe("erreur RuntimeError");
    expect(lostCause({ type: "reformule", text: "Tu demandes… ?" })).toBe("flux coupé après « reformule »");
  });
});

describe("S13ze: what froze the page is named", () => {
  it("names the longest scripts of a long frame", async () => {
    const { longFrameCause } = await import("./freeze");
    expect(longFrameCause({ duration: 4499, scripts: [] })).toBe("aucun script (navigateur ou système occupé)");
    expect(
      longFrameCause({
        duration: 4499,
        scripts: [
          { duration: 120, invoker: "TimerHandler:setTimeout", sourceURL: "http://x/_next/chunks/a.js?v=1" },
          { duration: 4200, sourceFunctionName: "newContext", sourceURL: "http://x/_next/chunks/interrupt.ts", forcedStyleAndLayoutDuration: 0 },
        ],
      }),
    ).toBe("newContext (interrupt.ts) 4200 ms ; TimerHandler:setTimeout (a.js) 120 ms");
  });

  it("names a synchronous call that took too long, and only then", async () => {
    const { timed } = await import("./freeze");
    const lines: string[] = [];
    const clock = (times: number[]) => () => times.shift() ?? 0;
    expect(timed("contexte audio du micro", () => 7, clock([0, 3100]), (l) => lines.push(l))).toBe(7);
    timed("contexte audio du micro", () => 7, clock([0, 40]), (l) => lines.push(l));
    expect(lines).toEqual(["[griboard] lent : contexte audio du micro 3100 ms"]);
  });
});
