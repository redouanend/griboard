// Fonts of the board and the layout of one resolved line: plain runs and inline $...$
// formulas side by side, measured with the chosen font (the line breaks come from the API).
import { fillLive, type Env } from "@/lib/scenario/expr";

import { texToSvg, type MathSvg } from "./math";
import type { Metrics } from "./prepared";

import { textWidth, type BoardFont } from "./fonts";

export { BOARD_BG, BRAND, DEFAULT_FONT, FONTS, INK, clearWidths, textWidth, type BoardFont } from "./fonts";

export interface Run {
  kind: "text" | "tex";
  text: string;
  x: number; // from the start of the line
  w: number;
  svg?: MathSvg;
}

/** Plain and $...$ parts of a line, live values filled in. */
export function splitRuns(line: string, env: Env, lang: string): { kind: "text" | "tex"; text: string }[] {
  const out: { kind: "text" | "tex"; text: string }[] = [];
  for (const part of line.split(/(\$[^$]*\$)/)) {
    if (!part) continue;
    if (part.length >= 2 && part.startsWith("$") && part.endsWith("$")) {
      // a decimal comma needs braces in LaTeX ({,}) to keep its spacing
      out.push({ kind: "tex", text: texLive(part.slice(1, -1), env, lang) });
    } else {
      out.push({ kind: "text", text: fillLive(part, env, lang) });
    }
  }
  return out;
}

/** LaTeX with its {{expr}} filled in (decimal comma braced). */
export function texLive(tex: string, env: Env, lang: string): string {
  return fillLive(tex, env, lang).replace(/(\d),(\d)/g, "$1{,}$2");
}

export function layoutRuns(line: string, px: number, font: BoardFont, env: Env, lang: string): { runs: Run[]; w: number } {
  let x = 0;
  const runs: Run[] = [];
  for (const r of splitRuns(line, env, lang)) {
    if (r.kind === "tex") {
      const svg = texToSvg(r.text, false);
      runs.push({ ...r, x, w: svg.w * px, svg });
      x += svg.w * px;
    } else {
      const w = textWidth(r.text, px, font);
      runs.push({ ...r, x, w });
      x += w;
    }
  }
  return { runs, w: x };
}

/** Baseline of a line `h` tall whose top is `top`: the glyph box is centred in the line. */
export function baseline(top: number, h: number, px: number, metrics: Metrics, font: BoardFont): number {
  const m = metrics.fonts[font.key] ?? { ascent: 0.9, descent: 0.25 };
  return top + h / 2 + ((m.ascent - m.descent) / 2) * px;
}

/** Title of a folded note fitted to `maxW`: the same size if it fits, a smaller one (down to
 * `minPx`) if that is enough, else cut after the last whole word that fits, with "…". */
export function fitTitle(title: string, maxW: number, px: number, minPx: number, font: BoardFont): { text: string; px: number } {
  const text = title.replace(/\$/g, "").trim();
  const w = textWidth(text, px, font);
  if (w <= maxW) return { text, px };
  if ((px * maxW) / w >= minPx) return { text, px: Math.floor(((px * maxW) / w) * 10) / 10 };
  const words = text.split(/\s+/);
  let cut = "";
  for (const word of words) {
    const next = cut ? `${cut} ${word}` : word;
    if (textWidth(`${next}…`, minPx, font) > maxW) break;
    cut = next;
  }
  if (!cut) {
    // a single long word: cut inside it
    for (const ch of text) {
      if (textWidth(`${cut}${ch}…`, minPx, font) > maxW) break;
      cut += ch;
    }
  }
  return { text: `${cut.replace(/[\s,;:.–-]+$/, "")}…`, px: minPx };
}
