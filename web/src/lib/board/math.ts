// MathJax 4 (npm package, no network), SVG output, packages base + ams + boldsymbol, rounded sans-serif
// math font MathJax-Fira (decision of block C). The same setup as the calibration script
// (scripts/measure-math.mjs). Formulas come from the validated scenario (LaTeX white list
// checked by the API); the SVG is produced by MathJax, not by the model.
//
// Handwritten formulas (S08i): with a handwriting board font (Caveat, Kalam, Shadows), the
// letters, digits and common operators are that font's glyphs (handGlyphs.ts, generated from
// the font files by api/app/scenario/handmath.py) put in place of MathJax-Fira's, so MathJax
// lays the formula out with the true handwriting widths; Greek, big operators, arrows... stay
// in MathJax-Fira. Then the large delimiters, the radical signs and the rules (fraction bars,
// root bars) are redrawn as felt-pen strokes (`handDraw`), inside the box MathJax gave them.
// Lexend (the readable font) keeps the printed formulas.
import { mathjax } from "@mathjax/src/js/mathjax.js";
import { TeX } from "@mathjax/src/js/input/tex.js";
import { SVG } from "@mathjax/src/js/output/svg.js";
import { liteAdaptor } from "@mathjax/src/js/adaptors/liteAdaptor.js";
import { RegisterHTMLHandler } from "@mathjax/src/js/handlers/html.js";
import "@mathjax/src/js/input/tex/base/BaseConfiguration.js";
import "@mathjax/src/js/input/tex/ams/AmsConfiguration.js";
import "@mathjax/src/js/input/tex/boldsymbol/BoldsymbolConfiguration.js";
import { MathJaxFiraFont } from "@mathjax/mathjax-fira-font/js/svg.js";
// Every glyph range the white list can reach is bundled (no Cyrillic, no phonetics), so that a
// conversion never waits for a file: MathJax 4 loads them on demand otherwise.
import "@mathjax/mathjax-fira-font/js/svg/dynamic/accents.js";
import "@mathjax/mathjax-fira-font/js/svg/dynamic/accents-other.js";
import "@mathjax/mathjax-fira-font/js/svg/dynamic/arrows.js";
import "@mathjax/mathjax-fira-font/js/svg/dynamic/calligraphic.js";
import "@mathjax/mathjax-fira-font/js/svg/dynamic/double-struck.js";
import "@mathjax/mathjax-fira-font/js/svg/dynamic/fraktur.js";
import "@mathjax/mathjax-fira-font/js/svg/dynamic/greek.js";
import "@mathjax/mathjax-fira-font/js/svg/dynamic/latin.js";
import "@mathjax/mathjax-fira-font/js/svg/dynamic/latin-b.js";
import "@mathjax/mathjax-fira-font/js/svg/dynamic/latin-bi.js";
import "@mathjax/mathjax-fira-font/js/svg/dynamic/latin-i.js";
import "@mathjax/mathjax-fira-font/js/svg/dynamic/latin-m.js";
import "@mathjax/mathjax-fira-font/js/svg/dynamic/math-other.js";
import "@mathjax/mathjax-fira-font/js/svg/dynamic/monospace.js";
import "@mathjax/mathjax-fira-font/js/svg/dynamic/sans-serif.js";
import "@mathjax/mathjax-fira-font/js/svg/dynamic/script.js";
import "@mathjax/mathjax-fira-font/js/svg/dynamic/shapes.js";
import "@mathjax/mathjax-fira-font/js/svg/dynamic/stretchy.js";
import "@mathjax/mathjax-fira-font/js/svg/dynamic/symbols.js";
import "@mathjax/mathjax-fira-font/js/svg/dynamic/symbols-other.js";
import "@mathjax/mathjax-fira-font/js/svg/dynamic/up-int.js";
import "@mathjax/mathjax-fira-font/js/svg/dynamic/variants.js";

import { HAND_GLYPHS } from "./handGlyphs";

type DynamicFile = { promise: unknown; setup: (f: unknown) => void };

/** Set up the bundled glyph ranges on this font instance (MathJax 4 would otherwise fetch
 * them and ask for a retry, which a synchronous convert cannot do). Every instance needs it:
 * one per handwriting font. */
function preloadFont(font: unknown): void {
  const files = (MathJaxFiraFont as unknown as { dynamicFiles: Record<string, DynamicFile> }).dynamicFiles;
  for (const d of Object.values(files)) {
    if (!d.promise) d.promise = Promise.resolve();
    d.setup(font);
  }
}

/** Board fonts whose formulas are handwritten (Lexend keeps MathJax-Fira). */
export function isHandFont(key: string | undefined): boolean {
  return !!key && key in HAND_GLYPHS;
}

// Math alphanumerics MathJax maps the letters to (italic, bold, bold italic): the handwriting
// has one shape for all of them. Italic h is U+210E (Planck constant).
const ALPHA_BASES = [0x1d434, 0x1d400, 0x1d468]; // italic, bold, bold italic capitals

/** Put the handwriting glyphs of `key` in place of MathJax-Fira's on this font instance. */
function putHandGlyphs(font: unknown, key: string): void {
  const glyphs = HAND_GLYPHS[key];
  const chars: Record<number, unknown> = {};
  for (const [cp, [h, d, w, p]] of Object.entries(glyphs)) chars[Number(cp)] = [h, d, w, { p: p.replace(/^M/, "") }]; // MathJax adds the first "M"
  const normal: Record<number, unknown> = { ...chars };
  for (const base of ALPHA_BASES) {
    for (let i = 0; i < 26; i++) {
      const upper = chars[0x41 + i];
      const lower = chars[0x61 + i];
      if (upper) normal[base + i] = upper;
      if (lower) normal[base + 26 + i] = lower;
    }
  }
  if (chars[0x68]) normal[0x210e] = chars[0x68];
  // the minus sign: the font's own, else its hyphen
  if (!chars[0x2212] && chars[0x2d]) normal[0x2212] = chars[0x2d];
  const f = font as { variant: Record<string, unknown>; defineChars: (name: string, c: Record<number, unknown>) => void };
  f.defineChars("normal", normal);
  for (const v of ["italic", "bold", "bold-italic", "-tex-mathit"]) if (f.variant[v]) f.defineChars(v, chars);
}

export interface MathSvg {
  inner: string; // content of the <svg> (paths, in thousandths of an em)
  viewBox: string;
  w: number; // em
  h: number; // em
  ascent: number; // em above the baseline
  error: boolean;
  /** S13f: the ink drawn, viewBox included ([x, y, w, h] in em from the viewBox's top left):
   * a hand-drawn root or fraction bar can go past the viewBox (marks go round this). */
  ink?: [number, number, number, number];
}

type Doc = ReturnType<typeof mathjax.document>;
const docs = new Map<string, Doc>();
let adaptor: ReturnType<typeof liteAdaptor> | null = null;
const cache = new Map<string, MathSvg>();

function setup(hand: string): Doc {
  let doc = docs.get(hand);
  if (!doc) {
    if (!adaptor) {
      adaptor = liteAdaptor();
      RegisterHTMLHandler(adaptor);
    }
    const output = new SVG({ fontCache: "none", fontData: MathJaxFiraFont, linebreaks: { inline: false } });
    preloadFont(output.font);
    if (hand) putHandGlyphs(output.font, hand);
    doc = mathjax.document("", {
      InputJax: new TeX({ packages: ["base", "ams", "boldsymbol"] }),
      OutputJax: output,
    });
    docs.set(hand, doc);
  }
  return doc;
}

/** The SVG of a formula; `font`: key of the board font (handwritten formulas for a
 *  handwriting font, MathJax-Fira otherwise). */
export function texToSvg(tex: string, display: boolean, font?: string): MathSvg {
  const hand = isHandFont(font) ? font! : "";
  const key = `${display ? "D" : "I"}${hand}|${tex}`;
  const hit = cache.get(key);
  if (hit) return hit;
  const d = setup(hand);
  const node = d.convert(tex, { display, em: 16, ex: 8, containerWidth: 1600 });
  const a = adaptor!;
  const svg = a.firstChild(node) as LiteNode;
  if (hand) handDraw(svg, seedOf(tex));
  const viewBox = a.getAttribute(svg, "viewBox") ?? "0 0 0 0";
  const [minX, minY, w, h] = viewBox.split(/\s+/).map(Number);
  const html = a.outerHTML(node);
  const drawn = inkBox(svg);
  let ink: MathSvg["ink"];
  if (drawn) {
    const x0 = Math.min(minX, drawn[0]);
    const y0 = Math.min(minY, drawn[1]);
    const x1 = Math.max(minX + w, drawn[2]);
    const y1 = Math.max(minY + h, drawn[3]);
    ink = [(x0 - minX) / 1000, (y0 - minY) / 1000, (x1 - x0) / 1000, (y1 - y0) / 1000];
  }
  const out: MathSvg = {
    inner: a.innerHTML(svg),
    viewBox,
    w: w / 1000,
    h: h / 1000,
    ascent: -minY / 1000,
    error: html.includes("data-mjx-error") || html.includes("merror"),
    ink,
  };
  if (cache.size > 4000) cache.clear(); // live values in formulas: one entry per value shown
  cache.set(key, out);
  return out;
}

// --- Felt-pen strokes (S08i) ------------------------------------------------------------------

type LiteNode = Parameters<ReturnType<typeof liteAdaptor>["getAttribute"]>[0];
type Box = [number, number, number, number]; // x0, y0, x1, y1 (font units, y up)
type Affine = [number, number, number, number]; // sx, sy, tx, ty

/** Stroke width of the redrawn strokes, in thousandths of an em (Caveat's own stroke). */
export const HAND_STROKE = 62;
/** A delimiter is redrawn when MathJax made it taller than this (em): a normal-size one is the
 * handwriting glyph itself. */
const HAND_DELIM_MIN = 1.15;

const KIND: Record<string, string> = {};
const kinds: [string, string[]][] = [
  ["(", ["28", "239B", "239C", "239D"]],
  [")", ["29", "239E", "239F", "23A0"]],
  ["[", ["5B", "23A1", "23A2", "23A3"]],
  ["]", ["5D", "23A4", "23A5", "23A6"]],
  ["{", ["7B", "23A7", "23A8", "23A9"]],
  ["}", ["7D", "23AB", "23AC", "23AD"]],
  ["|", ["7C", "2223", "23D0", "2758"]],
  ["‖", ["2016", "2225"]],
  ["⟨", ["27E8", "2329", "3008"]],
  ["⟩", ["27E9", "232A", "3009"]],
  ["√", ["221A", "23B7"]],
];
for (const [k, cs] of kinds) for (const c of cs) KIND[c] = k;

function seedOf(s: string): number {
  let h = 7;
  for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) % 100003;
  return h;
}

function jitter(seed: number, i: number): number {
  const x = Math.sin(seed * 12.9898 + i * 78.233) * 43758.5453;
  return (x - Math.floor(x)) * 2 - 1;
}

function parseTransform(t: string | null | undefined): Affine {
  let m: Affine = [1, 1, 0, 0];
  if (!t) return m;
  for (const [, fn, args] of t.matchAll(/(translate|scale)\(([^)]*)\)/g)) {
    const n = args.split(/[\s,]+/).filter(Boolean).map(Number);
    if (fn === "translate") m = [m[0], m[1], m[2] + m[0] * n[0], m[3] + m[1] * (n[1] ?? 0)];
    else m = [m[0] * n[0], m[1] * (n[1] ?? n[0]), m[2], m[3]];
  }
  return m;
}

function compose(a: Affine, b: Affine): Affine {
  return [a[0] * b[0], a[1] * b[1], a[2] + a[0] * b[2], a[3] + a[1] * b[3]];
}

/** Points of a path made of absolute commands (MathJax and fontTools paths). */
function pathPoints(d: string): [number, number][] {
  const out: [number, number][] = [];
  let cmd = "M";
  let x = 0;
  let y = 0;
  const toks = d.match(/[A-Za-z]|-?\d*\.?\d+(?:e-?\d+)?/g) ?? [];
  for (let i = 0; i < toks.length; ) {
    const t = toks[i];
    if (/[A-Za-z]/.test(t)) {
      cmd = t.toUpperCase();
      i++;
      continue;
    }
    if (cmd === "H") x = Number(toks[i++]);
    else if (cmd === "V") y = Number(toks[i++]);
    else {
      x = Number(toks[i]);
      y = Number(toks[i + 1]);
      i += 2;
    }
    out.push([x, y]);
  }
  return out;
}

function grow(box: Box | null, x: number, y: number): Box {
  return box ? [Math.min(box[0], x), Math.min(box[1], y), Math.max(box[2], x), Math.max(box[3], y)] : [x, y, x, y];
}

/** Ink box of a node's content in its own coordinates (its transform left out). */
function inkBox(node: LiteNode, m: Affine = [1, 1, 0, 0]): Box | null {
  const a = adaptor!;
  let box: Box | null = null;
  for (const child of a.childNodes(node) as LiteNode[]) {
    const kind = a.kind(child);
    if (kind === "#text") continue;
    const cm = compose(m, parseTransform(a.getAttribute(child, "transform")));
    if (kind === "path") {
      for (const [x, y] of pathPoints(a.getAttribute(child, "d") ?? "")) box = grow(box, cm[0] * x + cm[2], cm[1] * y + cm[3]);
    } else if (kind === "rect") {
      const x = Number(a.getAttribute(child, "x") ?? 0);
      const y = Number(a.getAttribute(child, "y") ?? 0);
      const w = Number(a.getAttribute(child, "width") ?? 0);
      const h = Number(a.getAttribute(child, "height") ?? 0);
      box = grow(box, cm[0] * x + cm[2], cm[1] * y + cm[3]);
      box = grow(box, cm[0] * (x + w) + cm[2], cm[1] * (y + h) + cm[3]);
    } else {
      const b = inkBox(child, cm);
      if (b) box = grow(grow(box, b[0], b[1]), b[2], b[3]);
    }
  }
  return box;
}

/** Kind of delimiter drawn by an <mo> node (its first known glyph), or "". */
function delimKind(node: LiteNode): string {
  const a = adaptor!;
  for (const child of a.childNodes(node) as LiteNode[]) {
    if (a.kind(child) === "#text") continue;
    const c = a.getAttribute(child, "data-c");
    if (c && KIND[c.toUpperCase()]) return KIND[c.toUpperCase()];
    const k = delimKind(child);
    if (k) return k;
  }
  return "";
}

const n = (v: number) => Math.round(v);

/** A felt-pen path (round ends) drawn inside `box` for a delimiter or a radical sign. */
export function handDelimPath(kind: string, box: Box, seed: number, sw = HAND_STROKE): string {
  const i = sw / 2;
  const [x0, y0, x1, y1] = [box[0] + i, box[1] + i, box[2] - i, box[3] - i];
  const w = Math.max(1, x1 - x0);
  const h = Math.max(1, y1 - y0);
  const ym = (y0 + y1) / 2;
  const j = (k: number, amp: number) => amp * jitter(seed, k);
  switch (kind) {
    case "(":
    case ")": {
      const out = kind === "(" ? x1 : x0;
      const inn = kind === "(" ? x0 : x1;
      const bow = (inn - out) * 1.25; // control points beyond the inner side: the curve reaches it
      return `M${n(out + j(1, w * 0.05))} ${n(y1)}C${n(out + bow)} ${n(y1 - h * 0.3 + j(2, h * 0.02))} ${n(out + bow)} ${n(y0 + h * 0.3 + j(3, h * 0.02))} ${n(out + j(4, w * 0.05))} ${n(y0)}`;
    }
    case "[":
    case "]": {
      const out = kind === "[" ? x1 : x0;
      const inn = kind === "[" ? x0 + w * 0.15 : x1 - w * 0.15;
      return `M${n(out)} ${n(y1 - Math.abs(j(1, sw * 0.2)))}L${n(inn + j(2, w * 0.06))} ${n(y1)}L${n(inn + j(3, w * 0.06))} ${n(y0)}L${n(out)} ${n(y0 + Math.abs(j(4, sw * 0.2)))}`;
    }
    case "{":
    case "}": {
      const s = kind === "{" ? 1 : -1;
      const out = kind === "{" ? x1 : x0;
      const mid = kind === "{" ? x0 + w * 0.45 : x1 - w * 0.45;
      const tip = kind === "{" ? x0 : x1;
      return (
        `M${n(out)} ${n(y1)}C${n(mid)} ${n(y1)} ${n(mid + s * w * 0.05)} ${n(y1 - h * 0.08)} ${n(mid)} ${n(ym + h * 0.12)}` +
        `C${n(mid)} ${n(ym + h * 0.03)} ${n(tip + s * w * 0.15)} ${n(ym)} ${n(tip)} ${n(ym)}` +
        `C${n(tip + s * w * 0.15)} ${n(ym)} ${n(mid)} ${n(ym - h * 0.03)} ${n(mid)} ${n(ym - h * 0.12)}` +
        `C${n(mid + s * w * 0.05)} ${n(y0 + h * 0.08)} ${n(mid)} ${n(y0)} ${n(out)} ${n(y0)}`
      );
    }
    case "|": {
      const xm = (x0 + x1) / 2;
      return `M${n(xm + j(1, sw * 0.3))} ${n(y1)}Q${n(xm + j(2, sw * 0.6))} ${n(ym)} ${n(xm + j(3, sw * 0.3))} ${n(y0)}`;
    }
    case "‖": {
      const xa = x0 + w * 0.2;
      const xb = x1 - w * 0.2;
      return `M${n(xa)} ${n(y1)}L${n(xa + j(1, sw * 0.3))} ${n(y0)}M${n(xb)} ${n(y1)}L${n(xb + j(2, sw * 0.3))} ${n(y0)}`;
    }
    case "⟨":
    case "⟩": {
      const out = kind === "⟨" ? x1 : x0;
      const tip = kind === "⟨" ? x0 : x1;
      return `M${n(out)} ${n(y1)}L${n(tip + j(1, w * 0.05))} ${n(ym)}L${n(out)} ${n(y0)}`;
    }
    case "√":
      // short rising tick, down to the bottom, up to the top right (where the bar starts)
      return `M${n(x0)} ${n(y0 + h * 0.42)}L${n(x0 + w * 0.22)} ${n(y0 + h * 0.5 + j(1, h * 0.02))}L${n(x0 + w * 0.5 + j(2, w * 0.04))} ${n(y0)}L${n(x1 + i)} ${n(y1 + i * 0.4)}`;
    default:
      return "";
  }
}

/** A felt-pen rule (fraction bar, root bar, overline) in place of a filled rectangle. */
export function handRulePath(x: number, y: number, w: number, h: number, seed: number): { d: string; sw: number } {
  const sw = Math.min(HAND_STROKE, Math.max(h, 40));
  const ym = y + h / 2;
  const x0 = x + sw / 2;
  const x1 = Math.max(x0 + 1, x + w - sw / 2);
  const bow = Math.min(18, w * 0.02) * jitter(seed, 7);
  return { d: `M${n(x0)} ${n(ym + jitter(seed, 8) * 6)}Q${n((x0 + x1) / 2)} ${n(ym + bow)} ${n(x1)} ${n(ym + jitter(seed, 9) * 6)}`, sw };
}

function strokeNode(d: string, sw: number): LiteNode {
  return adaptor!.node("path", {
    d,
    fill: "none",
    stroke: "currentColor",
    "stroke-width": String(n(sw)),
    "stroke-linecap": "round",
    "stroke-linejoin": "round",
    "data-hand": "1",
  }) as LiteNode;
}

/** S08l: the MathJax-Fira symbols written among handwriting (Greek, big operators, nabla,
 * partial, double-struck sets, infinity) are a bit smaller, on the baseline, centered in their
 * place (the formula box does not change). */
export const FALLBACK_SCALE = 0.9;
const FALLBACK_CPS = new Set([0x2211, 0x220f, 0x222b, 0x222e, 0x2207, 0x2202, 0x211d, 0x2115, 0x2124, 0x211a, 0x2102, 0x221e, 0x1d715]);

export function isFallback(c: string | null | undefined): boolean {
  if (!c) return false;
  const cp = parseInt(c, 16);
  return (cp >= 0x391 && cp <= 0x3c9) || (cp >= 0x1d6a8 && cp <= 0x1d7c9) || FALLBACK_CPS.has(cp);
}

function shrinkFallback(node: LiteNode): void {
  const a = adaptor!;
  const xs = pathPoints(a.getAttribute(node, "d") ?? "").map(([x]) => x);
  if (!xs.length) return;
  const cx = (Math.min(...xs) + Math.max(...xs)) / 2;
  const s = FALLBACK_SCALE;
  const own = a.getAttribute(node, "transform");
  a.setAttribute(node, "transform", `${own ? `${own} ` : ""}translate(${n(cx * (1 - s))} 0) scale(${s})`);
}

/** S08l: the prime of f′ (MathJax-Fira's, in superscript) sits on the hook of a handwritten f:
 * a little room before it (in its own units, ~0.08 em), the formula box unchanged. */
export const PRIME_SHIFT = 120;

function nudgePrime(node: LiteNode): void {
  const a = adaptor!;
  const own = a.getAttribute(node, "transform");
  a.setAttribute(node, "transform", `${own ? `${own} ` : ""}translate(${PRIME_SHIFT} 0)`);
}

/** Redraw the large delimiters, the radical signs and the rules of a MathJax SVG as felt-pen
 * strokes, each inside the box MathJax drew it in (the formula box does not change). */
export function handDraw(svg: LiteNode, seed: number): void {
  const a = adaptor!;
  let count = 0;
  const visit = (node: LiteNode) => {
    for (const child of [...(a.childNodes(node) as LiteNode[])]) {
      const kind = a.kind(child);
      if (kind === "#text") continue;
      if (kind === "path") {
        const c = a.getAttribute(child, "data-c");
        if (isFallback(c)) shrinkFallback(child);
        else if (c === "2032") nudgePrime(child);
        continue;
      }
      if (kind === "rect") {
        const w = Number(a.getAttribute(child, "width") ?? 0);
        const h = Number(a.getAttribute(child, "height") ?? 0);
        if (w > 3 * h && h <= 150) {
          const r = handRulePath(Number(a.getAttribute(child, "x") ?? 0), Number(a.getAttribute(child, "y") ?? 0), w, h, seed + count++);
          a.replace(strokeNode(r.d, r.sw), child);
        }
        continue;
      }
      if (a.getAttribute(child, "data-mml-node") === "mo") {
        const dk = delimKind(child);
        const box = dk ? inkBox(child) : null;
        if (dk && box && (dk === "√" || box[3] - box[1] > HAND_DELIM_MIN * 1000)) {
          const d = handDelimPath(dk, box, seed + count++);
          for (const c of [...(a.childNodes(child) as LiteNode[])]) a.remove(c);
          a.append(child, strokeNode(d, HAND_STROKE));
          continue;
        }
      }
      visit(child);
    }
  };
  visit(svg);
}

/** Convert formulas ahead of time, a few per idle period, so that the first frame showing one
 * does not wait for MathJax (S05: no stall during a motion). */
export function prewarm(items: { tex: string; display: boolean }[], font?: string): () => void {
  const hand = isHandFont(font) ? font! : "";
  const todo = items.filter((x) => !cache.has(`${x.display ? "D" : "I"}${hand}|${x.tex}`));
  let handle = 0;
  const idle =
    typeof window !== "undefined" && "requestIdleCallback" in window
      ? (cb: () => void) => window.requestIdleCallback(cb, { timeout: 500 })
      : (cb: () => void) => window.setTimeout(cb, 16);
  const cancel =
    typeof window !== "undefined" && "cancelIdleCallback" in window
      ? (h: number) => window.cancelIdleCallback(h)
      : (h: number) => window.clearTimeout(h);
  const step = () => {
    const t0 = performance.now();
    while (todo.length && performance.now() - t0 < 8) {
      const x = todo.shift()!;
      try {
        texToSvg(x.tex, x.display, font);
      } catch {
        /* shown as an error when drawn */
      }
    }
    if (todo.length) handle = idle(step);
  };
  handle = idle(step);
  return () => cancel(handle);
}
