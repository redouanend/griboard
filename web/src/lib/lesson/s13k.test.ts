import { describe, expect, it } from "vitest";

import { nextExercise } from "./live";

// S13k: the card « On passe à l'exercice N+1 ? » reads the exercise after this lesson in the
// event `lecture` (the reading is kept by the API: nothing is read again)
describe("the next exercise of the document read", () => {
  it("is read from the event", () => {
    expect(nextExercise({ suivant: { index: 1, title: "Exercice 2" } })).toEqual({ index: 1, title: "Exercice 2" });
    expect(nextExercise({ suivant: { index: 2 } })).toEqual({ index: 2, title: "" });
  });
  it("is null on the last exercise, a notion or a wrong value", () => {
    expect(nextExercise({ suivant: null })).toBeNull();
    expect(nextExercise({})).toBeNull();
    expect(nextExercise({ suivant: { index: 0, title: "x" } })).toBeNull();
    expect(nextExercise({ suivant: { index: "1" } })).toBeNull();
    expect(nextExercise({ suivant: { index: 1.5 } })).toBeNull();
  });
});
