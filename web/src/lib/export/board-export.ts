// B1 (DECISIONS 11/12 03 h 10): « Télécharger » the board, made in the browser from the SVG of the
// board (no server, no call): a PNG of the whole board, or a PDF (one A4 landscape page per zone,
// or a single tall page). The formulas are MathJax paths, the images are inlined, the fonts of
// the board are embedded (@font-face in data: URLs) before the SVG is drawn on a canvas.

export type ExportFormat = "png" | "pdf-zones" | "pdf-une";

export const EXPORT_FORMATS: { key: ExportFormat; label: string; hint: string }[] = [
  { key: "png", label: "Image (PNG)", hint: "le tableau entier" },
  { key: "pdf-zones", label: "PDF, pages A4", hint: "une page à l'italienne par zone" },
  { key: "pdf-une", label: "PDF, une seule page", hint: "le tableau entier sur une grande page" },
];

const NAME_MAX = 80;
export const FALLBACK_NAME = "Tableau Griboard";

/** The file's name from the lesson's title: letters, digits, spaces and « - » only (accents
 * dropped: « Équation » → « Equation »), at most 80 characters; a fallback when nothing is left. */
export function exportFileName(title: string, format: ExportFormat): string {
  const base = (title || "")
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/[’'_/\\.:]/g, " ")
    .replace(/[^A-Za-z0-9 -]/g, "")
    .replace(/\s+/g, " ")
    .replace(/-{2,}/g, "-")
    .trim()
    .slice(0, NAME_MAX)
    .trim()
    .replace(/^-+|-+$/g, "")
    .trim();
  return `${base || FALLBACK_NAME}.${format === "png" ? "png" : "pdf"}`;
}

/** A4 landscape, in points. */
export const A4_W = 841.89;
export const A4_H = 595.28;
const PAGE_MARGIN = 24;
/** The tallest page a PDF reader takes (points). */
export const PDF_MAX = 14400;

/** The zones of a notebook `width` × `height` (board units) cut into A4 landscape pages: each
 * cut goes between two blocks when a gap lies below the top 30 % of the page (never through a
 * block when it can), else at the page's full height. `blocks`: [top, bottom] of each block. */
export function pageCuts(width: number, height: number, blocks: readonly [number, number][]): [number, number][] {
  const pageH = Math.round((width * A4_H) / A4_W);
  const out: [number, number][] = [];
  let top = 0;
  while (height - top > 1) {
    let end = Math.min(height, top + pageH);
    if (end < height) {
      // the lowest gap between blocks below the top 30 % of the page
      const inside = (y: number) => blocks.some(([a, b]) => a < y && y < b);
      const floor = top + pageH * 0.3;
      const candidates = blocks.map(([, b]) => b + 8).filter((y) => y > floor && y <= end && !inside(y));
      if (!inside(end) || candidates.length === 0) {
        // keep the full page when the cut is clear, or when no gap exists (a block taller than a page)
      } else {
        end = Math.max(...candidates);
      }
    }
    out.push([top, end]);
    top = end;
  }
  return out.length ? out : [[0, Math.max(1, height)]];
}

/** The board's font files (`web/src/lib/board/fonts.css`): family → faces. */
export const FONT_FACES: Record<string, { url: string; descriptors: string }[]> = {
  "Griboard Shadows": [
    { url: "/fonts/ShadowsIntoLightTwo-Regular.ttf", descriptors: "" },
    { url: "/fonts/Handlee-Regular.ttf", descriptors: "unicode-range: U+0030-0039; size-adjust: 90%;" },
  ],
  "Griboard Kalam": [
    { url: "/fonts/Kalam-Regular.ttf", descriptors: "" },
    { url: "/fonts/PatrickHand-Digits.ttf", descriptors: "unicode-range: U+0030-0039;" },
  ],
  "Griboard Caveat": [{ url: "/fonts/Caveat-Variable.ttf", descriptors: "font-weight: 400 700;" }],
  "Griboard Lexend": [{ url: "/fonts/Lexend-Variable.ttf", descriptors: "font-weight: 100 900;" }],
};

/** The board families the SVG text uses (only those are embedded). */
export function usedFamilies(markup: string): string[] {
  return Object.keys(FONT_FACES).filter((f) => markup.includes(f));
}

/** The @font-face rules, the files given as data: URLs. */
export function fontFaceCss(families: string[], dataUrls: Record<string, string>): string {
  return families
    .flatMap((f) => FONT_FACES[f].filter((face) => dataUrls[face.url]).map((face) =>
      `@font-face { font-family: "${f}"; src: url("${dataUrls[face.url]}") format("truetype"); ${face.descriptors} }`))
    .join("\n");
}

// --- the PDF (written by hand: JPEG pages, no library) ------------------------------------------

export interface PdfImage {
  jpeg: Uint8Array;
  w: number; // pixels
  h: number;
}

/** Page size (points) and where the image goes on it. */
export function pdfPlacement(img: { w: number; h: number }, single: boolean): { pw: number; ph: number; x: number; y: number; dw: number; dh: number } {
  if (single) {
    let pw = A4_W;
    let ph = (A4_W * img.h) / img.w;
    if (ph > PDF_MAX) {
      pw = (pw * PDF_MAX) / ph;
      ph = PDF_MAX;
    }
    return { pw, ph, x: 0, y: 0, dw: pw, dh: ph };
  }
  const k = Math.min((A4_W - 2 * PAGE_MARGIN) / img.w, (A4_H - 2 * PAGE_MARGIN) / img.h);
  const dw = img.w * k;
  const dh = img.h * k;
  // centred across, against the top (a short last page is not floating in the middle)
  return { pw: A4_W, ph: A4_H, x: (A4_W - dw) / 2, y: A4_H - PAGE_MARGIN - dh, dw, dh };
}

const n2 = (v: number) => (Math.round(v * 100) / 100).toString();

/** A PDF of one page per image (JPEG, DCTDecode). `single`: the page takes the image's shape. */
export function buildPdf(images: PdfImage[], single: boolean, title = ""): Uint8Array {
  const enc = new TextEncoder();
  const parts: Uint8Array[] = [];
  const offsets: number[] = [];
  let length = 0;
  const push = (b: Uint8Array) => {
    parts.push(b);
    length += b.length;
  };
  const text = (s: string) => push(enc.encode(s));
  // objects: 1 catalog, 2 pages, 3 info, then 3 per page (page, content, image)
  const pageIds = images.map((_, i) => 4 + 3 * i);
  const begin = (id: number) => {
    offsets[id] = length;
    text(`${id} 0 obj\n`);
  };
  text("%PDF-1.4\n%\xE2\xE3\xCF\xD3\n");
  begin(1);
  text("<< /Type /Catalog /Pages 2 0 R >>\nendobj\n");
  begin(2);
  text(`<< /Type /Pages /Kids [${pageIds.map((id) => `${id} 0 R`).join(" ")}] /Count ${images.length} >>\nendobj\n`);
  begin(3);
  const safeTitle = title.replace(/[^\x20-\x7E]/g, "").replace(/[()\\]/g, "");
  text(`<< /Title (${safeTitle}) /Producer (Griboard) >>\nendobj\n`);
  images.forEach((img, i) => {
    const id = pageIds[i];
    const p = pdfPlacement(img, single);
    const draw = `q ${n2(p.dw)} 0 0 ${n2(p.dh)} ${n2(p.x)} ${n2(p.y)} cm /Im0 Do Q`;
    begin(id);
    text(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${n2(p.pw)} ${n2(p.ph)}] /Resources << /XObject << /Im0 ${id + 2} 0 R >> >> /Contents ${id + 1} 0 R >>\nendobj\n`);
    begin(id + 1);
    text(`<< /Length ${draw.length} >>\nstream\n${draw}\nendstream\nendobj\n`);
    begin(id + 2);
    text(`<< /Type /XObject /Subtype /Image /Width ${img.w} /Height ${img.h} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${img.jpeg.length} >>\nstream\n`);
    push(img.jpeg);
    text("\nendstream\nendobj\n");
  });
  const xref = length;
  const count = 4 + 3 * images.length;
  let table = `xref\n0 ${count}\n0000000000 65535 f \n`;
  for (let id = 1; id < count; id++) table += `${String(offsets[id]).padStart(10, "0")} 00000 n \n`;
  text(table);
  text(`trailer\n<< /Size ${count} /Root 1 0 R /Info 3 0 R >>\nstartxref\n${xref}\n%%EOF\n`);
  const out = new Uint8Array(length);
  let at = 0;
  for (const b of parts) {
    out.set(b, at);
    at += b.length;
  }
  return out;
}

/** The scale of the drawing: as sharp as the canvas limits allow (a long notebook is drawn
 * smaller: at most 16 000 px tall and 120 Mpx). */
export function exportScale(w: number, h: number, wanted = 1.5): number {
  return Math.max(0.2, Math.min(wanted, 16000 / h, Math.sqrt(1.2e8 / (w * h))));
}

// --- in the browser ----------------------------------------------------------------------------

/** Elements of the screen that are not the board: the pen, the hover bar, the pointed frames,
 * the sentence under the board, the animation of the eraser. */
const SCREEN_ONLY = "[data-pen], foreignObject, [data-block-bar], .pointed, [data-say], .eraser-veil, .eraser-brush";

async function dataUrl(url: string): Promise<string> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${url}: ${res.status}`);
  const blob = await res.blob();
  return await new Promise<string>((ok, ko) => {
    const r = new FileReader();
    r.onload = () => ok(String(r.result));
    r.onerror = () => ko(r.error);
    r.readAsDataURL(blob);
  });
}

/** The vertical extent [top, bottom] of each written element (viewBox units): where the pages
 * of the PDF may not be cut. Measured on the board drawn (a figure that moved is where it is). */
function writtenBoxes(svg: SVGSVGElement): [number, number][] {
  const ctm = svg.getScreenCTM?.();
  if (!ctm) return [];
  const inv = ctm.inverse();
  const out: [number, number][] = [];
  for (const el of Array.from(svg.querySelectorAll("[data-el]"))) {
    if (el.parentElement?.closest("[data-el]")) continue; // inside a figure: the figure counts
    const r = el.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) continue;
    const a = new DOMPoint(r.left, r.top).matrixTransform(inv).y;
    const b = new DOMPoint(r.left, r.bottom).matrixTransform(inv).y;
    if (Number.isFinite(a) && Number.isFinite(b)) out.push([a, b]);
  }
  return out;
}

/** The height of the file: under the last element (a margin), never taller than the board,
 * never shorter than a screen of it (900). */
export function trimmedHeight(full: number, bottom: number | null): number {
  if (bottom === null) return full;
  return Math.round(Math.min(full, Math.max(900, bottom + 80)));
}

const fontCache = new Map<string, Promise<string>>();

/** The SVG of the board ready to be drawn alone: screen-only parts removed, images inlined,
 * fonts embedded, the size of its viewBox. */
export async function standaloneSvg(svg: SVGSVGElement): Promise<{ markup: string; w: number; h: number; boxes: [number, number][] }> {
  const vb = (svg.getAttribute("viewBox") ?? "0 0 1600 900").split(/[\s,]+/).map(Number);
  const w = vb[2] || 1600;
  const boxes = writtenBoxes(svg).map(([a, b]): [number, number] => [a - (vb[1] || 0), b - (vb[1] || 0)]);
  // the notebook keeps room for what is not written yet: the file stops under the last element
  const h = trimmedHeight(vb[3] || 900, boxes.length ? Math.max(...boxes.map(([, b]) => b)) : null);
  const copy = svg.cloneNode(true) as SVGSVGElement;
  copy.querySelectorAll(SCREEN_ONLY).forEach((el) => el.remove());
  copy.setAttribute("viewBox", `${vb[0] || 0} ${vb[1] || 0} ${w} ${h}`);
  copy.setAttribute("xmlns", "http://www.w3.org/2000/svg");
  copy.setAttribute("xmlns:xlink", "http://www.w3.org/1999/xlink");
  copy.setAttribute("width", String(w));
  copy.setAttribute("height", String(h));
  copy.removeAttribute("style");
  copy.removeAttribute("class");
  for (const img of Array.from(copy.querySelectorAll("image"))) {
    const href = img.getAttribute("href") ?? img.getAttribute("xlink:href") ?? "";
    if (!href || href.startsWith("data:")) continue;
    try {
      img.setAttribute("href", await dataUrl(href));
    } catch {
      img.remove(); // an image out of reach would taint the canvas
    }
  }
  const raw = new XMLSerializer().serializeToString(copy);
  const families = usedFamilies(raw);
  const urls: Record<string, string> = {};
  for (const f of families) {
    for (const face of FONT_FACES[f]) {
      if (!fontCache.has(face.url)) fontCache.set(face.url, dataUrl(face.url).catch(() => ""));
      urls[face.url] = await fontCache.get(face.url)!;
    }
  }
  const css = fontFaceCss(families, urls);
  const style = css ? `<style>${css}</style>` : "";
  const markup = raw.replace(/^(<svg[^>]*>)/, `$1${style}`);
  return { markup, w, h, boxes };
}

/** The SVG drawn on a canvas (paper colour under it: a JPEG has no transparency). */
export async function rasterize(markup: string, w: number, h: number, scale: number, paper: string): Promise<HTMLCanvasElement> {
  const url = URL.createObjectURL(new Blob([markup], { type: "image/svg+xml;charset=utf-8" }));
  try {
    const img = new Image();
    img.decoding = "async";
    await new Promise<void>((ok, ko) => {
      img.onload = () => ok();
      img.onerror = () => ko(new Error("svg"));
      img.src = url;
    });
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(w * scale));
    canvas.height = Math.max(1, Math.round(h * scale));
    const ctx = canvas.getContext("2d");
    if (!ctx) throw new Error("canvas");
    ctx.fillStyle = paper;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
    return canvas;
  } finally {
    URL.revokeObjectURL(url);
  }
}

function toBlob(canvas: HTMLCanvasElement, type: string, quality?: number): Promise<Blob> {
  return new Promise((ok, ko) => canvas.toBlob((b) => (b ? ok(b) : ko(new Error("blob"))), type, quality));
}

async function jpegOf(canvas: HTMLCanvasElement): Promise<PdfImage> {
  const blob = await toBlob(canvas, "image/jpeg", 0.9);
  return { jpeg: new Uint8Array(await blob.arrayBuffer()), w: canvas.width, h: canvas.height };
}

const pause = () => new Promise<void>((ok) => setTimeout(ok, 0)); // the progress bar is drawn

/** The file of the board: `svg` the board drawn whole (no camera); `blocks` the [top, bottom]
 * of its blocks (where the pages may be cut). `onProgress`: 0 → 1. */
export async function exportBoard(
  svg: SVGSVGElement,
  opts: { format: ExportFormat; title: string; paper: string; blocks?: readonly [number, number][]; onProgress?: (p: number) => void },
): Promise<{ blob: Blob; name: string }> {
  const progress = opts.onProgress ?? (() => {});
  progress(0.15);
  const { markup, w, h, boxes } = await standaloneSvg(svg);
  progress(0.35);
  await pause();
  const scale = exportScale(w, h);
  const canvas = await rasterize(markup, w, h, scale, opts.paper);
  progress(0.6);
  await pause();
  const name = exportFileName(opts.title, opts.format);
  if (opts.format === "png") {
    const blob = await toBlob(canvas, "image/png");
    progress(1);
    return { blob, name };
  }
  const pages: PdfImage[] = [];
  if (opts.format === "pdf-une") {
    pages.push(await jpegOf(canvas));
  } else {
    const cuts = pageCuts(w, h, boxes.length ? boxes : (opts.blocks ?? []));
    for (const [i, [top, bottom]] of cuts.entries()) {
      const page = document.createElement("canvas");
      page.width = canvas.width;
      page.height = Math.max(1, Math.round((bottom - top) * scale));
      const ctx = page.getContext("2d")!;
      ctx.drawImage(canvas, 0, Math.round(top * scale), canvas.width, page.height, 0, 0, page.width, page.height);
      pages.push(await jpegOf(page));
      progress(0.6 + (0.35 * (i + 1)) / cuts.length);
      await pause();
    }
  }
  const pdf = buildPdf(pages, opts.format === "pdf-une", exportFileName(opts.title, "pdf-une").slice(0, -4));
  progress(1);
  return { blob: new Blob([pdf as BlobPart], { type: "application/pdf" }), name };
}

/** Hands the file to the browser (a download, never a new tab). */
export function saveFile(blob: Blob, name: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.rel = "noopener";
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30_000);
}
