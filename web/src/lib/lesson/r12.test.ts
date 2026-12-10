// R12 (point 78): a question typed in the answer box of « À toi » is never judged
import { describe, expect, it } from "vitest";
import { planVerdict } from "./answer-flow";

describe("R12: a question typed at « À toi »", () => {
  it("uses no try and keeps the question awaited", () => {
    const tries = { presque: 0, faux: 1 };
    const plan = planVerdict({ type: "question" }, tries);
    expect(plan.next).toBe("retry");
    expect(plan.tries).toEqual(tries);
    expect(plan.ok).toBeNull();
    expect(plan.correct).toBeNull();
    expect(plan.message).toBe("");
    expect(plan.say).toBeNull();
  });
});
