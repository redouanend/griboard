// Previous boards of a lesson: they shrink into a stack of thumbnails in the top-left corner
// of the board shown; a click unrolls the stack, a click on a thumbnail opens that board over
// the current one, a cross closes it; the thumbnails can be hidden.
import type { Scenario } from "@/lib/scenario/types";

import type { Segment } from "@/lib/board/timing";

/** Board index of each segment (same counting as stateAt: a step with `board` opens one). */
export function boardOfSegments(scenario: Scenario, lesson: Segment[]): number[] {
  const firstOfStep = new Map<number, number>();
  let board = -1;
  scenario.steps.forEach((s, i) => {
    if (s.board) board++;
    firstOfStep.set(i, Math.max(0, board));
  });
  return lesson.map((sg) => firstOfStep.get(sg.step) ?? 0);
}

export interface StackState {
  board: number; // board shown (the previous ones are 0 .. board - 1)
  unrolled: boolean; // the stack is unrolled to choose a board
  opened: number | null; // previous board shown big over the current one
  hidden: boolean; // thumbnails hidden by the student
  shrinking: number | null; // board that is shrinking into the corner (short animation)
}

export type StackAction =
  | { type: "board"; board: number } // the lesson is now on this board
  | { type: "toggle" } // click on the stack
  | { type: "open"; board: number }
  | { type: "close" }
  | { type: "hide"; hidden: boolean }
  | { type: "shrunk" }; // end of the shrinking animation

export const initialStack = (board = 0): StackState => ({
  board,
  unrolled: false,
  opened: null,
  hidden: false,
  shrinking: null,
});

export function stackReducer(s: StackState, a: StackAction): StackState {
  switch (a.type) {
    case "board":
      if (a.board === s.board) return s;
      // forward by one: the old board shrinks; any other jump (back, restart, skip): none
      return {
        ...s,
        board: a.board,
        unrolled: false,
        opened: null,
        shrinking: a.board === s.board + 1 ? s.board : null,
      };
    case "toggle":
      if (s.board === 0 || s.hidden) return s;
      return { ...s, unrolled: !s.unrolled };
    case "open":
      if (a.board < 0 || a.board >= s.board) return s;
      return { ...s, opened: a.board, unrolled: false };
    case "close":
      return { ...s, opened: null };
    case "hide":
      return { ...s, hidden: a.hidden, unrolled: false };
    case "shrunk":
      return { ...s, shrinking: null };
  }
}

/** Thumbnails in the stack, most recent first (the top of the stack). */
export function stackBoards(s: StackState): number[] {
  const out: number[] = [];
  for (let b = s.board - 1; b >= 0; b--) out.push(b);
  return out;
}

/** Last played segment of board `b`, up to segment `upTo` (-1 if none). */
export function lastSegmentOfBoard(
  boards: number[],
  lesson: Segment[],
  shown: ReadonlySet<string>,
  b: number,
  upTo: number,
): number {
  for (let i = Math.min(upTo, lesson.length - 1); i >= 0; i--) {
    const sg = lesson[i];
    if (boards[i] === b && (sg.kind !== "solution" || shown.has(sg.stepId))) return i;
  }
  return -1;
}
