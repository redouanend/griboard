// R10: the lesson after an answer (feedback 65), the whole board erased (feedback 67).
import { describe, expect, it } from "vitest";

import { readDecision, waitsAfter } from "./chat";
import { wipeAllIds } from "./wiped";

const d = (reprise: string, extra: Record<string, unknown> = {}) =>
  readDecision({ intentions: ["question_cours"], reponse: "repondre", reprise, actions: [], ...extra });

describe("R10 (65): the lesson goes on after the answer", () => {
  it("resumes after an oral answer, even when the model said « attendre » with no question", () => {
    expect(waitsAfter(d("auto"), "La pente, c'est la dérivée.")).toBeNull();
    expect(waitsAfter(d("attendre"), "La pente, c'est la dérivée.")).toBeNull();
    expect(waitsAfter(d("replanifier"), "On passe à la loi 2.")).toBeNull();
  });
  it("waits for a pause or « attends » asked", () => {
    expect(waitsAfter(d("hold"), "")).toBe("pause");
    expect(waitsAfter(d("attendre", { actions: ["pause"] }), "")).toBe("pause");
  });
  it("waits with the answer box open when the answer ends on a question", () => {
    expect(waitsAfter(d("attendre"), "C'est la dérivée. Tu vois pourquoi ?")).toBe("question");
    expect(waitsAfter(d("auto"), "C'est la dérivée.", "C'est plus clair ?")).toBe("question");
    expect(waitsAfter(d("attendre", { reponse: "preciser" }), "Tu parles de quelle formule")).toBe("question");
  });
  it("never resumes by itself on a missing or invalid decision (I2)", () => {
    expect(waitsAfter(readDecision(null), "x")).toBe("pause");
  });
});

describe("R10 (67): « efface le tableau » erases everything shown", () => {
  it("keeps the programme and the « À toi » boxes, leaves what is not drawn yet", () => {
    const els = [
      { id: "g_prog", draw: 1, erase: 0 },
      { id: "s1_t", draw: 1, erase: 0 },
      { id: "s1_fig", draw: 1, erase: 0 },
      { id: "s1_eq", draw: 0.4, erase: 0 },
      { id: "s2_t", draw: 0, erase: 0 },
      { id: "s1_ask", draw: 1, erase: 0, isAsk: true },
      { id: "s1_old", draw: 1, erase: 1 },
    ];
    expect(wipeAllIds(els)).toEqual(["s1_t", "s1_fig", "s1_eq"]);
  });
});
