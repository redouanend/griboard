// S14: the title of the home page, written with the felt pen like a line of the board: the
// same left-to-right reveal per line, the same writing speed, then the felt-pen underline.
// Pure functions (the component is components/home/HandTitle.tsx).
import { WRITE_CPS } from "@/lib/board/timing";

export const TITLE = "Qu'est-ce que tu veux apprendre ?";
export const TITLE_WAIT_MS = 250; // the page settles before the pen starts
export const UNDERLINE_MS = 450;
export const TITLE_PX = { min: 34, max: 60 }; // font size, phone to desktop
export const LINE_HEIGHT = 1.12;

/** Time to write `chars` characters at the speed of the board (ms). */
export function writeMs(chars: number): number {
  return (Math.max(1, chars) / WRITE_CPS) * 1000;
}

export interface TitleFrame {
  write: number; // share of the text written (0 → 1)
  underline: number; // share of the underline traced (0 → 1)
  done: boolean;
}

/** Where the writing is, `ms` after the page was ready. */
export function titleFrame(ms: number, chars: number): TitleFrame {
  const w = writeMs(chars);
  const t = ms - TITLE_WAIT_MS;
  const write = Math.min(1, Math.max(0, t / w));
  const underline = Math.min(1, Math.max(0, (t - w) / UNDERLINE_MS));
  return { write, underline, done: underline >= 1 };
}

/** Font size for the width available: the whole title on one line on a desktop. */
export function titlePx(width: number): number {
  return Math.round(Math.max(TITLE_PX.min, Math.min(TITLE_PX.max, width / 13.5)));
}

/** Greedy line breaking on spaces (« ? » stays with the word before it). */
export function wrapTitle(text: string, maxW: number, measure: (s: string) => number): string[] {
  const words = text.replace(/ ([?!:;])/g, " $1").split(" ").filter(Boolean);
  const lines: string[] = [];
  let line = "";
  for (const word of words) {
    const next = line ? `${line} ${word}` : word;
    if (line && measure(next) > maxW) {
      lines.push(line);
      line = word;
    } else {
      line = next;
    }
  }
  if (line) lines.push(line);
  return lines;
}

export interface TitleRow {
  text: string;
  x: number;
  top: number;
  w: number;
  h: number;
  base: number; // baseline (y)
}

/** The rows of the title, centred in `width`. */
export function titleRows(text: string, width: number, px: number, measure: (s: string) => number): { rows: TitleRow[]; height: number } {
  const h = px * LINE_HEIGHT;
  const rows = wrapTitle(text, width, measure).map((line, i) => {
    const w = measure(line);
    return { text: line, x: (width - w) / 2, top: i * h, w, h, base: i * h + px * 0.86 };
  });
  return { rows, height: rows.length * h + px * 0.3 }; // room for the underline
}

/** Like the rows of the board: the width shown of each row at share `p`, and the pen tip. */
export function revealRows(rows: TitleRow[], p: number): { shown: number[]; tip: [number, number] | null } {
  const total = rows.reduce((n, r) => n + Math.max(r.w, 1), 0);
  let cursor = p * total;
  let tip: [number, number] | null = null;
  const shown = rows.map((r) => {
    const w = Math.max(r.w, 1);
    const s = Math.min(w, Math.max(0, cursor));
    cursor -= w;
    if (s > 0 && s < w) tip = [r.x + s, r.base];
    return s;
  });
  return { shown, tip };
}
