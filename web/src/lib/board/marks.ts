// Felt-pen marks (S08g): hand-drawn ellipse, underline, fluo band, frame and tick around the
// pieces of their target (one per written line of a text). Pure geometry: Board draws the paths
// with a dash that follows the progress (traced at the speed of the voice).
import type { Box } from "./prepared";

export type MarkKind = "circle" | "underline" | "mark" | "box" | "tick";

// How far each mark goes beyond its pieces (api/app/scenario/marks.py, PAD, TICK_*)
export const PAD: Record<MarkKind, [number, number]> = { circle: [10, 6], box: [8, 8], underline: [4, 8], mark: [6, 0], tick: [0, 0] };
export const TICK_GAP = 6;
export const TICK_MAX = 40;

/** Default colors (a color given by the scenario wins): red felt pen, yellow highlighter. */
export const MARK_INK = { light: "#D2553F", dark: "#FF8A75" };
export const FLUO = { light: { color: "#FFE14D", opacity: 0.55 }, dark: { color: "#C9A900", opacity: 0.4 } };
export const MARK_WIDTH = 3.2; // stroke width of circle, underline, box, tick (virtual px)

/** A small, stable jitter in [-1, 1] from a seed (the same mark is drawn the same way). */
function jitter(seed: number, i: number): number {
  const x = Math.sin(seed * 12.9898 + i * 78.233) * 43758.5453;
  return (x - Math.floor(x)) * 2 - 1;
}

export function seedOf(key: string): number {
  let h = 0;
  for (const ch of key) h = (h * 31 + ch.charCodeAt(0)) % 9973;
  return h + 1;
}

const r2 = (v: number) => Math.round(v * 100) / 100;

export function unionBox(pieces: Box[]): Box {
  const x0 = Math.min(...pieces.map((p) => p[0]));
  const y0 = Math.min(...pieces.map((p) => p[1]));
  const x1 = Math.max(...pieces.map((p) => p[0] + p[2]));
  const y1 = Math.max(...pieces.map((p) => p[1] + p[3]));
  return [x0, y0, x1 - x0, y1 - y0];
}

/** Hand-drawn ellipse around a box that does not quite close: it starts at the upper left,
 * goes round once and stops a little past its start, slightly outside it. */
export function ellipsePath(box: Box, seed: number): string {
  const [x, y, w, h] = box;
  const [dx, dy] = PAD.circle;
  const cx = x + w / 2;
  const cy = y + h / 2;
  const rx = w / 2 + dx;
  const ry = h / 2 + dy;
  const n = 48;
  const start = (-150 + 10 * jitter(seed, 0)) * (Math.PI / 180);
  const sweep = (2 * Math.PI * (370 + 8 * jitter(seed, 1))) / 360;
  const tilt = 0.03 * jitter(seed, 2);
  const pts: string[] = [];
  for (let i = 0; i <= n; i++) {
    const k = i / n;
    const a = start + sweep * k;
    const grow = 0.97 + 0.07 * k + 0.012 * jitter(seed, i + 3); // spirals out: the ends do not meet
    const ex = rx * grow * Math.cos(a);
    const ey = ry * grow * Math.sin(a);
    pts.push(`${r2(cx + ex - ey * tilt)} ${r2(cy + ey + ex * tilt)}`);
  }
  return `M${pts[0]} L${pts.slice(1).join(" L")}`;
}

/** Underline of one piece: a slightly rising, slightly bowed stroke under the letters (a line of
 * text: near the bottom of its line box; "tight": an ink box, a formula or a drawing: under it). */
export function underlinePath(piece: Box, seed: number, tight = false): string {
  const [x, y, w, h] = piece;
  const [dx] = PAD.underline;
  const base = tight ? y + h + 5 : y + h * 0.84;
  const rise = Math.min(6, w * 0.012) * (1 + 0.3 * jitter(seed, 0));
  const x0 = x - dx;
  const x1 = x + w + dx;
  const bow = 2 + jitter(seed, 1);
  return `M${r2(x0)} ${r2(base)} Q${r2((x0 + x1) / 2)} ${r2(base + bow)} ${r2(x1)} ${r2(base - rise)}`;
}

/** Fluo band of one piece: under the letters, a little higher than the x-height, round ends. */
export function fluoBand(piece: Box): Box {
  const [x, y, w, h] = piece;
  const [dx] = PAD.mark;
  return [x - dx, y + h * 0.2, w + 2 * dx, h * 0.62];
}

/** Hand-drawn frame around the whole target: four strokes that overshoot a little at the
 * corners, drawn in one go. */
export function boxPath(pieces: Box[], seed: number): string {
  const [x, y, w, h] = unionBox(pieces);
  const [dx, dy] = PAD.box;
  const x0 = x - dx;
  const y0 = y - dy;
  const x1 = x + w + dx;
  const y1 = y + h + dy;
  const j = (i: number) => 2 * jitter(seed, i);
  return (
    `M${r2(x0 + j(0))} ${r2(y0 + j(1))} L${r2(x1 + 3)} ${r2(y0 + j(2))} ` +
    `L${r2(x1 + j(3))} ${r2(y1 + 2)} L${r2(x0 - 2)} ${r2(y1 + j(4))} L${r2(x0 + j(5))} ${r2(y0 - 3)}`
  );
}

/** Box of the tick at the end of the last piece. */
export function tickBox(pieces: Box[]): Box {
  const [x, y, w, h] = pieces[pieces.length - 1];
  const s = Math.min(TICK_MAX, 0.8 * h);
  return [x + w + TICK_GAP, y + (h - s) / 2, s, s];
}

export function tickPath(pieces: Box[]): string {
  const [x, y, s] = tickBox(pieces);
  return `M${r2(x)} ${r2(y + 0.55 * s)} L${r2(x + 0.36 * s)} ${r2(y + 0.92 * s)} L${r2(x + s)} ${r2(y + 0.04 * s)}`;
}

/** Share of the progress p (0..1) of each of several strokes of the given lengths, traced one
 * after the other. */
export function shares(lengths: number[], p: number): number[] {
  const total = lengths.reduce((n, l) => n + l, 0) || 1;
  let left = p * total;
  return lengths.map((l) => {
    const k = l > 0 ? Math.max(0, Math.min(1, left / l)) : 1;
    left -= l;
    return k;
  });
}
