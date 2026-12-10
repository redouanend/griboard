// C3: races with a simulated clock: an intervention while a step arrives, a double click, a late
// answer, the board erased then an old step arriving; scenarios T01, T10, T11, T12, T13.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { Scenario } from "@/lib/scenario/types";
import { NO_EDITS, NO_HISTORY, run, withNav } from "./actions";
import { FIL_START, filAnswer, filReducer, playable, type FilAction, type FilState } from "./fil";
import { current, missingOnBoard, readJump, revisionOf, stepNeeds, Turns } from "./versions";

type Step = Scenario["steps"][number];
type Header = Scenario["header"];

const step = (id: string, acts: unknown[] = []): Step =>
  ({ id, beats: [{ say: `Étape ${id}.`, do: acts }] }) as unknown as Step;
const draw = (id: string, near?: string) => ({ do: "draw", el: { id, type: "text", text: id, ...(near ? { at: { near } } : {}) } });
const plan = (ids: string[]) => ids.map((id) => ({ id, title: `Titre ${id}`, kind: "explain", dur: 40 }));
const header = (ids: string[]): Header => ({ title: "Le cône", plan: plan(ids) }) as unknown as Header;

function lesson(ids: string[]): FilState {
  let st = filReducer(FIL_START, { type: "session", id: "f1" });
  st = filReducer(st, { type: "header", header: header(ids) });
  st = filReducer(st, { type: "step", step: step(ids[0], [draw(`${ids[0]}_t`)]) });
  return st;
}
const all = (st: FilState, ...evs: FilAction[]) => evs.reduce(filReducer, st);

/** An answer of the API that comes after `ms` of the simulated clock. */
const later = <T,>(ms: number, value: T) => new Promise<T>((res) => setTimeout(() => res(value), ms));

beforeEach(() => {
  vi.useFakeTimers();
});
afterEach(() => {
  vi.useRealTimers();
});

describe("plan revision", () => {
  it("reads the revision of an answer and stamps each step", () => {
    expect(revisionOf({ revision: 2 })).toBe(2);
    expect(revisionOf({ revision: -1 })).toBeUndefined();
    const st = all(lesson(["s1", "s2"]), { type: "ask", at: "s1", hold: false }, filAnswer("suite", "s1", { type: "step", step: step("s2"), revision: 0 }));
    expect(st.revs.s2).toBe(0);
    expect(current({ lesson: 0 }, { lesson: 1, board: 0, turn: 0 })).toBe(false);
    expect(current(undefined, { lesson: 3, board: 0, turn: 0 })).toBe(true);
  });

  it("T01: a step of the old plan that arrives after a change of plan is never played", async () => {
    let st = lesson(["s1", "s2", "s3"]);
    st = all(st, { type: "ask", at: "s1", hold: false });
    const old = later(800, filAnswer("suite", "s1", { type: "step", step: step("s2"), revision: 0 }));
    // the student changes the plan while s2 is written (revision 1, new ids)
    vi.advanceTimersByTime(300);
    st = filReducer(st, { type: "replan", after: "s1", plan: plan(["s1", "s4", "s5"]) as never, revision: 1 });
    expect(st.lessonRev).toBe(1);
    vi.advanceTimersByTime(600);
    st = filReducer(st, await old);
    expect(st.steps.map((s) => s.id)).toEqual(["s1"]);
    expect(st.busy).toBe(0);
    // the step of the new plan is taken
    st = all(st, { type: "ask", at: "s1", hold: false }, filAnswer("suite", "s1", { type: "step", step: step("s4"), revision: 1 }));
    expect(st.steps.map((s) => s.id)).toEqual(["s1", "s4"]);
    expect(playable(st, 2, st.rev)).toBe(2);
  });

  it("never plays past a step stamped with an older revision", () => {
    let st = all(lesson(["s1", "s2", "s3"]), { type: "ask", at: "s1", hold: false }, filAnswer("suite", "s1", { type: "step", step: step("s2"), revision: 0 }));
    st = { ...st, lessonRev: 1 }; // a revision came by another way (a restore)
    expect(playable(st, 2, st.rev)).toBe(1);
  });

  it("the end of an older plan is dropped too", () => {
    let st = filReducer(lesson(["s1", "s2"]), { type: "replan", after: "s1", plan: plan(["s1", "s3"]) as never, revision: 2 });
    st = all(st, { type: "ask", at: "s1", hold: false }, filAnswer("suite", "s1", { type: "end", revision: 1 }));
    expect(st.last).toBe(false);
  });

  it("a double click: the same step answered twice is laid out once", () => {
    let st = lesson(["s1", "s2"]);
    const a = filAnswer("suite", "s1", { type: "step", step: step("s2"), revision: 0 });
    st = all(st, { type: "ask", at: "s1", hold: false }, { type: "ask", at: "s1", hold: false }, a, a);
    expect(st.steps.map((s) => s.id)).toEqual(["s1", "s2"]);
    expect(st.busy).toBe(0);
    // the older of two calls about the same step is out of date (`latest` of the loader)
    expect(filAnswer("suite", "s1", { type: "step", step: step("s2") }, false, true).type).toBe("dropped");
  });
});

describe("board preconditions", () => {
  const s2 = step("s2", [draw("s2_t", "s1_eq"), { do: "point", id: "s1_fig" }, draw("s2_u"), { do: "circle", id: "s2_u" }, { do: "strike", ids: ["g_prog"] }]);

  it("lists what a step relies on without drawing it", () => {
    expect(stepNeeds(s2).sort()).toEqual(["s1_eq", "s1_fig"]);
    expect(stepNeeds(step("s3", [{ do: "highlight", id: "fig.cabine" }]))).toEqual(["fig"]);
  });

  it("T12: the board erased, then the old step arrives: thrown away, asked again, the undo exact", async () => {
    let st = all(lesson(["s1", "s2", "s3"]), { type: "ask", at: "s1", hold: false });
    const arriving = later(500, filAnswer("suite", "s1", { type: "step", step: s2, revision: 0 }));
    // « efface le tableau » while s2 is written
    const els = [
      { id: "s1_eq", draw: 1, erase: 0 },
      { id: "s1_fig", draw: 1, erase: 0 },
      { id: "g_prog", draw: 1, erase: 0 },
    ];
    const wiped = run(NO_EDITS, NO_HISTORY, [{ nom: "effacer_tout" }], els);
    expect(wiped.edits.wiped.sort()).toEqual(["s1_eq", "s1_fig"]);
    vi.advanceTimersByTime(500);
    st = filReducer(st, await arriving);
    const gone = missingOnBoard(st.steps[1], wiped.edits.wiped);
    expect(gone.sort()).toEqual(["s1_eq", "s1_fig"]);
    st = all(st, { type: "reject", step: "s2" }, { type: "ask", at: "s1", hold: true });
    expect(st.steps.map((s) => s.id)).toEqual(["s1"]);
    expect(playable(st, 1, st.rev)).toBe(1);
    // « non, annule »: the board back exactly as it was; the step written before stays thrown away
    const undone = run(wiped.edits, wiped.history, [{ nom: "annuler" }], els);
    expect(undone.edits).toEqual(NO_EDITS);
    expect(missingOnBoard(s2, undone.edits.wiped)).toEqual([]);
  });

  it("a step that relies on nothing erased is kept (no second payment)", () => {
    expect(missingOnBoard(step("s2", [draw("s2_t")]), ["s1_eq"])).toEqual([]);
  });
});

describe("turns", () => {
  it("an intervention while an older answer arrives: the late one is ignored", async () => {
    const turns = new Turns();
    const heard: string[] = [];
    const ask = async (text: string, ms: number) => {
      const t = turns.begin();
      const out = await later(ms, text);
      if (!turns.late(t)) heard.push(out);
    };
    const a = ask("Pourquoi b est négatif ?", 1000);
    vi.advanceTimersByTime(300);
    const b = ask("non attends, c'est le signe moins", 400);
    vi.advanceTimersByTime(1000);
    await Promise.all([a, b]);
    // T13: one voice only, the latest
    expect(heard).toEqual(["non attends, c'est le signe moins"]);
  });

  it("an answer prepared while the student speaks takes the turn it will become", () => {
    const turns = new Turns();
    const early = turns.next;
    expect(turns.begin()).toBe(early);
    expect(turns.late(early)).toBe(false);
    turns.begin();
    expect(turns.late(early)).toBe(true);
  });
});

describe("moves in the lesson undone", () => {
  it("T10: back to step 2, « annule »: where we were", () => {
    const hist = withNav(NO_HISTORY, NO_EDITS, { kind: "back", from: "s4", to: "s2" });
    const done = run(NO_EDITS, hist, [{ nom: "annuler" }], []);
    expect(done.moves).toEqual([{ nav: { kind: "back", from: "s4", to: "s2" }, dir: "undo" }]);
    expect(done.notes).toEqual(["Annulé"]);
    const redone = run(done.edits, done.history, [{ nom: "retablir" }], []);
    expect(redone.moves[0].dir).toBe("redo");
  });

  it("a jump forward undone gives the plan back and cannot be redone", () => {
    const jump = readJump({ plan: [], saut: { de: "s1", avant: ["Le volume", "La dérivée"] } });
    expect(jump).toEqual({ from: "s1", before: ["Le volume", "La dérivée"] });
    const hist = withNav(NO_HISTORY, NO_EDITS, { kind: "ahead", ...jump! });
    const done = run(NO_EDITS, hist, [{ nom: "annuler" }], []);
    expect(done.moves[0]).toEqual({ nav: { kind: "ahead", from: "s1", before: ["Le volume", "La dérivée"] }, dir: "undo" });
    expect(done.history).toEqual(NO_HISTORY);
    expect(readJump({ plan: [] })).toBeNull();
  });

  it("a move then an erasure: « annule » twice undoes the erasure, then the move", () => {
    const els = [{ id: "s2_t", draw: 1, erase: 0 }];
    let hist = withNav(NO_HISTORY, NO_EDITS, { kind: "back", from: "s3", to: "s2" });
    const erased = run(NO_EDITS, hist, [{ nom: "effacer", cible: "s2_t" }], els);
    hist = erased.history;
    const one = run(erased.edits, hist, [{ nom: "annuler" }], els);
    expect(one.edits.wiped).toEqual([]);
    expect(one.moves).toEqual([]);
    const two = run(one.edits, one.history, [{ nom: "annuler" }], els);
    expect(two.moves.map((m) => m.nav.kind)).toEqual(["back"]);
  });

  it("a mini-step thrown away by the API (stale) releases the lesson held for it", () => {
    const st = all(lesson(["s1", "s2"]), { type: "ask", at: "s1", hold: true }, filAnswer("question", "s1", { type: "stale" }, true));
    expect(st.holding).toBe(0);
    expect(st.steps.map((s) => s.id)).toEqual(["s1"]);
  });
});
