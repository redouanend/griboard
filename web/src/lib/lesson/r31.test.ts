// R31: a clicked choice: the tutor (or Gribou) reacts with a short cached phrase before the
// lesson goes on (the programme ticked, the next step).
import { describe, expect, it } from "vitest";

import { RESUME_PAUSE_MS, runAfterAnswer, type FlowHooks } from "./answer-flow";
import { cachedOnly, GRIBOU_FALLBACK, isReaction, readingMs, reactionOf, TUTOR_FALLBACK } from "./reaction";

function hooks(extra: Partial<FlowHooks> = {}) {
  const log: string[] = [];
  const h: FlowHooks = {
    say: (s) => void log.push(`say:${s}`),
    wait: async (ms) => void log.push(`wait:${ms}`),
    alive: () => true,
    go: (sol) => void log.push(sol ? "go:solution" : "go:on"),
    ...extra,
  };
  return { h, log };
}

describe("R31: the reaction to a clicked choice", () => {
  it("the tutor reacts (its reaction hook), in full, before the lesson goes on", async () => {
    for (const correct of [true, false]) {
      const log: string[] = [];
      let end = () => undefined as void;
      const said = new Promise<void>((r) => (end = r));
      const { h } = hooks({
        say: (s) => void log.push(`say:${s}`),
        react: (s) => {
          log.push(`react:${s}`);
          return said;
        },
        wait: async (ms) => void log.push(`wait:${ms}`),
        go: (sol) => void log.push(sol ? "go:solution" : "go:on"),
      });
      const run = runAfterAnswer({ kind: "qcm", correct }, h);
      await Promise.resolve();
      expect(log).toEqual([`react:${correct ? "bonne" : "erreur"}`]); // nothing goes on meanwhile
      end();
      await run;
      expect(log).toEqual([`react:${correct ? "bonne" : "erreur"}`, `wait:${RESUME_PAUSE_MS}`, correct ? "go:on" : "go:solution"]);
    }
  });

  it("Gribou asked: Gribou reacts, never the tutor too", async () => {
    const log: string[] = [];
    const { h } = hooks({ react: (s) => void log.push(`react:${s}`), gribou: (v) => void log.push(`gribou:${v}`), go: () => void log.push("go") });
    await runAfterAnswer({ kind: "qcm", correct: false }, h);
    expect(log).toEqual(["gribou:faux", "go"]);
  });

  it("« Je ne sais pas » keeps its relance (not a reaction)", async () => {
    const { h, log } = hooks({ react: () => void log.push("react") });
    await runAfterAnswer({ kind: "ne_sais_pas" }, h);
    expect(log[0]).toBe("say:ne_sais_pas");
  });

  it("the student moved during the reaction: the lesson does not go on", async () => {
    let alive = true;
    const { h, log } = hooks({ react: () => void (alive = false), alive: () => alive });
    expect(await runAfterAnswer({ kind: "qcm", correct: true }, h)).toBe(false);
    expect(log.some((l) => l.startsWith("go"))).toBe(false);
  });

  it("helpers: situation, cache only, fallbacks, reading time", () => {
    expect(reactionOf(true)).toBe("bonne");
    expect(reactionOf(false)).toBe("erreur");
    expect(isReaction("presque")).toBe(true);
    expect(isReaction("indice")).toBe(false);
    expect(cachedOnly("/api/voix/tuteurs/lea/dire/bonne.1")).toBe("/api/voix/tuteurs/lea/dire/bonne.1?cache=seul");
    expect(cachedOnly("/x?a=1")).toBe("/x?a=1&cache=seul");
    expect(TUTOR_FALLBACK.bonne).toBe("Exactement !");
    expect(TUTOR_FALLBACK.erreur).toBe("Pas tout à fait…");
    expect(GRIBOU_FALLBACK.faux).toBeTruthy();
    expect(readingMs("Exactement !")).toBeGreaterThanOrEqual(1000);
    expect(readingMs("x".repeat(500))).toBe(2500);
  });
});
