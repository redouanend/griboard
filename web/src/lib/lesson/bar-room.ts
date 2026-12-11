// R23: the room the camera keeps free above the floating answer bar. Gribou's bubble (and the
// karaoke subtitle) sits just above the open bar: the « À toi » box and its choices must end
// above both, never under them.

/** Screen px of the bubble above the open bar, for a subtitle font of `px` (0: no bubble):
 * one line (1.35) and its padding (0.6 em above and below), plus its gap to the bar. */
export function bubbleRoom(px: number): number {
  return px > 0 ? Math.ceil(px * 2.6) + 14 : 0;
}

/** Screen px to add to the bottom room of the notebook while the answer bar is open: what the
 * bar takes beyond the room kept for it (40 px compact, 56 px else) and the bubble above it. */
export function barRoom(barH: number, compact: boolean, bubblePx: number): number {
  return Math.max(0, barH - (compact ? 40 : 56)) + bubbleRoom(bubblePx);
}
