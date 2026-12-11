// R23: where the menu of an element clicked goes (« Explique-moi ça / Encore plus simple /
// Montre un exemple »), and how far the view moves so that the element clicked is seen whole,
// never under the floating controls (top pills, zoom, answer bar, player).
// Everything is in board units (the notebook's px); pure functions, tested in r23.test.ts.
import type { Box } from "./prepared";

export const MENU_GAP = 6;

const overlap = (a: Box, b: Box): number => {
  const w = Math.min(a[0] + a[2], b[0] + b[2]) - Math.max(a[0], b[0]);
  const h = Math.min(a[1] + a[3], b[1] + b[3]) - Math.max(a[1], b[1]);
  return w > 0 && h > 0 ? w * h : 0;
};

const inside = (a: Box, v: Box): boolean =>
  a[0] >= v[0] - 0.5 && a[1] >= v[1] - 0.5 && a[0] + a[2] <= v[0] + v[2] + 0.5 && a[1] + a[3] <= v[1] + v[3] + 0.5;

const clamp = (x: number, lo: number, hi: number) => (hi < lo ? lo : Math.min(hi, Math.max(lo, x)));

/** The top left corner of the menu (`bar`: its width and height) of the element whose frame is
 * `frame`: above it, else below, at its right, at its left (aligned on its left edge, then on its
 * right edge), the first place that lies inside `visible` and covers none of `others` (the other
 * elements written, the controls). The element itself is never covered. When every place covers
 * something, the one inside `visible` that covers the least; when none is inside, above. */
export function menuSpot(frame: Box, bar: readonly [number, number], others: readonly Box[], visible: Box | null): [number, number] {
  return menuPlace(frame, bar, others, visible).at;
}

/** menuSpot, and whether that place is free (inside `visible`, covering nothing). */
export function menuPlace(frame: Box, bar: readonly [number, number], others: readonly Box[], visible: Box | null): { at: [number, number]; free: boolean } {
  const [fx, fy, fw, fh] = frame;
  const [bw, bh] = bar;
  const g = MENU_GAP;
  const above = fy - g - bh;
  const below = fy + fh + g;
  const v = visible;
  // above and below: slid along the element to stay on screen (never over it)
  const slideX = (x: number) => (v ? clamp(x, Math.max(v[0], fx - bw + 24), Math.min(v[0] + v[2] - bw, fx + fw - 24)) : x);
  const slideY = (y: number) => (v ? clamp(y, Math.max(v[1], fy - bh + 12), Math.min(v[1] + v[3] - bh, fy + fh - 12)) : y);
  const spots: [number, number][] = [
    [slideX(fx), above],
    [slideX(fx), below],
    [fx + fw + g, slideY(fy)],
    [fx - g - bw, slideY(fy)],
    [slideX(fx + fw - bw), above],
    [slideX(fx + fw - bw), below],
  ];
  let best: [number, number] | null = null;
  let least = Infinity;
  for (const [x, y] of spots) {
    const box: Box = [x, y, bw, bh];
    if (overlap(box, frame) > 0) continue;
    if (v && !inside(box, v)) continue;
    const covered = others.reduce((s, o) => s + overlap(box, o), 0);
    if (covered === 0) return { at: [x, y], free: true };
    if (covered < least) {
      least = covered;
      best = [x, y];
    }
  }
  return { at: best ?? [fx, above], free: false };
}

/** How far (board units) the view should move so that `box` (the element clicked, with its
 * frame) is seen whole inside `visible` (the screen under the top pills) and under none of
 * `covers` (the floating controls, in board units for the current view): [dx, dy] added to the
 * view (a positive dy moves the board up on screen). [0, 0] when it is seen already. The menu
 * finds its own place afterwards (menuSpot). */
export function revealShift(box: Box, visible: Box, covers: readonly Box[]): [number, number] {
  const [x, y, w, h] = box;
  // the lowest free line above the controls that lie under the element (across its width)
  let bottom = visible[1] + visible[3];
  for (const c of covers) {
    const across = Math.min(x + w, c[0] + c[2]) - Math.max(x, c[0]) > 0;
    // a control in the lower half of the screen: the element must end above it
    if (across && c[1] > visible[1] + visible[3] / 2) bottom = Math.min(bottom, c[1]);
  }
  let top = visible[1];
  for (const c of covers) {
    const across = Math.min(x + w, c[0] + c[2]) - Math.max(x, c[0]) > 0;
    if (across && c[1] + c[3] <= visible[1] + visible[3] / 2) top = Math.max(top, c[1] + c[3]);
  }
  let dy = 0;
  if (y + h > bottom) dy = y + h - bottom; // up, above the controls
  if (y - dy < top) dy = y - top; // never past the top: the top of the element first
  let dx = 0;
  const right = visible[0] + visible[2];
  if (x + w > right) dx = x + w - right;
  if (x - dx < visible[0]) dx = x - visible[0];
  return [Math.abs(dx) < 0.5 ? 0 : dx, Math.abs(dy) < 0.5 ? 0 : dy];
}
