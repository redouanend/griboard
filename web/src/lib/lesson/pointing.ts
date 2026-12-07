// S13v: oral first, showing the board. The elements drawn are sent with an intervention (id,
// type, short text: data for the model); the ids of its answer to show (`montrer`) are pointed
// at one after the other while the tutor speaks: the camera goes on each and a frame is drawn
// round it for the time of the answer only (nothing written). Pure, tested by Vitest.

import type { Block } from "@/lib/board/prepared";
import type { ElState } from "@/lib/board/state";

export interface BoardItem {
  id: string;
  type: string;
  texte: string;
}

const MAX_ITEMS = 40; // the most recent ones (the API takes 60, the model sees 24)
const MAX_TEXT = 160;
const TYPES: Record<string, string> = { math: "formule", text: "texte", list: "liste", figure: "figure", table: "tableau", note: "note" };

/** The short text of an element: its words, its formula (LaTeX), its items; "" for a drawing. */
function textOf(el: Record<string, unknown>): string {
  if (typeof el.text === "string") return el.text;
  if (typeof el.tex === "string") return el.tex;
  if (Array.isArray(el.items) && el.items.every((x) => typeof x === "string")) return el.items.join(" ; ");
  if (typeof el.title === "string") return el.title;
  return "";
}

/** What is on the board now: each element drawn (not erased, not a question « À toi »), the
 * texts and formulas inside a figure joined to the figure; the last MAX_ITEMS. */
export function boardItems(els: readonly ElState[]): BoardItem[] {
  const out = new Map<string, BoardItem>();
  const inner: [string, string][] = [];
  for (const e of els) {
    if (e.isAsk || e.draw <= 0 || e.erase >= 1) continue;
    const el = e.el as unknown as Record<string, unknown>;
    const within = typeof el.in === "string" ? el.in : null;
    const text = textOf(el).replace(/\s+/g, " ").trim();
    if (within) {
      if (text) inner.push([within, text]);
      continue;
    }
    const type = TYPES[String(el.type)] ?? String(el.type ?? "");
    out.set(e.id, { id: e.id, type, texte: text.slice(0, MAX_TEXT) });
  }
  for (const [fig, text] of inner) {
    const f = out.get(fig);
    if (f) f.texte = (f.texte ? `${f.texte} ; ${text}` : text).slice(0, MAX_TEXT);
  }
  return [...out.values()].slice(-MAX_ITEMS);
}

/** The blocks of the notebook to point at, in the order given: an element inside a figure is
 * its figure; unknown ids are dropped, each block once. */
export function pointedBlocks(ids: readonly string[], els: readonly ElState[], blocks: readonly Block[]): Block[] {
  const byId = new Map(blocks.map((b) => [b.id, b]));
  const parent = new Map(els.map((e) => [e.id, (e.el as { in?: string | null }).in ?? null]));
  const out: Block[] = [];
  for (const id of ids) {
    const b = byId.get(id) ?? byId.get(parent.get(id) ?? "");
    if (b && !out.includes(b)) out.push(b);
  }
  return out;
}

export const POINT_MIN_MS = 1800; // each element shown at least this long (unless the last)

/** When to move to each of `n` elements during an answer said in `durationMs` (estimated from
 * its words when its voice length is unknown): evenly, the first at once. */
export function pointTimes(n: number, durationMs: number): number[] {
  const slot = Math.max(POINT_MIN_MS, durationMs / Math.max(1, n));
  return Array.from({ length: n }, (_, i) => Math.round(i * slot));
}

/** An answer's duration from its words (≈ 2.6 words a second at 1×), for the slots. */
export function spokenMs(text: string): number {
  const words = text.trim().split(/\s+/).filter(Boolean).length;
  return Math.round((words / 2.6) * 1000);
}
