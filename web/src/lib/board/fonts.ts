// Fonts of the board and plain-text widths (no MathJax here: safe for server rendering).
export interface BoardFont {
  key: string; // key of Metrics.fonts (font file name)
  label: string;
  family: string; // CSS family (web/src/lib/board/fonts.css)
}

export const FONTS: BoardFont[] = [
  { key: "ShadowsIntoLightTwo", label: "Shadows Into Light Two", family: "Griboard Shadows" },
  { key: "Kalam", label: "Kalam", family: "Griboard Kalam" },
  { key: "Caveat", label: "Caveat", family: "Griboard Caveat" },
  { key: "Lexend", label: "Lexend (lisible)", family: "Griboard Lexend" },
];
export const DEFAULT_FONT = FONTS[0];

/** Loads every board font, digit faces included (a face limited by unicode-range is only
 *  fetched when the sample text has one of its characters). */
export function loadFonts(): Promise<unknown> {
  return Promise.all(FONTS.map((f) => document.fonts.load(`32px "${f.family}"`, "Aa 0123456789")));
}

export const BRAND = "#0E8C96"; // turquoise of the felt pen tip
export const INK = { light: "#27323A", dark: "#E6ECEE" }; // default ink (no color given)
export const BOARD_BG = { light: "#FAFAF7", dark: "#1E232A" };

let ctx: CanvasRenderingContext2D | null = null;
const widths = new Map<string, number>();

/** Width of plain text in the chosen font (canvas); 0.5 em per character without a DOM. */
export function textWidth(text: string, px: number, font: BoardFont): number {
  const key = `${font.family}|${px}|${text}`;
  const hit = widths.get(key);
  if (hit !== undefined) return hit;
  if (!ctx && typeof document !== "undefined") ctx = document.createElement("canvas").getContext("2d");
  let w = text.length * px * 0.5;
  if (ctx) {
    ctx.font = `${px}px "${font.family}"`;
    w = ctx.measureText(text).width;
  }
  widths.set(key, w);
  return w;
}

export function clearWidths(): void {
  widths.clear();
}
