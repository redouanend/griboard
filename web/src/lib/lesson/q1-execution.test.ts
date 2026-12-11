// Q1 (« exécuter »): the edge cases of each board action, carried out by the code (`run`).
import { describe, expect, it } from "vitest";
import { keptOnBack, NO_EDITS, NO_HISTORY, run, shownIds, withNav, withUi } from "./actions";
import { oralBoard } from "./oral";

const els = [
  { id: "g_prog", draw: 1, erase: 0, seg: 0 },
  { id: "s1_t", draw: 1, erase: 0, seg: 1 },
  { id: "s1_fig", draw: 1, erase: 0, seg: 2 },
  { id: "s2_eq", draw: 1, erase: 0, seg: 4 },
  { id: "ask:s2", draw: 1, erase: 0, seg: 5, isAsk: true },
];

describe("Q1 board actions, edge cases", () => {
  it("erasing an empty board: one sentence, nothing in the history", () => {
    const empty = [{ id: "g_prog", draw: 1, erase: 0, seg: 0 }];
    const d = run(NO_EDITS, NO_HISTORY, [{ nom: "effacer_tout" }], empty);
    expect(d.failed).toBe("Le tableau est déjà vide.");
    expect(d.edits).toBe(NO_EDITS);
    expect(d.history.past).toHaveLength(0);
    // everything already erased: the same
    const wiped = run(NO_EDITS, NO_HISTORY, [{ nom: "effacer_tout" }], els);
    const again = run(wiped.edits, wiped.history, [{ nom: "effacer_tout" }], els);
    expect(again.failed).toBe("Le tableau est déjà vide.");
    expect(again.history.past).toHaveLength(1);
  });

  it("going back from step 1: nothing erased before it is kept, the step plays again whole", () => {
    const d = run(NO_EDITS, NO_HISTORY, [{ nom: "effacer", cible: "s1_fig" }], els);
    expect(keptOnBack(d.edits, els, 1).wiped).toEqual([]);
    // the move joins the history: « annule » brings back where we were
    const h = withNav(d.history, d.edits, { kind: "back", from: "s1", to: "s1" });
    const undo = run(d.edits, h, [{ nom: "annuler" }], els);
    expect(undo.moves).toEqual([{ nav: { kind: "back", from: "s1", to: "s1" }, dir: "undo" }]);
    expect(undo.edits).toBe(d.edits);
  });

  it("« remets » with nothing to put back: one sentence, nothing changed", () => {
    const d = run(NO_EDITS, NO_HISTORY, [{ nom: "annuler" }], els);
    expect(d.failed).toBe("Il n'y a rien à annuler.");
    expect(d.edits).toBe(NO_EDITS);
    expect(d.notes).toEqual([]);
    expect(run(NO_EDITS, NO_HISTORY, [{ nom: "retablir" }], els).failed).toBe("Il n'y a rien à rétablir.");
  });

  it("two orders in a row: two levels of history, undone one by one", () => {
    let d = run(NO_EDITS, NO_HISTORY, [{ nom: "effacer", cible: "s1_fig" }], els);
    d = run(d.edits, d.history, [{ nom: "effacer_tout" }], els);
    expect(d.edits.wiped).toEqual(["s1_fig", "s1_t", "s2_eq"]);
    expect(d.history.past).toHaveLength(2);
    d = run(d.edits, d.history, [{ nom: "annuler" }], els);
    expect(d.edits.wiped).toEqual(["s1_fig"]);
    d = run(d.edits, d.history, [{ nom: "annuler" }], els);
    expect(d.edits.wiped).toEqual([]);
    // the same order twice in one decision: done once, the second one said impossible
    const twice = run(NO_EDITS, NO_HISTORY, [{ nom: "effacer_tout" }, { nom: "effacer_tout" }], els);
    expect(twice.edits.wiped).toHaveLength(3);
    expect(twice.history.past).toHaveLength(1);
    expect(twice.failed).toBe("Le tableau est déjà vide.");
    // a setting then a board change: « remets » undoes the board change first
    const ui = withUi(NO_HISTORY, NO_EDITS, { name: "vitesse", before: 1, after: 0.85 });
    const both = run(NO_EDITS, ui, [{ nom: "effacer", cible: "s2_eq" }], els);
    const back = run(both.edits, both.history, [{ nom: "annuler" }], els);
    expect(back.edits.wiped).toEqual([]);
    expect(back.ui).toEqual([]);
    expect(run(back.edits, back.history, [{ nom: "annuler" }], els).ui).toEqual([{ name: "vitesse", value: 1 }]);
  });

  it("erase, put back, erase: the same board, nothing left to redo", () => {
    let d = run(NO_EDITS, NO_HISTORY, [{ nom: "effacer_tout" }], els);
    const first = d.edits.wiped;
    d = run(d.edits, d.history, [{ nom: "annuler" }], els);
    expect(d.edits.wiped).toEqual([]);
    expect(d.history.future).toHaveLength(1);
    d = run(d.edits, d.history, [{ nom: "effacer_tout" }], els);
    expect(d.edits.wiped).toEqual(first);
    expect(d.history.future).toHaveLength(0);
    expect(run(d.edits, d.history, [{ nom: "retablir" }], els).failed).toBe("Il n'y a rien à rétablir.");
    expect(shownIds(els, d.edits.wiped)).toEqual([]);
  });

  it("the board of a trace: ids visible (programme and « À toi » left out), step and time", () => {
    const wiped = ["s1_t"];
    expect(oralBoard(els, wiped, "s2", 3.456)).toEqual({ ids: ["s1_fig", "s2_eq"], etape: "s2", temps: 3.5 });
  });
});
