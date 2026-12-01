// Handwritten formulas (S08i): glyphs of the handwriting font, felt-pen delimiters and rules,
// and the boxes the API calibrates against (api/tests/fixtures/math_boxes_hand.json).
// `WRITE_FIXTURES=1 npx vitest run src/lib/board/handmath.test.ts` rewrites the fixture and the
// comparison page (docs/recette/formules-manuscrites.html).
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

import { HAND_GLYPHS } from "./handGlyphs";
import { handDelimPath, isFallback, isHandFont, texToSvg } from "./math";

const root = join(__dirname, "..", "..", "..", "..");
const FIXTURE = join(root, "api", "tests", "fixtures", "math_boxes_hand.json");
const PAGE = join(root, "docs", "recette", "formules-manuscrites.html");

// The 12 formulas of the comparison (fraction, derivative, matrices, sum, integral, root,
// word subscripts, nabla, partial, sets, transpose).
export const HAND_FORMULAS: [string, boolean][] = [
  ["\\frac{\\Delta y}{\\Delta x} = \\frac{3}{4}", true],
  ["f'(x) = 3x^2 - 4x + 1", true],
  ["\\begin{pmatrix} a & b \\\\ c & d \\end{pmatrix}", true],
  ["A = \\begin{pmatrix} a_{11} & \\cdots & a_{1n} \\\\ \\vdots & \\ddots & \\vdots \\\\ a_{m1} & \\cdots & a_{mn} \\end{pmatrix}", true],
  ["\\sum_{k=1}^{n} k = \\frac{n(n+1)}{2}", true],
  ["\\int_0^1 x^2 \\, dx = \\frac{1}{3}", true],
  ["x = \\frac{-b \\pm \\sqrt{b^2 - 4ac}}{2a}", true],
  ["v_{\\text{moy}} = \\frac{d_{\\text{total}}}{t_{\\text{total}}}", true],
  ["\\nabla f(x) = 2Ax + b", true],
  ["\\frac{\\partial f}{\\partial x_i} = \\left( \\frac{1}{2} \\right)^2", true],
  ["x \\in \\mathbb{R}^n", false],
  ["f(x) = x^{\\top} A x + b^{\\top} x + c", true],
];
const FONTS = ["MathJaxFira", ...Object.keys(HAND_GLYPHS)];
// and every formula of the MathJax-Fira calibration (api/tests/fixtures/math_boxes.json)
const CALIBRATED: [string, boolean][] = (JSON.parse(readFileSync(join(root, "api", "tests", "fixtures", "math_boxes.json"), "utf-8")) as { tex: string; display: boolean }[])
  .map((b) => [b.tex.replace(/\{\{[^{}]+?\}\}/g, "88.8"), b.display]);

describe("handwritten formulas", () => {
  it("writes letters and digits with the handwriting glyphs, other symbols with MathJax-Fira", () => {
    const svg = texToSvg("\\nabla x = 2", true, "Caveat");
    const x = HAND_GLYPHS.Caveat[String("x".charCodeAt(0))][3];
    const two = HAND_GLYPHS.Caveat["50"][3];
    expect(svg.inner).toContain(x.slice(1, 40));
    expect(svg.inner).toContain(two.slice(1, 40));
    expect(svg.inner).toContain('data-c="2207"'); // nabla: MathJax-Fira
    const fira = texToSvg("\\nabla x = 2", true, "Lexend");
    expect(fira.inner).not.toContain(x.slice(1, 40));
    expect(isHandFont("Lexend")).toBe(false);
    expect(isHandFont("Kalam")).toBe(true);
  });

  it("draws fraction bars, root signs and large delimiters as felt-pen strokes, small ones as glyphs", () => {
    const frac = texToSvg("\\frac{a}{b}", true, "Caveat");
    expect(frac.inner).not.toContain("<rect");
    expect(frac.inner).toContain('data-hand="1"');
    expect(frac.inner).toContain('stroke-linecap="round"');
    const mat = texToSvg("\\begin{pmatrix} a & b \\\\ c & d \\end{pmatrix}", true, "Caveat");
    expect(mat.inner.match(/data-hand="1"/g)?.length).toBe(2);
    const root = texToSvg("\\sqrt{x}", true, "Kalam");
    expect(root.inner.match(/data-hand="1"/g)?.length).toBe(2); // sign and bar
    const small = texToSvg("f(x)", true, "Caveat");
    expect(small.inner).not.toContain("data-hand");
    expect(small.inner).toContain(HAND_GLYPHS.Caveat["40"][3].slice(1, 30));
  });

  it("S08l: fallback symbols a bit smaller on the baseline, larger letters, room before a prime", () => {
    const svg = texToSvg("\\eta + \\Delta x", true, "Caveat");
    expect(svg.inner.match(/scale\(0\.9\)/g)?.length).toBe(2); // eta and Delta, not x
    expect(isFallback("3B7")).toBe(true);
    expect(isFallback("78")).toBe(false);
    expect(texToSvg("\\eta + \\Delta x", true, "Lexend").inner).not.toContain("scale(0.9)");
    // Caveat: letters 15 % larger than the font (S08l), so wider than before
    const [, , wx] = HAND_GLYPHS.Caveat["120"];
    expect(wx).toBeGreaterThan(0.343 * 1.1); // 0.343 before
    // the prime of f′ gets a little room (it sat on the hook of the f)
    expect(texToSvg("f'(x)", true, "Caveat").inner).toMatch(/data-c="2032"[^>]*translate\(120 0\)|translate\(120 0\)[^>]*data-c="2032"/);
    expect(texToSvg("f'(x)", true, "Lexend").inner).not.toContain("translate(120 0)");
  });

  it("keeps the redrawn strokes inside the box MathJax gave the delimiter", () => {
    for (const kind of ["(", ")", "[", "]", "{", "}", "|", "‖", "⟨", "⟩"]) {
      const d = handDelimPath(kind, [100, -1200, 400, 1200], 3, 60);
      const nums = [...d.matchAll(/(-?\d+) (-?\d+)/g)].map((m) => [Number(m[1]), Number(m[2])]);
      for (const [x, y] of nums) {
        expect(y).toBeGreaterThanOrEqual(-1200 + 30 - 1);
        expect(y).toBeLessThanOrEqual(1200 - 30 + 1);
        if (kind !== "(" && kind !== ")") expect(x).toBeGreaterThanOrEqual(100 + 30 - 15);
      }
    }
  });

  it("renders the 12 comparison formulas in every font without error; boxes match the fixture", () => {
    const boxes: Record<string, Record<string, [number, number]>> = {};
    const all = [...HAND_FORMULAS, ...CALIBRATED.filter(([t]) => !HAND_FORMULAS.some(([h]) => h === t))];
    for (const font of FONTS) {
      boxes[font] = {};
      for (const [tex, display] of all) {
        const svg = texToSvg(tex, display, font);
        expect(svg.error, `${font}: ${tex}`).toBe(false);
        boxes[font][tex] = [Math.round(svg.w * 1000) / 1000, Math.round(svg.h * 1000) / 1000];
      }
    }
    const data = { formulas: all, comparison: HAND_FORMULAS.length, boxes };
    if (process.env.WRITE_FIXTURES) {
      writeFileSync(FIXTURE, `${JSON.stringify(data, null, 1)}\n`);
      writeFileSync(PAGE, comparisonPage());
    }
    expect(JSON.parse(readFileSync(FIXTURE, "utf-8"))).toEqual(data);
  });
});

/** A page with every formula in MathJax-Fira and the three handwriting fonts (for the eye). */
function comparisonPage(): string {
  const cell = (tex: string, display: boolean, font: string) => {
    const s = texToSvg(tex, display, font);
    return `<td><svg width="${s.w * 40}" height="${s.h * 40}" viewBox="${s.viewBox}" style="color:#2B2B2B">${s.inner}</svg></td>`;
  };
  const rows = HAND_FORMULAS.map(([tex, d]) => `<tr>${FONTS.map((f) => cell(tex, d, f)).join("")}</tr>`).join("\n");
  return `<!doctype html><meta charset="utf-8"><title>Formules manuscrites (S08i)</title>
<style>body{background:#FBF8F1;font-family:system-ui;margin:24px}td{padding:14px 22px;border-bottom:1px solid #e8e2d4;vertical-align:middle}th{text-align:left;padding:0 22px}</style>
<h1>Formules : MathJax-Fira (imprimé) et manuscrites</h1>
<table><tr>${FONTS.map((f) => `<th>${f}</th>`).join("")}</tr>
${rows}
</table>
`;
}
