// Print the MathJax-Fira glyph metrics (width, height, depth in em) used by the validator's
// LaTeX box estimate (api/app/scenario/tex.py), as Python literals to paste there.
// Run: node scripts/fira-metrics.mjs
import { mathjax } from "@mathjax/src/js/mathjax.js";
import { TeX } from "@mathjax/src/js/input/tex.js";
import { SVG } from "@mathjax/src/js/output/svg.js";
import { liteAdaptor } from "@mathjax/src/js/adaptors/liteAdaptor.js";
import { RegisterHTMLHandler } from "@mathjax/src/js/handlers/html.js";
import "@mathjax/src/js/input/tex/base/BaseConfiguration.js";
import "@mathjax/src/js/input/tex/ams/AmsConfiguration.js";
import { MathJaxFiraFont } from "@mathjax/mathjax-fira-font/js/svg.js";

const DYNAMIC = [
  "accents", "accents-other", "arrows", "calligraphic", "double-struck", "fraktur", "greek",
  "latin", "latin-b", "latin-bi", "latin-i", "latin-m", "math-other", "monospace",
  "sans-serif", "script", "shapes", "stretchy", "symbols", "symbols-other", "up-int",
  "variants",
];
for (const name of DYNAMIC) await import(`@mathjax/mathjax-fira-font/js/svg/dynamic/${name}.js`);
const output = new SVG({ fontCache: "none", fontData: MathJaxFiraFont, linebreaks: { inline: false } });
for (const d of Object.values(MathJaxFiraFont.dynamicFiles)) {
  if (d.promise) continue;
  d.promise = Promise.resolve();
  d.setup(output.font);
}
const adaptor = liteAdaptor();
RegisterHTMLHandler(adaptor);
const doc = mathjax.document("", { InputJax: new TeX({ packages: ["base", "ams"] }), OutputJax: output });

const r3 = (x) => Math.round(x * 1000) / 1000;
/** (width, height, depth) in em of a formula rendered alone. */
function box(tex, display = false) {
  const node = doc.convert(tex, { display, em: 16, ex: 8, containerWidth: 1600 });
  const html = adaptor.outerHTML(node);
  if (html.includes("merror") || html.includes("data-mjx-error")) throw new Error(tex);
  const svg = adaptor.firstChild(node);
  const [, minY, w, h] = adaptor.getAttribute(svg, "viewBox").split(/\s+/).map(Number);
  return [r3(w / 1000), r3(-minY / 1000), r3((h + minY) / 1000)];
}
const py = (x) => JSON.stringify(x).replace(/\[/g, "(").replace(/\]/g, ")");
const widths = (list, wrap) => py(list.map((c) => box(wrap(c))[0]));
const BS = String.fromCharCode(92); // backslash
const named = (names, wrap = (n) => BS + n) =>
  "{" + names.map((n) => `"${n}": ${py(safeBox(wrap(n)))}`).join(", ") + "}";
function safeBox(tex) {
  try {
    return box(tex);
  } catch {
    return null; // not in base + ams (e.g. \degree): keep the old value
  }
}

const lower = [..."abcdefghijklmnopqrstuvwxyz"];
const upper = [..."ABCDEFGHIJKLMNOPQRSTUVWXYZ"];
console.log("IT_LOWER", widths(lower, (c) => c));
console.log("IT_UPPER", widths(upper, (c) => c));
console.log("RM_LOWER", widths(lower, (c) => `${BS}mathrm{${c}}`));
console.log("RM_UPPER", widths(upper, (c) => `${BS}mathrm{${c}}`));
console.log("lower h/d", py(lower.map((c) => box(c).slice(1))));
console.log("upper h/d", py(upper.map((c) => box(c).slice(1))));
console.log("digits", py([..."0123456789"].map((c) => box(c))));
console.log("GREEK", named(["alpha", "beta", "gamma", "delta", "epsilon", "varepsilon", "zeta", "eta", "theta", "vartheta", "iota", "kappa", "lambda", "mu", "nu", "xi", "pi", "varpi", "rho", "varrho", "sigma", "varsigma", "tau", "upsilon", "phi", "varphi", "chi", "psi", "omega", "Gamma", "Delta", "Theta", "Lambda", "Xi", "Pi", "Sigma", "Upsilon", "Phi", "Psi", "Omega"]));
console.log("ORD", named(["infty", "partial", "nabla", "ell", "hbar", "emptyset", "varnothing", "forall", "exists", "angle", "triangle", "circ", "prime", "ldots", "cdots", "dots", "vdots", "ddots", "neg", "%", "$", "&", "#", "_", "{", "}", "lbrace", "rbrace", "|", "Vert", "vert", "backslash", "langle", "rangle", "lfloor", "rfloor", "lceil", "rceil", "checkmark", "degree", "top"]));
console.log("BIN", named(["pm", "mp", "times", "cdot", "div", "ast", "star", "bullet", "cup", "cap", "setminus", "wedge", "land", "vee", "lor", "oplus", "otimes", "odot"]));
console.log("REL", named(["leq", "le", "geq", "ge", "neq", "ne", "approx", "equiv", "sim", "simeq", "cong", "propto", "to", "rightarrow", "leftarrow", "Rightarrow", "Leftarrow", "Leftrightarrow", "leftrightarrow", "longrightarrow", "longleftarrow", "Longrightarrow", "Longleftrightarrow", "iff", "implies", "mapsto", "in", "notin", "ni", "subset", "subseteq", "supset", "supseteq", "perp", "parallel", "mid", "ll", "gg", "leqslant", "geqslant"]));
console.log("PUNCT", "{" + [..."0,;.:()[]/|'+-*=<>!?"].map((c) => `"${c}": ${py(box(c))}`).join(", ") + "}");
const big = ["sum", "prod", "coprod", "bigcup", "bigcap", "int", "oint", "iint", "iiint"];
console.log("BIG", "{" + big.map((n) => `"${n}": (${py(box(BS + n))}, ${py(box(BS + n, true))})`).join(", ") + "}");
const DELIMS = { PAREN: "(", BRACKET: "[", BRACE: "{", BAR: "|", DBAR: "|", ANGLE: "langle", FLOOR: "lfloor" };
for (const [name, d] of Object.entries(DELIMS)) {
  const tex = name === "PAREN" || name === "BRACKET" || name === "BAR" ? d : BS + d;
  const sizes = ["", "big", "Big", "bigg", "Bigg"].map((s) => (s ? BS + s : ""));
  console.log(name, py(sizes.map((s) => box(`${s}${tex}`))));
}
