import type { BlockActionName } from "@/lib/board/Board";

// S13b: the actions on a block of the notebook (« Expliquer ça », « Plus simple », « Exemple »):
// when the bar shows (pure, tested by Vitest); Board draws it, LessonScreen runs the action.

/** The bar shows during a live lesson, started, with no question « À toi » open (no help on an
 * answer awaited), no intervention and no « Autrement » under way. */
export function blockBarOn(s: { live: boolean; started: boolean; waiting: boolean; hand: string; cutting: boolean }): boolean {
  return s.live && s.started && !s.waiting && !s.hand && !s.cutting;
}

export const PRESS_SLOP = 10; // px: a finger that moves more pans the notebook (no long press)

/** A long press is cancelled once the finger moved past the slop. */
export function pressMoved(from: { x: number; y: number }, to: { x: number; y: number }): boolean {
  return Math.hypot(to.x - from.x, to.y - from.y) > PRESS_SLOP;
}

/** S13v: the cached phrase said at the click on an action (before the API answers): « Plus
 * simple » and « Autrement » explain another way, the others show it on the board. */
export function actionReaction(what: BlockActionName | "autrement"): "autrement" | "tableau" {
  return what === "simple" || what === "autrement" ? "autrement" : "tableau";
}
