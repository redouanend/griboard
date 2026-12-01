// Fonts of the board and plain-text widths (no MathJax here: safe for server rendering).
export interface BoardFont {
  key: string; // key of Metrics.fonts (font file name)
  label: string;
  family: string; // CSS family (web/src/lib/board/fonts.css)
  bold: boolean; // has a real bold (weight 700); else a simulated bold, BOLD_FAKE wider
}

export const FONTS: BoardFont[] = [
  { key: "ShadowsIntoLightTwo", label: "Shadows Into Light Two", family: "Griboard Shadows", bold: false },
  { key: "Kalam", label: "Kalam", family: "Griboard Kalam", bold: false },
  { key: "Caveat", label: "Caveat", family: "Griboard Caveat", bold: true },
  { key: "Lexend", label: "Lexend (lisible)", family: "Griboard Lexend", bold: true },
];
export const DEFAULT_FONT = FONTS[2]; // Caveat (S08g): thick and readable, with a real bold

/** Loads every board font, digit faces included (a face limited by unicode-range is only
 *  fetched when the sample text has one of its characters). */
export function loadFonts(): Promise<unknown> {
  return Promise.all(
    FONTS.flatMap((f) => [
      document.fonts.load(`32px "${f.family}"`, "Aa 0123456789"),
      ...(f.bold ? [document.fonts.load(`700 32px "${f.family}"`, "Aa")] : []),
    ]),
  );
}

export const BRAND = "#0E8C96"; // turquoise of the felt pen tip
export const INK = { light: "#2B2B2B", dark: "#E6ECEE" }; // default ink (no color given)
export const BOARD_BG = { light: "#FAFAF7", dark: "#1E232A" };

let ctx: CanvasRenderingContext2D | null = null;
const widths = new Map<string, number>();

/** Bold (S08g): weight 700 for a font that has it; else a simulated bold stretched to this
 * factor (the validator measures the same: api/app/scenario/metrics.py, BOLD_FAKE). */
export const BOLD_FAKE = 1.04;

/** Width of plain text in the chosen font (canvas); 0.5 em per character without a DOM. */
export function textWidth(text: string, px: number, font: BoardFont, bold = false): number {
  if (bold && !font.bold) return textWidth(text, px, font) * BOLD_FAKE;
  const key = `${font.family}|${px}|${bold ? 7 : 4}|${text}`;
  const hit = widths.get(key);
  if (hit !== undefined) return hit;
  if (!ctx && typeof document !== "undefined") ctx = document.createElement("canvas").getContext("2d");
  let w = text.length * px * (bold ? 0.52 : 0.5);
  if (ctx) {
    ctx.font = `${bold ? "700 " : ""}${px}px "${font.family}"`;
    w = ctx.measureText(text).width;
  }
  widths.set(key, w);
  return w;
}

export function clearWidths(): void {
  widths.clear();
}
