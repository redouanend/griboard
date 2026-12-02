// S09b: the LaTeX commands of higher-education documents that the reading now accepts (the API
// white list, api/app/scenario/tex.py) are drawn by the board, printed and handwritten. A
// command MathJax (base + ams) does not know is converted by the API before it gets here
// (api/app/entree/latex.py: \coloneqq, \argmin, \argmax); the converted forms are drawn too.
import { describe, expect, it } from "vitest";

import { HAND_GLYPHS } from "./handGlyphs";
import { texToSvg } from "./math";

export const S09B_FORMULAS = [
  "\\Delta\\theta_j \\triangleq \\frac{\\partial J}{\\partial \\theta_j}",
  "A \\iff B \\implies C \\Rightarrow D \\Leftrightarrow E",
  "x \\longleftrightarrow y \\longrightarrow z, \\; f : x \\mapsto x^2",
  "X^{\\top} X, \\; X^{\\intercal} y",
  "\\lVert w \\rVert^2 + \\lvert b \\rvert",
  "\\boldsymbol{\\theta} \\in \\mathbb{R}^n, \\; \\mathcal{L}(\\mathbf{w}), \\; \\operatorname{Var}(X)",
  "\\hat{y} = \\bar{x} + \\tilde{z}",
  "\\nabla_\\theta J \\propto \\partial f, \\; a \\approx b, \\; y \\sim \\mathcal{N}(0, 1)",
  "\\forall x \\in E, \\; \\exists y",
  // converted forms (api/app/entree/latex.py)
  "x := 2",
  "\\operatorname*{argmin}_{\\theta} J(\\theta) = \\operatorname*{argmax}_{\\theta} L(\\theta)",
];

const FONTS = ["", ...Object.keys(HAND_GLYPHS)];

describe("S09b commands", () => {
  for (const font of FONTS) {
    it(`draws every accepted command (${font || "MathJax-Fira"})`, () => {
      for (const tex of S09B_FORMULAS) {
        const svg = texToSvg(tex, true, font || undefined);
        expect(svg.error, tex).toBe(false);
        expect(svg.w, tex).toBeGreaterThan(0.5);
      }
    });
  }
});
