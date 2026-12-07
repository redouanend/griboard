import { describe, expect, it } from "vitest";

import { FIL_START, filAnswer, filReducer } from "./fil";
import { passing, twice } from "./retry";

const step = { id: "s2", kind: "explain", beats: [{ say: "Suite.", do: [] }] };

describe("S13z: a passing 500 on the next step", () => {
  it("a 500 then a success: the step comes, no card", async () => {
    const answers = [{ type: "error", reason: "erreur 500", status: 500 }, { type: "step", step, plan: [] }];
    const retried: string[] = [];
    let calls = 0;
    const out = await twice(async () => answers[calls++], { wait: 0, onRetry: (r) => retried.push(r) });
    expect(calls).toBe(2);
    expect(retried).toEqual(["erreur 500"]);
    const action = filAnswer("suite", "s1", out);
    expect(action.type).toBe("next");
    const state = filReducer({ ...FIL_START, id: "L" }, action);
    expect(state.error).toBe("");
  });

  it("two failures: the card, with the last reason", async () => {
    let calls = 0;
    const out = await twice(async () => ({ type: "error", reason: `erreur 500 (${++calls})`, status: 500 }), { wait: 0 });
    expect(calls).toBe(2);
    expect(filAnswer("suite", "s1", out)).toMatchObject({ type: "failed", reason: "erreur 500 (2)" });
  });

  it("a network cut is tried again; a refusal (4xx) is not", async () => {
    let calls = 0;
    const out = await twice(async () => {
      if (!calls++) throw new Error("Failed to fetch");
      return { type: "end" };
    }, { wait: 0 });
    expect(out.type).toBe("end");
    let refused = 0;
    await twice(async () => ({ type: "error", status: 404, reason: (refused++, "inconnue") }), { wait: 0 });
    expect(refused).toBe(1);
    expect(passing({ type: "error", reason: "modèle" })).toBe(true);
    expect(passing({ type: "stale" })).toBe(false);
  });
});
