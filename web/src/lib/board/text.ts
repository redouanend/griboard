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
  bold?: boolean; // **...** or a bold element (S08g)
  x: number; // from the start of the line
  w: number;
  svg?: MathSvg;
}

const BOLD = "**";
const MARKUP = /(\$[^$]*\$|\{\{.*?\}\})/;

/** Plain parts of a text cut at its bold marks (never inside $...$ or {{...}}): [part, toggles
 * the bold before it]. */
function boldParts(text: string): { text: string; toggle: boolean }[] {
  const out: { text: string; toggle: boolean }[] = [];
  let toggle = false;
  for (const [k, seg] of text.split(MARKUP).entries()) {
    if (!seg) continue;
    if (k % 2) {
      // a formula or a live value (odd parts of the split): never cut
      out.push({ text: seg, toggle });
      toggle = false;
      continue;
    }
    seg.split(BOLD).forEach((p, i) => {
      if (i) toggle = !toggle;
      if (p) {
        out.push({ text: p, toggle });
        toggle = false;
      }
    });
  }
  if (toggle) out.push({ text: "", toggle });
  return out;
}

/** The text without its bold marks (the validator's plain_text). */
export function plainText(text: string): string {
  return boldParts(text).map((p) => p.text).join("");
}

/** Plain and $...$ parts of a line, live values filled in; `bold`: what each part is written in
 * (the line's words close their own bold marks, S08g). */
export function splitRuns(line: string, env: Env, lang: string, bold = false): { kind: "text" | "tex"; text: string; bold: boolean }[] {
  const out: { kind: "text" | "tex"; text: string; bold: boolean }[] = [];
  let state = false;
  for (const { text: part, toggle } of boldParts(line)) {
    if (toggle) state = !state;
    if (!part) continue;
    const b = bold || state;
    if (part.length >= 2 && part.startsWith("$") && part.endsWith("$")) {
      // a decimal comma needs braces in LaTeX ({,}) to keep its spacing
      out.push({ kind: "tex", text: texLive(part.slice(1, -1), env, lang), bold: b });
    } else {
      const text = fillLive(part, env, lang);
      const last = out[out.length - 1];
      if (last && last.kind === "text" && last.bold === b) last.text += text;
      else out.push({ kind: "text", text, bold: b });
    }
  }
  return out;
}

/** Width of the first `upto` plain characters of a line (bold marks left out), in the chosen
 * font: where a piece of a text starts and ends (S08g marks). */
export function prefixWidth(line: string, upto: number, px: number, font: BoardFont, env: Env, lang: string, bold = false): number {
  const marks = new Set<number>();
  let at = 0;
  for (const [k, seg] of line.split(MARKUP).entries()) {
    if (k % 2 === 0) for (let i = seg.indexOf(BOLD); i >= 0; i = seg.indexOf(BOLD, i + BOLD.length)) marks.add(at + i);
    at += seg.length;
  }
  let ri = 0;
  let n = 0;
  while (n < upto && ri < line.length) {
    if (marks.has(ri)) {
      ri += BOLD.length;
      continue;
    }
    ri++;
    n++;
  }
  return layoutRuns(line.slice(0, ri), px, font, env, lang, bold).w;
}

/** LaTeX with its {{expr}} filled in (decimal comma braced). */
export function texLive(tex: string, env: Env, lang: string): string {
  return fillLive(tex, env, lang).replace(/(\d),(\d)/g, "$1{,}$2");
}

export function layoutRuns(line: string, px: number, font: BoardFont, env: Env, lang: string, bold = false): { runs: Run[]; w: number } {
  let x = 0;
  const runs: Run[] = [];
  for (const r of splitRuns(line, env, lang, bold)) {
    if (r.kind === "tex") {
      const svg = texToSvg(r.text, false, font.key);
      runs.push({ ...r, x, w: svg.w * px, svg });
      x += svg.w * px;
    } else {
      const w = textWidth(r.text, px, font, r.bold);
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
