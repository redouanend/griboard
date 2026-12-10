// R13 (point 80): after the answer to a question, the bar is « Ta réponse » again when the
// question of the step is still open
import { describe, expect, it } from "vitest";
import { afterHand } from "./answer-flow";

describe("R13: what follows an intervention", () => {
  it("gives the answer box back when the question of the step is open", () => {
    // the test of 10/12 20 h 25: the answer ended on a question (« … combien de points ? »)
    expect(afterHand(true, { hold: true, asks: true })).toBe("answer");
    expect(afterHand(true, { check: true })).toBe("answer");
    expect(afterHand(true, { hold: true })).toBe("answer");
    expect(afterHand(true, {})).toBe("answer");
  });
  it("keeps the check, the box or the pause otherwise (as before)", () => {
    expect(afterHand(false, { check: true, hold: true, asks: true })).toBe("check");
    expect(afterHand(false, { hold: true, asks: true })).toBe("await");
    expect(afterHand(false, { hold: true })).toBe("pause");
    expect(afterHand(false, {})).toBe("resume");
  });
});
