// SN2: gestures of the board that happen between two writings. Local animations only: they
// never change the clock of the lesson, and they are cut or shortened when the student asked
// for less animation (prefers-reduced-motion).
import type { Box } from "./prepared";

export type Pt = [number, number];

/** The tip glides instead of jumping when the next writing starts farther than this (px). */
export const PEN_JUMP_PX = 48;
/** Bounds of a glide of the tip (ms): short, it never delays the writing. */
export const PEN_TRAVEL_MS = { min: 140, max: 340 };
/** After its last stroke the tip rests in place this long, then goes away (ms). */
export const PEN_REST_MS = 900;
/** Two small taps on an element the voice talks about (ms, CSS `pen-tap`). */
export const PEN_TAP_MS = 360;
/** The brush that wipes what a step back removes (ms; 0.6 to 0.9 s asked). */
export const ERASER_MS = 750;
export const ERASER_REDUCED_MS = 150;
/** At least this long between two cap noises (ms): never a repeated noise. */
export const CAP_GAP_MS = 1500;

export const dist = (a: Pt, b: Pt): number => Math.hypot(b[0] - a[0], b[1] - a[1]);

/** Time of the glide of the tip over `d` px (0: no glide, the tip is already there). */
export function travelMs(d: number, reduced = false): number {
  if (reduced || !(d > PEN_JUMP_PX)) return 0;
  return Math.round(Math.max(PEN_TRAVEL_MS.min, Math.min(PEN_TRAVEL_MS.max, 120 + d * 0.25)));
}

/** Where the tip is at the share `k` (0..1) of its glide: quick start, soft landing. */
export function penAt(from: Pt, to: Pt, k: number): Pt {
  const u = Math.max(0, Math.min(1, k));
  const e = 1 - (1 - u) ** 3;
  return [from[0] + (to[0] - from[0]) * e, from[1] + (to[1] - from[1]) * e];
}

export function eraserMs(reduced = false): number {
  return reduced ? ERASER_REDUCED_MS : ERASER_MS;
}

/** Zone the brush wipes after a step back: the union of the boxes that were written before
 * (`before`) and are not any more (`after`); null if nothing went away (or time went on). */
export function wipedZone(before: ReadonlyMap<string, Box>, after: ReadonlySet<string>, back: boolean): Box | null {
  if (!back) return null;
  let zone: Box | null = null;
  for (const [id, [x, y, w, h]] of before) {
    if (after.has(id) || !(w > 0 && h > 0)) continue;
    if (!zone) zone = [x, y, w, h];
    else {
      const x0 = Math.min(zone[0], x);
      const y0 = Math.min(zone[1], y);
      zone = [x0, y0, Math.max(zone[0] + zone[2], x + w) - x0, Math.max(zone[1] + zone[3], y + h) - y0];
    }
  }
  return zone;
}

/** Does the pen change colour (a cap noise)? Only between two real, different colours, and
 * not too often. */
export function capChange(prev: string | null, next: string | null, sinceLastMs: number): boolean {
  return !!prev && !!next && prev.toLowerCase() !== next.toLowerCase() && sinceLastMs >= CAP_GAP_MS;
}
