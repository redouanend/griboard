// R27 (test of 12/12, DECISIONS 12/12 1 h 15): « Retourne à l'étape N » breaks nothing.
// - the title of the lesson and « Au programme » stay as they are on the board;
// - step N is played again as first written: the mini-steps of the interventions (an answer on
//   the board, an example, « Autrement »: `q1`, `q2`…) are not played again (the rest of a step
//   cut by one, `q1t`, is part of that step and is);
// - what an intervention wrote stays where it is on the board, each answer zone with a small
//   cross to take it away;
// - the question of step N (and of the steps after it) waits for a new answer.
import type { BoardState, ElState } from "@/lib/board/state";

/** A mini-step of an intervention (an answer zone), never the rest of a cut step (`q1t`). */
export const isAnswerStep = (id: string): boolean => /^q\d+$/.test(id);

/** The mark of a step skipped by a going back, kept in the player's set of steps whose solution
 * is played (`shown`): `isPlayed` reads it (lib/board/timing.ts). */
export const SKIP = "↷"; // ↷
export const skipKey = (stepId: string): string => SKIP + stepId;

/** What stays on the board, as it is now, when the lesson goes back to the segment `from`: the
 * title and the programme (`g_…`, erased or struck as they are), every element written by a
 * mini-step (and those already carried by an earlier going back), never one the student erased.
 * Carried elements are fully drawn and belong to no segment (`seg` -1). */
export interface Carried {
  els: ElState[];
  /** element id -> the mini-step that wrote it (the cross of its zone takes them away) */
  from: Record<string, string>;
}

export const NO_CARRIED: Carried = { els: [], from: {} };

export function carryOnBack(
  els: readonly ElState[],
  stepOf: (seg: number) => string,
  from: number,
  wiped: readonly string[],
  before: Carried = NO_CARRIED,
): Carried {
  const gone = new Set(wiped);
  const out: ElState[] = [];
  const origin: Record<string, string> = {};
  for (const e of els) {
    if (e.isAsk || gone.has(e.id)) continue;
    if (e.id.startsWith("g_")) {
      out.push({ ...e, seg: -1 });
      continue;
    }
    const step = e.seg < 0 ? before.from[e.id] : stepOf(e.seg);
    if (!step || !isAnswerStep(step) || e.draw <= 0 || e.erase >= 1) continue;
    if (e.seg >= 0 && e.seg < from) continue; // written before step N: the lesson draws it again
    out.push({ ...e, seg: -1, draw: 1, hl: null });
    origin[e.id] = step;
  }
  for (const e of before.els) {
    // carried before and still not on the board (an answer zone of an earlier going back)
    if (!gone.has(e.id) && !out.some((o) => o.id === e.id) && before.from[e.id]) {
      out.push(e);
      origin[e.id] = before.from[e.id];
    }
  }
  return { els: out, from: origin };
}

/** The board of the lesson with what a going back carried: a carried element stands for the
 * lesson's own (the programme as it is now), the ticks of the programme follow the lesson. */
export function withCarried(state: BoardState, carried: Carried): BoardState {
  if (!carried.els.length) return state;
  const mine = new Map(state.els.map((e) => [e.id, e]));
  const ids = new Set(carried.els.map((e) => e.id));
  const kept = carried.els.map((c) => {
    const own = mine.get(c.id);
    return own?.aside ? { ...c, aside: own.aside } : c;
  });
  return { ...state, els: [...state.els.filter((e) => !ids.has(e.id)), ...kept] };
}

/** The steps played again from segment `from` (their answers forgotten) and the mini-steps among
 * them (skipped). */
export function stepsFrom(lesson: readonly { stepId: string }[], from: number): { again: Set<string>; skip: string[] } {
  const again = new Set(lesson.slice(Math.max(0, from)).map((s) => s.stepId));
  return { again, skip: [...again].filter(isAnswerStep) };
}

/** The elements of the answer zone of the steps `steps` (an answer zone and the mini-steps
 * written on it), drawn by the lesson or carried. */
export function zoneElements(els: readonly ElState[], stepOf: (seg: number) => string, carried: Carried, steps: readonly string[]): string[] {
  const mine = new Set(steps);
  return els.filter((e) => !e.isAsk && mine.has(e.seg < 0 ? carried.from[e.id] ?? "" : stepOf(e.seg))).map((e) => e.id);
}

/** A kept copy of the lesson without the mini-steps the student took away (header plan too). */
export function withoutSteps<T extends { header: { plan: { id: string }[] }; steps: { id: string }[] }>(lesson: T, removed: ReadonlySet<string>): T {
  if (!removed.size) return lesson;
  return {
    ...lesson,
    header: { ...lesson.header, plan: lesson.header.plan.filter((p) => !removed.has(p.id)) },
    steps: lesson.steps.filter((s) => !removed.has(s.id)),
  };
}
