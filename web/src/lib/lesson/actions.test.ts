import { describe, expect, it } from "vitest";
import { editedBoard, keptOnBack, NO_EDITS, NO_HISTORY, readActs, run, sizedView } from "./actions";
import { pagesView } from "@/lib/board/Board";
import type { BoardState } from "@/lib/board/state";

const els = [
  { id: "g_prog", draw: 1, erase: 0, seg: 0 },
  { id: "s1_t", draw: 1, erase: 0, seg: 1 },
  { id: "s2_eq", draw: 1, erase: 0, seg: 4 },
  { id: "ask:s2", draw: 1, erase: 0, seg: 5, isAsk: true },
];

describe("C2 board actions", () => {
  it("reads only the actions of the register", () => {
    expect(readActs([{ nom: "annuler" }, { nom: "exporter" }, "x", { nom: "couleur", cible: "a", valeur: "rouge" }])).toEqual([
      { nom: "annuler" },
      { nom: "couleur", cible: "a", valeur: "rouge" },
    ]);
    expect(readActs(null)).toEqual([]);
  });

  it("erases the whole board (programme and « À toi » kept), undoes and redoes on several levels", () => {
    let d = run(NO_EDITS, NO_HISTORY, [{ nom: "effacer", cible: "s1_t" }], els);
    expect(d.edits.wiped).toEqual(["s1_t"]);
    d = run(d.edits, d.history, [{ nom: "effacer_tout" }], els);
    expect(d.edits.wiped).toEqual(["s1_t", "s2_eq"]);
    expect(d.notes).toEqual(["Tableau effacé"]);
    d = run(d.edits, d.history, [{ nom: "annuler" }], els); // T12: exact restoration
    expect(d.edits.wiped).toEqual(["s1_t"]);
    d = run(d.edits, d.history, [{ nom: "annuler" }], els);
    expect(d.edits.wiped).toEqual([]);
    const none = run(d.edits, d.history, [{ nom: "annuler" }], els);
    expect(none.failed).toBe("Il n'y a rien à annuler.");
    d = run(d.edits, d.history, [{ nom: "retablir" }, { nom: "retablir" }], els);
    expect(d.edits.wiped).toEqual(["s1_t", "s2_eq"]);
    expect(run(d.edits, d.history, [{ nom: "retablir" }], els).failed).toBe("Il n'y a rien à rétablir.");
  });

  it("a compound request is one transaction; a new change drops what could be redone", () => {
    let d = run(NO_EDITS, NO_HISTORY, [{ nom: "surligner", cible: "s2_eq" }, { nom: "couleur", cible: "s2_eq", valeur: "rouge" }, { nom: "ecriture", valeur: "plus" }], els);
    expect(d.history.past).toHaveLength(1);
    expect(d.edits).toMatchObject({ marks: ["s2_eq"], colors: { s2_eq: "rouge" }, size: 1.25 });
    d = run(d.edits, d.history, [{ nom: "annuler" }], els);
    expect(d.edits).toEqual(NO_EDITS);
    d = run(d.edits, d.history, [{ nom: "ecriture", valeur: "moins" }], els);
    expect(d.history.future).toHaveLength(0);
    expect(d.edits.size).toBe(0.8);
    expect(run(d.edits, d.history, [{ nom: "ecriture", valeur: "moins" }], els).failed).toMatch(/plus petite/);
  });

  it("an element absent is never acted on (said in one sentence)", () => {
    const d = run(NO_EDITS, NO_HISTORY, [{ nom: "effacer", cible: "nope" }], els);
    expect(d.edits).toBe(NO_EDITS);
    expect(d.history.past).toHaveLength(0);
    expect(d.failed).toMatch(/Je ne trouve pas/);
  });

  it("back to a step keeps what was erased on purpose before it (R10 (d))", () => {
    const edits = { ...NO_EDITS, wiped: ["s1_t", "s2_eq"], marks: ["s2_eq"] };
    expect(keptOnBack(edits, els, 3)).toMatchObject({ wiped: ["s1_t"], marks: [] });
  });

  it("highlights through the board state, sizes the views", () => {
    const state = { els: [{ id: "s2_eq", hl: null, el: {} }, { id: "s1_t", hl: null, el: {} }], marks: [] } as unknown as BoardState;
    const out = editedBoard(state, { ...NO_EDITS, wiped: ["s1_t"], marks: ["s2_eq"] });
    expect(out.els.map((e) => [e.id, e.hl?.p])).toEqual([["s2_eq", 1]]);
    expect(sizedView([0, 100, 1600, 900], 1.25, 1600)).toEqual([160, 100, 1280, 720]);
    expect(sizedView([0, 100, 1600, 900], 1, 1600)).toEqual([0, 100, 1600, 900]);
    expect(pagesView(1, undefined)).toBe("0 0 1600 900");
    expect(pagesView(2, { box: [1500, 800, 100, 100] })).toBe("800 450 800 450");
  });
});
