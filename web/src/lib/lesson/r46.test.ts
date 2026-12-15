// R46: corrections of the review V5 (docs/revue/V5-relecture-1512.md), browser side.
// - point 4: `unprefixed` keeps real titles whole (same cases as the API:
//   api/tests/fixtures/titres_cas.json);
// - point 9: the reprise of a wrong answer is asked at the final verdict, before the relance
//   and the reading pause (they hide the wait), and never asked twice.
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

import type { Step } from "@/lib/scenario/types";
import { askedAtVerdict, planVerdict, runAfterAnswer, runVerdict, VERDICT_READ_MS, type Judged, type VerdictHooks } from "./answer-flow";
import { FIL_START, filReducer, playable, type FilAction, type FilState } from "./fil";
import { listPrefix, unprefixed } from "./titres";
import { nextText } from "./transitions";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..", "..", "..");
const CASES = (JSON.parse(readFileSync(join(root, "api", "tests", "fixtures", "titres_cas.json"), "utf-8")) as { cases: [string, string][] }).cases;

describe("R46 point 4: the list prefixes (twin of api/app/scenario/titres.py)", () => {
  it.each(CASES)("« %s » → « %s »", (title, clean) => {
    expect(unprefixed(title)).toBe(clean);
    expect(!!listPrefix(title)).toBe(clean !== title);
  });

  it("the passage says a real title whole", () => {
    for (const title of ["30° et 60° : valeurs remarquables", "x - 3 = 0 : on résout", "10 - 3x = 1", "a - b au carré"]) {
      expect(nextText(title)).toContain(title);
    }
  });
});

/** A clock moved by the relance (`relanceMs`) and by the waits; every hook is logged. */
function flow(relanceMs: number, alive = true) {
  const log: string[] = [];
  let clock = 0;
  const hooks: VerdictHooks = {
    say: async () => {
      clock += relanceMs;
      log.push(`said@${clock}`);
    },
    play: async () => {
      clock += relanceMs;
      log.push(`played@${clock}`);
    },
    wait: async (ms) => {
      log.push(`wait:${ms}`);
      clock += ms;
    },
    alive: () => alive,
    hint: () => log.push("hint"),
    go: (withSolution) => log.push(`go:${withSolution ? "solution" : "on"}@${clock}`),
    ready: (withSolution) => log.push(`ready:${withSolution ? "solution" : "on"}@${clock}`),
    shownAt: 0,
    now: () => clock,
  };
  return { log, hooks };
}

const wrong = (extra: Partial<Extract<Judged, { type: "verdict" }>> = {}): Judged => ({ type: "verdict", verdict: "faux", relance: "Pas tout à fait.", ...extra });

describe("R46 point 9: what follows a question is asked at its final verdict", () => {
  it("a wrong answer that ends the question: the call leaves before the relance and the reading pause", async () => {
    const plan = planVerdict(wrong({ fin: true, voice: { url: "/r.mp3" } }));
    expect(plan.next).toBe("solution");
    const f = flow(300);
    await runVerdict(plan, f.hooks);
    expect(f.log).toEqual(["ready:solution@0", "played@300", `wait:${VERDICT_READ_MS - 300}`, `go:solution@${VERDICT_READ_MS}`]);
    // the whole relance and the pause (VERDICT_READ_MS at least) are time for the reprise
    const at = (prefix: string) => Number(f.log.find((l) => l.startsWith(prefix))!.split("@")[1]);
    expect(at("go:") - at("ready:")).toBeGreaterThanOrEqual(VERDICT_READ_MS);
  });

  it("the last wrong answer (the 3rd): asked at once too; a right answer as well", async () => {
    const f = flow(1000);
    await runVerdict(planVerdict(wrong({ relance: "" }), { presque: 0, faux: 2 }, 1), f.hooks);
    expect(f.log[0]).toBe("ready:solution@0");
    const g = flow(1000);
    await runVerdict(planVerdict({ type: "verdict", verdict: "juste", relance: "Bien vu !" }), g.hooks);
    expect(g.log[0]).toBe("ready:on@0");
    expect(g.log.at(-1)).toBe(`go:on@${VERDICT_READ_MS}`);
  });

  it("a verdict that is not final asks nothing: one more try, a hint, step by step, the student gone", async () => {
    const first = flow(300);
    expect(await runVerdict(planVerdict(wrong()), first.hooks)).toBe("hint"); // 1st wrong answer
    const almost = flow(300);
    expect(await runVerdict(planVerdict({ type: "verdict", verdict: "presque", relance: "Presque." }), almost.hooks)).toBe("retry");
    const stepMode = flow(300);
    await runVerdict(planVerdict(wrong({ fin: true })), stepMode.hooks, true);
    const gone = flow(300, false);
    await runVerdict(planVerdict(wrong({ fin: true })), gone.hooks);
    for (const f of [first, almost, stepMode, gone]) expect(f.log.some((l) => l.startsWith("ready"))).toBe(false);
  });

  it("a clicked choice is final at once", async () => {
    const f = flow(300);
    await runAfterAnswer({ kind: "qcm", correct: false }, { ...f.hooks, say: f.hooks.say });
    expect(f.log[0]).toBe("ready:solution@0");
    expect(f.log.at(-1)).toBe(`go:solution@${VERDICT_READ_MS}`);
  });

  it("nothing is asked twice when the lesson leaves the question, unless something changed", () => {
    const early = { step: "s3", shown: true, seq: 7 };
    expect(askedAtVerdict(early, "s3", true, 7)).toBe(true);
    expect(askedAtVerdict(early, "s3", true, 8)).toBe(false); // a later call about s3 (a question of the student)
    expect(askedAtVerdict(early, "s3", false, 7)).toBe(false); // another decision
    expect(askedAtVerdict(early, "s4", true, 7)).toBe(false);
    expect(askedAtVerdict(null, "s3", true, 7)).toBe(false); // step by step: asked at « Continuer »
    expect(askedAtVerdict({ ...early, seq: 0 }, "s3", true, undefined)).toBe(false); // the call never left
  });

  it("the step that came before the decision waits for the layout without the hidden solution", () => {
    const step = (id: string) => ({ id, kind: "explain", beats: [] }) as unknown as Step;
    const run = (actions: FilAction[], from: FilState) => actions.reduce(filReducer, from);
    const base: FilState = { ...FIL_START, id: "L", started: true, steps: [step("s1"), step("s2")], rev: 3 };
    // asked at the verdict of s2 (held), answered, then the question is left without its solution
    const got = run([{ type: "ask", at: "s2", hold: true }, { type: "next", after: "s2", step: step("s3"), hold: true }], base);
    expect(playable(got, 3, got.rev)).toBe(3);
    const left = filReducer(got, { type: "decided", step: "s2", shown: false });
    expect(left.hidden).toEqual(["s2"]);
    expect(playable(left, 3, got.rev)).toBe(2); // the preparation is older than the decision
    expect(playable(left, 3, left.rev)).toBe(3);
    // the solution shown: nothing changes
    expect(filReducer(got, { type: "decided", step: "s2", shown: true })).toBe(got);
  });
});
