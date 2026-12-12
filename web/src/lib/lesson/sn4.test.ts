// SN4: the progressive hints (R33: the confidence scale « Où en es-tu ? » removed).
import { describe, expect, it } from "vitest";
import { NO_TRIES, planVerdict, WRONG_MAX, type Judged } from "./answer-flow";

describe("progressive hints (SN4)", () => {
  const wrong = (extra: Partial<Extract<Judged, { type: "verdict" }>> = {}): Judged => ({ type: "verdict", verdict: "faux", ...extra });
  it("the model's relance: a lead, a reminder, then a part of the solution with the solution", () => {
    const said = { relance: "Regarde la forme.", voice: { url: "/r.mp3" } };
    const a = planVerdict(wrong(said), NO_TRIES, 1);
    const b = planVerdict(wrong(said), a.tries, 1);
    const c = planVerdict(wrong(said), b.tries, 1);
    expect([a.next, b.next, c.next]).toEqual(["hint", "hint", "solution"]);
    expect(c.tries.faux).toBe(WRONG_MAX);
    expect(c.voiceUrl).toBe("/r.mp3"); // the part of the solution is said, then the solution shown
  });
  it("the code's verdict: one try per hint of the question, then the solution", () => {
    const one = planVerdict(wrong(), NO_TRIES, 1);
    expect(one).toMatchObject({ next: "hint", say: "erreur" });
    expect(planVerdict(wrong(), one.tries, 1)).toMatchObject({ next: "solution", say: "solution" }); // as before SN4
    const two = planVerdict(wrong(), one.tries, 2);
    expect(two).toMatchObject({ next: "hint", say: "indice" }); // the 2nd hint: one more try
    expect(planVerdict(wrong(), two.tries, 2)).toMatchObject({ next: "solution", say: "solution" });
  });
  it("never more than three wrong answers, whatever the hints", () => {
    let tries = NO_TRIES;
    const nexts: string[] = [];
    for (let i = 0; i < 4; i++) {
      const p = planVerdict(wrong({ relance: "Encore." }), tries, 9);
      nexts.push(p.next);
      tries = p.tries;
    }
    expect(nexts).toEqual(["hint", "hint", "solution", "solution"]);
  });
  it("« presque » keeps its single extra try, and none after a wrong answer", () => {
    const p = planVerdict({ type: "verdict", verdict: "presque", relance: "Presque." });
    expect(p.next).toBe("retry");
    expect(planVerdict({ type: "verdict", verdict: "presque" }, p.tries).next).toBe("solution");
  });
});
