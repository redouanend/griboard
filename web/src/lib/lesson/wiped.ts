// I3: what the tutor said it erases is erased. The decision of an intervention carries the
// ids of the board it erases (`effacer`, checked by the API against the board sent); the
// browser takes them off the board shown, with everything drawn inside a figure erased, and
// the marks on them. Pure, tested by Vitest.

import type { BoardState } from "@/lib/board/state";

/** The ids to erase from an answer of the API (anything else: none). */
export function readErase(raw: unknown): string[] {
  if (!Array.isArray(raw)) return [];
  return [...new Set(raw.filter((x): x is string => typeof x === "string" && x.length > 0 && x.length <= 60))].slice(0, 6);
}

/** R10 (feedback 67): « efface le tableau »: every element shown (written, even partly), but
 * the post-it « Au programme » (the plan stays in view) and the « À toi » boxes. */
export function wipeAllIds(els: readonly { id: string; draw: number; erase: number; isAsk?: boolean }[]): string[] {
  return els.filter((e) => e.draw > 0 && e.erase < 1 && !e.isAsk && !e.id.startsWith("g_prog")).map((e) => e.id);
}

/** The board without the elements erased by the tutor (and what was drawn inside them). */
export function wipedBoard(state: BoardState, wiped: readonly string[]): BoardState {
  if (!wiped.length) return state;
  const gone = new Set(wiped);
  for (const e of state.els) {
    const within = (e.el as unknown as { in?: unknown }).in;
    if (typeof within === "string" && gone.has(within)) gone.add(e.id);
  }
  if (!state.els.some((e) => gone.has(e.id))) return state;
  return {
    ...state,
    els: state.els.filter((e) => !gone.has(e.id)),
    marks: state.marks.filter((m) => !gone.has(m.target)),
  };
}
