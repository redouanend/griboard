import { describe, expect, it } from "vitest";

import { drawnBoxes, endChoices, marginFree, MAX_PINS, pinStrip, questionPin, shownPins, wordPins } from "./pin-list";

describe("S14f: pins of the right margin", () => {
  it("the question: the last one of the student, struck once the tutor answered", () => {
    expect(questionPin([])).toBeNull();
    const asked = [{ seg: 3, who: "eleve" as const, text: " pourquoi on néglige l'air ? ", ask: true }];
    expect(questionPin(asked)).toEqual({ kind: "question", text: "pourquoi on néglige l'air ?", seg: 3, done: false });
    expect(questionPin([...asked, { seg: 3, who: "tuteur" as const, text: "Parce que…" }])?.done).toBe(true);
    const again = [...asked, { seg: 3, who: "tuteur" as const, text: "…" }, { seg: 7, who: "eleve" as const, text: "et g ?", ask: true }];
    expect(questionPin(again)).toMatchObject({ text: "et g ?", seg: 7, done: false });
  });

  it("B0g: only real questions are pinned (not « 5 », not the confidence scale)", () => {
    const scale = { seg: 4, who: "eleve" as const, text: "Je crois avoir compris" };
    const answer = { seg: 5, who: "eleve" as const, text: "5" };
    expect(questionPin([scale])).toBeNull();
    expect(questionPin([answer])).toBeNull();
    const before = { seg: 2, who: "eleve" as const, text: "et la masse ?", ask: true };
    const answered = { seg: 2, who: "tuteur" as const, text: "Elle n'intervient pas." };
    expect(questionPin([before, answered, scale, answer])).toMatchObject({ text: "et la masse ?", done: true });
  });

  it("a new word: at the first segment of its step, once, only when its step started", () => {
    const segs = [{ stepId: "s1" }, { stepId: "s1" }, { stepId: "s2" }, { stepId: "s3" }];
    const steps = [
      { id: "s1", word: { term: "Chute libre", definition: "mouvement sous la seule action du poids" } },
      { id: "s2", word: null },
      { id: "s3", word: { term: "chute libre", definition: "redite" } },
      { id: "s4", word: { term: "Portée", definition: "distance parcourue à l'horizontale" } },
    ];
    expect(wordPins(steps, segs, 0)).toEqual([{ kind: "word", term: "Chute libre", definition: "mouvement sous la seule action du poids", seg: 0 }]);
    expect(wordPins(steps, segs, 3)).toHaveLength(1); // the same term again: kept once; s4 not written yet
    expect(wordPins([{ id: "s2", word: { term: "Portée", definition: "d" } }], segs, 1)).toEqual([]);
  });

  it("three pins at most: statement, question, then the latest words", () => {
    const words = wordPins(
      [{ id: "a", word: { term: "A", definition: "a" } }, { id: "b", word: { term: "B", definition: "b" } }, { id: "c", word: { term: "C", definition: "c" } }],
      [{ stepId: "a" }, { stepId: "b" }, { stepId: "c" }], 2);
    expect(shownPins(null, null, words).map((p) => p.kind === "word" && p.term)).toEqual(["A", "B", "C"]);
    const q = questionPin([{ seg: 1, who: "eleve", text: "?!", ask: true }]);
    const all = shownPins({ title: "Saut à ski", thumbnail: "/t.png" }, q, words);
    expect(all).toHaveLength(MAX_PINS);
    expect(all.map((p) => p.kind)).toEqual(["statement", "question", "word"]);
    expect(all[2]).toMatchObject({ term: "C" });
    expect(shownPins({ title: "", thumbnail: "" }, null, [])).toEqual([]);
  });

  it("the margin is free only when nothing drawn is under the column of pins", () => {
    const strip = pinStrip([0, 1000, 1600, 900], 1280, 720);
    expect(strip[0]).toBeCloseTo(1600 - (1600 * 290) / 1280);
    expect(strip[1]).toBeCloseTo(1000 + 90);
    expect(strip[3]).toBeCloseTo(500);
    expect(marginFree(strip, [[100, 1100, 800, 300]])).toBe(true); // the text column
    expect(marginFree(strip, [[1300, 1200, 250, 200]])).toBe(false); // an aside block at this height
    expect(marginFree(strip, [[1300, 1700, 250, 200]])).toBe(true); // lower: free
    expect(marginFree(strip, [[900, 1050, 500, 400]])).toBe(false); // a wide figure
  });

  it("the boxes drawn: not the erased ones, an aside with its card, a figure for its inner texts", () => {
    const layout = {
      t: { box: [0, 0, 10, 10] as [number, number, number, number] },
      a: { box: [50, 0, 10, 10] as [number, number, number, number], aside: [40, 0, 30, 30] as [number, number, number, number] },
      inner: { box: [5, 5, 1, 1] as [number, number, number, number], in: "fig" },
      gone: { box: [0, 90, 10, 10] as [number, number, number, number] },
    };
    const els = [
      { id: "t", draw: 1, erase: 0 }, { id: "a", draw: 0.2, erase: 0 }, { id: "inner", draw: 1, erase: 0 },
      { id: "gone", draw: 1, erase: 1 }, { id: "later", draw: 0, erase: 0 },
    ];
    expect(drawnBoxes(els, layout)).toEqual([[0, 0, 10, 10], [40, 0, 30, 30]]);
  });

  it("the end card offers only what exists", () => {
    expect(endChoices(true)).toEqual(["next", "review", "new"]);
    expect(endChoices(false)).toEqual(["review", "new"]);
  });
});
