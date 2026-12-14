// Felt-pen marks (S08g): hand-drawn ellipse, underline, fluo band, frame and tick around the
// pieces of their target (one per written line of a text). Pure geometry: Board draws the paths
// with a dash that follows the progress (traced at the speed of the voice).
import type { Box } from "./prepared";

export type MarkKind = "circle" | "underline" | "mark" | "box" | "tick" | "cross";

// How far each mark goes beyond its pieces (api/app/scenario/marks.py, PAD, TICK_*)
export const PAD: Record<MarkKind, [number, number]> = { circle: [10, 6], box: [8, 8], underline: [4, 8], mark: [6, 0], tick: [0, 0], cross: [3, 0] };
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

/* S13f: a loop around a box must contain the box's corners, not only its sides (the ellipse
 * with half-axes w/2 + 10 and h/2 + 6 cut the root at the end of « t = √(2h/g) »). A loop is
 * a superellipse |x/a|^n + |y/b|^n = 1 drawn by hand. Level 0: a true ellipse (n = 2) with
 * half-axes √2·w/2 and √2·h/2, when it goes LOOP_SIDE_MAX px beyond the box at most (a short
 * piece); else level 1, a rounder loop (n = 4) with the same gap d on all sides, the smallest
 * that contains the corners: (W/(W+d))^n + (H/(H+d))^n = 1 (W, H: half sizes). Levels 2 and 3
 * (n = 6, 24) are tighter, for two loops that would touch (`fitLoops`). The same numbers are
 * in api/app/scenario/marks.py (LOOPS). */
export const LOOPS: { n: number; pad: number }[] = [
  { n: 2, pad: 6 },
  { n: 4, pad: 6 },
  { n: 6, pad: 4 },
  { n: 24, pad: 1 },
];
export const LOOP_SIDE_MAX = 24; // px beyond the box on each side for a true ellipse
// The hand-drawn loop spirals out from GROW_IN px inside its radii to GROW_OUT px outside
// (a fixed width, not a share: a long formula would get a very wide loop), and tilts a little
const GROW_IN = 2.5;
const GROW_OUT = 6.5;
const TILT = 0.012;

/** Smallest gap d with (W/(W+d))^n + (H/(H+d))^n <= 1 (bisection). */
export function loopGap(W: number, H: number, n: number): number {
  if (n === 2) return 0; // level 0 is the √2 ellipse
  const over = (d: number) => Math.pow(W / (W + d), n) + Math.pow(H / (H + d), n) > 1;
  let lo = 0;
  let hi = Math.max(W, H, 1);
  for (let i = 0; i < 40; i++) {
    const mid = (lo + hi) / 2;
    if (over(mid)) lo = mid;
    else hi = mid;
  }
  return hi;
}

/** The first level a box can take (0 if a true ellipse stays close to the box, else 1). */
export function loopStart(box: Box): number {
  return (box[2] / 2) * (Math.SQRT2 - 1) + LOOPS[0].pad <= LOOP_SIDE_MAX ? 0 : 1;
}

/** Shape of the loop at a level: exponent and half-axes, the spiral and tilt included. */
export function loopFit(box: Box, level: number): { n: number; a: number; b: number; tilt: number } {
  const { n, pad } = LOOPS[Math.max(0, Math.min(LOOPS.length - 1, level))];
  const [W, H] = [Math.max(1, box[2] / 2), Math.max(1, box[3] / 2)];
  const d = loopGap(W, H, n);
  const a0 = (n === 2 ? W * Math.SQRT2 : W + d) + pad + GROW_IN;
  const b0 = (n === 2 ? H * Math.SQRT2 : H + d) + pad + GROW_IN;
  // a long loop tilts less: its ends move 2 px at most
  const tilt = Math.min(TILT, 2 / (a0 + GROW_OUT));
  return { n, a: a0 + tilt * (b0 + GROW_OUT), b: b0 + tilt * (a0 + GROW_OUT), tilt };
}

/** Box of the ink of a loop at a level (what must not touch another loop). */
export function loopExtent(box: Box, level: number): Box {
  const { a, b, tilt } = loopFit(box, level);
  const ex = a + GROW_OUT + tilt * (b + GROW_OUT) + MARK_WIDTH / 2;
  const ey = b + GROW_OUT + tilt * (a + GROW_OUT) + MARK_WIDTH / 2;
  const cx = box[0] + box[2] / 2;
  const cy = box[1] + box[3] / 2;
  return [cx - ex, cy - ey, 2 * ex, 2 * ey];
}

const touch = (p: Box, q: Box) => p[0] < q[0] + q[2] && q[0] < p[0] + p[2] && p[1] < q[1] + q[3] && q[1] < p[1] + p[3];

const outside = (p: Box, paper: Box) => p[0] < paper[0] || p[1] < paper[1] || p[0] + p[2] > paper[0] + paper[2] || p[1] + p[3] > paper[1] + paper[3];

/** Level of each loop (in drawing order) so that no two touch and none leaves the paper: a
 * loop takes the first level from its start whose ink touches none of the loops before it and
 * stays on `paper` (the last level if none). */
export function fitLoops(boxes: Box[], paper: Box = [-Infinity, -Infinity, Infinity, Infinity]): number[] {
  const levels: number[] = [];
  const inks: Box[] = [];
  for (const box of boxes) {
    let level = loopStart(box);
    const bad = (lv: number) => outside(loopExtent(box, lv), paper) || inks.some((o) => touch(loopExtent(box, lv), o));
    while (level < LOOPS.length - 1 && bad(level)) level++;
    // a loop before that touches this one at its last level tightens too
    inks.forEach((o, j) => {
      while (levels[j] < LOOPS.length - 1 && touch(loopExtent(box, level), inks[j])) {
        levels[j]++;
        inks[j] = loopExtent(boxes[j], levels[j]);
      }
    });
    levels.push(level);
    inks.push(loopExtent(box, level));
  }
  return levels;
}

const pw = (v: number, e: number) => Math.sign(v) * Math.pow(Math.abs(v), e);

/** Hand-drawn loop around a box that does not quite close: it starts at the upper left, goes
 * round once and stops a little past its start, slightly outside it (S13f: corners inside). */
export function ellipsePath(box: Box, seed: number, level = loopStart(box)): string {
  const [x, y, w, h] = box;
  const { n: exp, a: rx, b: ry, tilt: most } = loopFit(box, level);
  const cx = x + w / 2;
  const cy = y + h / 2;
  const n = exp > 2 ? 72 : 48;
  const start = (-150 + 10 * jitter(seed, 0)) * (Math.PI / 180);
  const sweep = (2 * Math.PI * (370 + 8 * jitter(seed, 1))) / 360;
  const tilt = most * jitter(seed, 2);
  const pts: string[] = [];
  for (let i = 0; i <= n; i++) {
    const k = i / n;
    const t = start + sweep * k;
    // spirals out: the ends do not meet; -GROW_IN <= grow <= GROW_OUT (px)
    const grow = -GROW_IN + 1 + 7 * k + jitter(seed, i + 3);
    const ex = (rx + grow) * pw(Math.cos(t), 2 / exp);
    const ey = (ry + grow) * pw(Math.sin(t), 2 / exp);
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

/** Crossing-out of one piece (SN2): one slightly rising stroke through the middle of the
 * letters, like terms that cancel out; it stays inside the piece (PAD.cross). */
export function crossPath(piece: Box, seed: number): string {
  const [x, y, w, h] = piece;
  const [dx] = PAD.cross;
  const mid = y + h * 0.56;
  const tilt = Math.min(h * 0.22, 3 + w * 0.05) * (1 + 0.2 * jitter(seed, 0));
  return `M${r2(x - dx)} ${r2(mid + tilt)} L${r2(x + w + dx)} ${r2(mid - tilt)}`;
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

/** SN3: room kept for the arrow of an annotation (models.ANNOTATE_GAP in Python): a text placed
 * at least this far from the element it annotates gets an arrow. */
export const ANNOTATE_GAP = 44;

/** M4: the side of the anchor that a text placed `near` it faces (a thin box `gap` away from
 * the text): where the arrow of a label moved away from a drawing ends. */
export function nearEdge(box: Box, side: string, gap: number): Box {
  if (side === "above") return [box[0], box[1] + box[3] + gap, box[2], 1];
  if (side === "right") return [box[0] - gap - 1, box[1], 1, box[3]];
  if (side === "left") return [box[0] + box[2] + gap, box[1], 1, box[3]];
  return [box[0], box[1] - gap - 1, box[2], 1]; // below
}

/** SN3: the small hand-drawn arrow of an annotation, from the side of its text that faces the
 * target to the target (boxes on the board). Null when they touch or are too close. */
export function annotationArrow(from: Box, to: Box, seed: number): { shaft: string; head: string } | null {
  const MARGIN = 7;
  const mid = (b: Box, axis: 0 | 1) => b[axis] + b[axis + 2] / 2;
  let a: [number, number];
  let b: [number, number];
  if (from[0] >= to[0] + to[2] || from[0] + from[2] <= to[0]) {
    const right = from[0] >= to[0] + to[2]; // the text is on the right of its target
    a = [right ? from[0] - MARGIN : from[0] + from[2] + MARGIN, mid(from, 1)];
    b = [right ? to[0] + to[2] + MARGIN : to[0] - MARGIN, Math.min(to[1] + to[3], Math.max(to[1], a[1]))];
  } else if (from[1] >= to[1] + to[3] || from[1] + from[3] <= to[1]) {
    const below = from[1] >= to[1] + to[3];
    a = [mid(from, 0), below ? from[1] - MARGIN : from[1] + from[3] + MARGIN];
    b = [Math.min(to[0] + to[2], Math.max(to[0], a[0])), below ? to[1] + to[3] + MARGIN : to[1] - MARGIN];
  } else return null;
  const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
  if (len < 14) return null;
  const ux = (b[0] - a[0]) / len;
  const uy = (b[1] - a[1]) / len;
  const bow = (3 + jitter(seed, 0)) * (len / 30);
  const cx = (a[0] + b[0]) / 2 - uy * bow;
  const cy = (a[1] + b[1]) / 2 + ux * bow;
  const wing = (turn: number): string => {
    const cos = Math.cos(turn);
    const sin = Math.sin(turn);
    const size = Math.min(10, len * 0.4);
    return `${r2(b[0] - (ux * cos - uy * sin) * size)} ${r2(b[1] - (ux * sin + uy * cos) * size)}`;
  };
  return {
    shaft: `M${r2(a[0])} ${r2(a[1])} Q${r2(cx)} ${r2(cy)} ${r2(b[0])} ${r2(b[1])}`,
    head: `M${wing(0.5)} L${r2(b[0])} ${r2(b[1])} L${wing(-0.5)}`,
  };
}
