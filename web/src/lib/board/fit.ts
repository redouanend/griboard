// R25 (test of 11/12, « Ta question »): a written text never goes out of its box. The API wraps
// each text in the width of its zone (an aside card, `visuel`, `fil`); if a line still comes
// wider than its box (an old layout, a font measured differently), the player draws the block
// reduced to the box's width instead of letting it run out of its card. Pure.
import type { Line } from "./prepared";

/** Slack before reducing (px): rounding of the widths measured by the API. */
export const FIT_SLACK = 2;

/** The factor (≤ 1) the block is drawn reduced by so its widest line fits `boxW` (padding `pad`
 * on each side); 1 when it fits. `indent`: a list's marks before its lines. */
export function overflowScale(lines: readonly Line[], boxW: number, pad: number, indent = 0): number {
  const widest = Math.max(0, ...lines.map((l) => l.w)) + indent;
  const room = boxW - 2 * pad;
  if (widest <= 0 || room <= 0 || widest <= room + FIT_SLACK) return 1;
  return room / widest;
}
