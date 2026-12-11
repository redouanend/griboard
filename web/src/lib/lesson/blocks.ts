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

// --- A1: the element clicked, sent as the target of the intervention (its id and its text) ---

type StepLike = { beats: readonly { do?: readonly unknown[] | null }[] };
const TEXT_KEYS = ["text", "tex", "latex", "title", "label", "items"] as const;

function textOf(el: Record<string, unknown>): string {
  const out: string[] = [];
  for (const k of TEXT_KEYS) {
    const v = el[k];
    if (typeof v === "string") out.push(v);
    else if (Array.isArray(v)) out.push(...v.filter((x): x is string => typeof x === "string"));
  }
  return out.join(" ");
}

/** A1: the text of an element of the board (a figure: the texts drawn in it), on one line,
 * 400 characters at most; "" when the lesson does not hold it. */
export function elementText(steps: readonly StepLike[], id: string): string {
  const own: string[] = [];
  const inside: string[] = [];
  for (const step of steps) {
    for (const beat of step.beats) {
      for (const act of beat.do ?? []) {
        const a = act as { do?: unknown; el?: Record<string, unknown> };
        if (a.do !== "draw" || !a.el) continue;
        if (a.el.id === id) own.push(textOf(a.el));
        else if (a.el.in === id) inside.push(textOf(a.el));
      }
    }
  }
  return [...own, ...inside].join(" ").replace(/\s+/g, " ").trim().slice(0, 400);
}
