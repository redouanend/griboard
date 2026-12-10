// S14f: the pins of the right margin. Gribou pins there, only where the margin is free (no
// figure, no drawing, no aside block at this height): the statement of the exercise (photo or
// PDF, foldable), the post-it « Ta question » (struck once answered) and a new word with its
// one-line definition at its first appearance. At most MAX_PINS shown, none on a narrow
// screen; a click brings back to the moment of the lesson. Pure, tested by Vitest.

import type { Box } from "@/lib/board/prepared";

export const MAX_PINS = 3;
export const PIN_MIN_WIDTH = 1100; // px of the window: narrower, the pins are hidden
export const PIN_COLUMN = { width: 290, top: 72, height: 400 }; // px of the screen, from the right edge

export interface PinStatement {
  title: string;
  thumbnail: string; // "" : none (the name or the first words are shown)
  text?: string;
  pages?: string[]; // D1: the pages of the exercise, opened in large by a click
}
export type Pin =
  | ({ kind: "statement" } & PinStatement)
  | { kind: "question"; text: string; seg: number; done: boolean }
  | { kind: "word"; term: string; definition: string; seg: number };

interface Entry {
  seg: number;
  who: "eleve" | "tuteur";
  text: string;
  /** B0g: a real question of the student. An answer to the question of the step (« 5 »), a
   * choice of the confidence scale (« Je crois avoir compris »), « Je ne sais pas » are not. */
  ask?: boolean;
}
interface StepWord {
  id: string;
  word?: { term: string; definition: string } | null;
}

/** The last question of the student; `done` once the tutor answered it. Only real questions
 * (`ask`) are pinned as « Ta question » (B0g, test of 10/12: « Ta question : 5 »). */
export function questionPin(log: readonly Entry[]): Extract<Pin, { kind: "question" }> | null {
  for (let i = log.length - 1; i >= 0; i--) {
    if (log[i].who !== "eleve" || !log[i].ask) continue;
    const text = log[i].text.trim();
    if (!text) return null;
    return { kind: "question", text, seg: log[i].seg, done: log.slice(i + 1).some((e) => e.who === "tuteur") };
  }
  return null;
}

/** The new words met so far (the steps started up to segment `seg`), each at its first
 * appearance only (a term given twice is kept once), oldest first. */
export function wordPins(steps: readonly StepWord[], segs: readonly { stepId: string }[], seg: number): Extract<Pin, { kind: "word" }>[] {
  const out: Extract<Pin, { kind: "word" }>[] = [];
  const seen = new Set<string>();
  for (const step of steps) {
    const term = step.word?.term?.trim();
    const definition = step.word?.definition?.trim();
    if (!term || !definition) continue;
    const at = segs.findIndex((s) => s.stepId === step.id);
    if (at < 0 || at > seg) continue;
    const key = term.toLocaleLowerCase("fr");
    if (seen.has(key)) continue;
    seen.add(key);
    out.push({ kind: "word", term, definition, seg: at });
  }
  return out;
}

/** The pins shown, top to bottom: the statement, the question, then the latest new words;
 * MAX_PINS at most (the oldest words leave first). */
export function shownPins(statement: PinStatement | null | undefined, question: Pin | null, words: readonly Pin[]): Pin[] {
  const head: Pin[] = [];
  if (statement && (statement.thumbnail || statement.text || statement.title)) head.push({ kind: "statement", ...statement });
  if (question) head.push(question);
  const room = Math.max(0, MAX_PINS - head.length);
  return [...head, ...(room ? words.slice(-room) : [])];
}

/** The part of the view (notebook coordinates) under the column of pins on the screen. */
export function pinStrip(view: Box, frameW: number, frameH: number): Box {
  const [x, y, w, h] = view;
  const sw = (w * Math.min(PIN_COLUMN.width, frameW)) / Math.max(1, frameW);
  const top = (h * PIN_COLUMN.top) / Math.max(1, frameH);
  const sh = Math.min(h - top, (h * PIN_COLUMN.height) / Math.max(1, frameH));
  return [x + w - sw, y + top, sw, sh];
}

/** True when nothing drawn (`boxes`: figures, drawings, aside blocks, texts) is under the strip. */
export function marginFree(strip: Box, boxes: readonly Box[]): boolean {
  const [x, y, w, h] = strip;
  return !boxes.some(([bx, by, bw, bh]) => bx < x + w && bx + bw > x && by < y + h && by + bh > y);
}

interface Drawn {
  id: string;
  draw: number;
  erase: number;
}
interface Laid {
  box?: Box; // (a part of a figure has none: its figure counts)
  aside?: Box;
  in?: string;
}

/** The boxes of what is on the notebook now (drawn, not erased); an aside block counts with
 * its card; an element inside a figure is covered by its figure. */
export function drawnBoxes(els: readonly Drawn[], layout: Readonly<Record<string, object | undefined>>): Box[] {
  const out: Box[] = [];
  for (const e of els) {
    if (e.draw <= 0 || e.erase >= 1) continue;
    const l = layout[e.id] as Laid | undefined;
    const box = l?.aside ?? l?.box;
    if (!l || l.in || !box) continue;
    out.push(box);
  }
  return out;
}

/** The choices of the end card: only what exists (quiz and revision sheet: block K, not shown). */
export type EndChoice = "next" | "review" | "new";
export function endChoices(hasNext: boolean): EndChoice[] {
  return hasNext ? ["next", "review", "new"] : ["review", "new"];
}
