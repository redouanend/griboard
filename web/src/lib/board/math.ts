// MathJax 3 (npm package, no network), SVG output, packages base + ams: the same setup as the
// calibration script (scripts/measure-math.mjs). Formulas come from the validated scenario
// (LaTeX white list checked by the API); the SVG is produced by MathJax, not by the model.
import "./mathjax-version";
import { mathjax } from "mathjax-full/js/mathjax.js";
import { TeX } from "mathjax-full/js/input/tex.js";
import { SVG } from "mathjax-full/js/output/svg.js";
import { liteAdaptor } from "mathjax-full/js/adaptors/liteAdaptor.js";
import { RegisterHTMLHandler } from "mathjax-full/js/handlers/html.js";
import "mathjax-full/js/input/tex/base/BaseConfiguration.js";
import "mathjax-full/js/input/tex/ams/AmsConfiguration.js";

export interface MathSvg {
  inner: string; // content of the <svg> (paths, in thousandths of an em)
  viewBox: string;
  w: number; // em
  h: number; // em
  ascent: number; // em above the baseline
  error: boolean;
}

type Doc = ReturnType<typeof mathjax.document>;
let doc: Doc | null = null;
let adaptor: ReturnType<typeof liteAdaptor> | null = null;
const cache = new Map<string, MathSvg>();

function setup(): Doc {
  if (!doc) {
    adaptor = liteAdaptor();
    RegisterHTMLHandler(adaptor);
    doc = mathjax.document("", {
      InputJax: new TeX({ packages: ["base", "ams"] }),
      OutputJax: new SVG({ fontCache: "none" }),
    });
  }
  return doc;
}

export function texToSvg(tex: string, display: boolean): MathSvg {
  const key = `${display ? "D" : "I"}${tex}`;
  const hit = cache.get(key);
  if (hit) return hit;
  const d = setup();
  const node = d.convert(tex, { display, em: 16, ex: 8, containerWidth: 1600 });
  const a = adaptor!;
  const svg = a.firstChild(node) as Parameters<typeof a.getAttribute>[0];
  const viewBox = a.getAttribute(svg, "viewBox") ?? "0 0 0 0";
  const [, minY, w, h] = viewBox.split(/\s+/).map(Number);
  const html = a.outerHTML(node);
  const out: MathSvg = {
    inner: a.innerHTML(svg),
    viewBox,
    w: w / 1000,
    h: h / 1000,
    ascent: -minY / 1000,
    error: html.includes("data-mjx-error") || html.includes("merror"),
  };
  if (cache.size > 4000) cache.clear(); // live values in formulas: one entry per value shown
  cache.set(key, out);
  return out;
}

/** Convert formulas ahead of time, a few per idle period, so that the first frame showing one
 * does not wait for MathJax (S05: no stall during a motion). */
export function prewarm(items: { tex: string; display: boolean }[]): () => void {
  const todo = items.filter((x) => !cache.has(`${x.display ? "D" : "I"}${x.tex}`));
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
        texToSvg(x.tex, x.display);
      } catch {
        /* shown as an error when drawn */
      }
    }
    if (todo.length) handle = idle(step);
  };
  handle = idle(step);
  return () => cancel(handle);
}
