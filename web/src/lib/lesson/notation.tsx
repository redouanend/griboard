// R4 (night test of 10/12, points 44 and 45): a short formula written as plain text outside the
// board (subtitles, pins, a tutor's answer) is shown with its indices and exponents (`x_j^(i)`
// as x with j below and (i) above, `θ_j`, `$\theta_j$`), and markdown marks (`*…*`, `**…**`)
// are never shown as such. The board itself writes formulas with MathJax (the API turns such
// notation into `$…$`, api/app/scenario/notation.py).
import type { ReactNode } from "react";

const TEX_GREEK: Record<string, string> = {
  alpha: "α", beta: "β", gamma: "γ", delta: "δ", epsilon: "ϵ", varepsilon: "ε", zeta: "ζ", eta: "η",
  theta: "θ", lambda: "λ", mu: "μ", nu: "ν", xi: "ξ", pi: "π", rho: "ρ", sigma: "σ", tau: "τ",
  phi: "ϕ", varphi: "φ", chi: "χ", psi: "ψ", omega: "ω", Delta: "Δ", Sigma: "Σ", Omega: "Ω", Phi: "Φ",
};

export type Piece = { text: string; sub?: string; sup?: string };

const IDX = "[A-Za-z0-9]{1,3}";
const SUB = `_(?:\\{(${IDX}(?:,${IDX})?)\\}|(${IDX}))`;
const SUP = `\\^(?:\\{\\(?(${IDX})\\)?\\}|\\((${IDX})\\)|([0-9A-Za-z]))`;
const BASE = "(?<![A-Za-z0-9\\\\])([A-Za-z]|[α-ωΑ-Ωϵϕ])";
const INDEXED = new RegExp(`${BASE}(?:${SUB}(?:${SUP})?|${SUP}(?:${SUB})?)(?![A-Za-z0-9_^])`, "g");

/** The text without markdown marks, simple TeX written in plain letters (`\theta` -> θ,
 * `$…$` delimiters and braces of single indices dropped). */
export function plainNotation(text: string): string {
  return text
    .replace(/\*\*/g, "")
    .replace(/(^|[^*\w])\*(?![*\s])([^*\n]{1,120}?)(?<!\s)\*(?![*\w])/g, "$1$2")
    // a subtitle is cut in words: a mark left alone at the edge of a word (« *bootstrap »)
    .replace(/(^|\s)\*+(?=[^\s*])/g, "$1")
    .replace(/(?<=[^\s*])\*+(?=$|\s|[.,;:!?)»])/g, "")
    .replace(/\\([A-Za-z]+)/g, (m, name: string) => TEX_GREEK[name] ?? m)
    .replace(/\$([^$]*)\$/g, "$1");
}

/** The pieces of a text: plain runs, and indexed quantities (base, index below, exponent). */
export function notationPieces(text: string): Piece[] {
  const clean = plainNotation(text);
  const out: Piece[] = [];
  let at = 0;
  for (const m of clean.matchAll(INDEXED)) {
    const start = m.index ?? 0;
    if (start > at) out.push({ text: clean.slice(at, start) });
    const subFirst = clean[start + m[1].length] === "_";
    // groups: 1 base; sub first: 2-3 sub, 4-6 exponent; exponent first: 7-9, then 10-11 sub
    const sub = subFirst ? m[2] ?? m[3] : m[10] ?? m[11];
    const supWrapped = subFirst ? m[4] ?? m[5] : m[7] ?? m[8];
    const supPlain = subFirst ? m[6] : m[9];
    const sup = supWrapped ? `(${supWrapped})` : supPlain;
    out.push({ text: m[1], ...(sub ? { sub } : {}), ...(sup ? { sup } : {}) });
    at = start + m[0].length;
  }
  if (at < clean.length) out.push({ text: clean.slice(at) });
  return out;
}

/** A text with its notation written as a teacher writes it (HTML sub / sup). */
export function Notation({ text }: { text: string }): ReactNode {
  const pieces = notationPieces(text);
  if (pieces.length === 1 && !pieces[0].sub && !pieces[0].sup) return pieces[0].text;
  return pieces.map((p, i) =>
    p.sub || p.sup ? (
      <span key={i} className="notation">
        {p.text}
        {p.sub ? <sub>{p.sub}</sub> : null}
        {p.sup ? <sup>{p.sup}</sup> : null}
      </span>
    ) : (
      <span key={i}>{p.text}</span>
    ),
  );
}
