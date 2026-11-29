// Drawings of the format -> SVG parts (paths), the same geometry as api/app/scenario/shapes.py.
// A part is traced with stroke-dasharray (pathLength = 1); fills appear after the outline.
import { num, type Env } from "@/lib/scenario/expr";
import type { Axes } from "@/lib/scenario/types";

import type { Element } from "./state";

export const CURVE_SAMPLES = 128;
type Pt = [number, number];

export interface Part {
  d: string;
  len: number; // approximate length (shares the tracing time between parts)
  stroke: string | null; // element id whose stroke color applies
  fill: string | null; // element id whose fill color applies
  width: number;
  dash: boolean;
  fillOpacity: number;
  transform?: string;
  clip?: [number, number, number, number];
  thin?: boolean; // grid line
}

const f = (n: number) => (Math.round(n * 100) / 100).toString();
const dist = (a: Pt, b: Pt) => Math.hypot(b[0] - a[0], b[1] - a[1]);

function polyD(pts: Pt[], closed = false): string {
  if (!pts.length) return "";
  return pts.map((p, i) => `${i ? "L" : "M"}${f(p[0])} ${f(p[1])}`).join("") + (closed ? "Z" : "");
}

function polyLen(pts: Pt[], closed = false): number {
  let n = 0;
  for (let i = 1; i < pts.length; i++) n += dist(pts[i - 1], pts[i]);
  if (closed && pts.length > 2) n += dist(pts[pts.length - 1], pts[0]);
  return n;
}

export class AxesMap {
  constructor(public ax: Axes) {}
  map(u: number, v: number): Pt {
    const a = this.ax;
    return [
      a.x + ((u - a.xr[0]) / (a.xr[1] - a.xr[0])) * a.w,
      a.y + a.h - ((v - a.yr[0]) / (a.yr[1] - a.yr[0])) * a.h,
    ];
  }
  contains(u: number, v: number): boolean {
    const a = this.ax;
    return a.xr[0] <= u && u <= a.xr[1] && a.yr[0] <= v && v <= a.yr[1];
  }
}

/** Arrow head at (x2, y2): two strokes back at +-155 degrees (as in Python). */
function head(x1: number, y1: number, x2: number, y2: number, width: number): Pt[] {
  const ang = Math.atan2(y2 - y1, x2 - x1);
  const size = 12 + 2 * width;
  const a = ang + (155 * Math.PI) / 180;
  const b = ang - (155 * Math.PI) / 180;
  return [
    [x2 + size * Math.cos(a), y2 + size * Math.sin(a)],
    [x2, y2],
    [x2 + size * Math.cos(b), y2 + size * Math.sin(b)],
  ];
}

function bracePoints(x1: number, y1: number, x2: number, y2: number): Pt[] {
  const length = Math.hypot(x2 - x1, y2 - y1) || 1;
  const bulge = Math.min(18, 4 + length / 8);
  const nx = (y2 - y1) / length;
  const ny = -(x2 - x1) / length;
  const mx = (x1 + x2) / 2;
  const my = (y1 + y2) / 2;
  return [
    [x1, y1],
    [x1 + (mx - x1) * 0.1 + (nx * bulge) / 2, y1 + (my - y1) * 0.1 + (ny * bulge) / 2],
    [mx + nx * bulge, my + ny * bulge],
    [x2 + (mx - x2) * 0.1 + (nx * bulge) / 2, y2 + (my - y2) * 0.1 + (ny * bulge) / 2],
    [x2, y2],
  ];
}

function ellipseD(cx: number, cy: number, rx: number, ry: number): string {
  return (
    `M${f(cx + rx)} ${f(cy)}A${f(rx)} ${f(ry)} 0 1 1 ${f(cx - rx)} ${f(cy)}` +
    `A${f(rx)} ${f(ry)} 0 1 1 ${f(cx + rx)} ${f(cy)}Z`
  );
}

function ellipseLen(rx: number, ry: number): number {
  const h = (rx - ry) ** 2 / (rx + ry) ** 2;
  return Math.PI * (rx + ry) * (1 + (3 * h) / (10 + Math.sqrt(4 - 3 * h)));
}

export type AxesOf = (id: string) => Axes | undefined;

/** Sample points of a curve's domain [a, b]. A static domain: CURVE_SAMPLES + 1 even points.
 * A bound domain (it grows or shrinks with a variable): a fixed grid tied to the axes, plus
 * both ends, so the part already traced keeps its points and only the end moves. */
export function curveSamples(a: number, b: number, domain: (number | string)[], ax: Axes): number[] {
  if (typeof domain[0] === "number" && typeof domain[1] === "number")
    return Array.from({ length: CURVE_SAMPLES + 1 }, (_, i) => a + ((b - a) * i) / CURVE_SAMPLES);
  const step = Math.max((ax.xr[1] - ax.xr[0]) / CURVE_SAMPLES, (b - a) / 1024);
  const out = [a];
  for (let k = Math.floor(a / step) + 1; k * step < b; k++) out.push(k * step);
  out.push(b);
  return out;
}

/** Parts of a drawing, in tracing order. Throws ExprError if a bound value fails. */
export function shapeParts(el: Element, env: Env, axesOf: AxesOf): Part[] {
  const v = (x: number | string) => num(x, env);
  const base = (len: number, d: string, extra: Partial<Part> = {}): Part => ({
    d,
    len,
    stroke: el.id,
    fill: null,
    width: "width" in el && typeof el.width === "number" ? el.width : 3,
    dash: "dash" in el ? !!el.dash : false,
    fillOpacity: 1,
    ...extra,
  });
  const on = "on" in el && el.on && el.type !== "curve" ? axesOf(el.on) : undefined;
  const toBoard = (u: number, w: number): Pt => (on ? new AxesMap(on).map(u, w) : [u, w]);
  const filled = (d: string, len: number): Part[] => {
    const out = [base(len, d)];
    if ("fill" in el && el.fill) {
      const op = "fill_opacity" in el && el.fill_opacity !== undefined ? el.fill_opacity : 1;
      out.push(base(len, d, { stroke: null, fill: el.id, fillOpacity: op }));
    }
    return out;
  };

  switch (el.type) {
    case "line":
    case "arrow": {
      const a = toBoard(v(el.x1), v(el.y1));
      const b = toBoard(v(el.x2), v(el.y2));
      const out = [base(dist(a, b), polyD([a, b]))];
      if (el.type === "arrow") {
        const w = el.width ?? 3;
        const h1 = head(a[0], a[1], b[0], b[1], w);
        out.push(base(polyLen(h1), polyD(h1)));
        if (el.head === "both") {
          const h2 = head(b[0], b[1], a[0], a[1], w);
          out.push(base(polyLen(h2), polyD(h2)));
        }
      }
      return out;
    }
    case "brace": {
      const p = bracePoints(v(el.x1), v(el.y1), v(el.x2), v(el.y2));
      const d =
        `M${f(p[0][0])} ${f(p[0][1])}Q${f(p[1][0])} ${f(p[1][1])} ${f(p[2][0])} ${f(p[2][1])}` +
        `Q${f(p[3][0])} ${f(p[3][1])} ${f(p[4][0])} ${f(p[4][1])}`;
      return [base(polyLen(p), d)];
    }
    case "rect": {
      const x = v(el.x), y = v(el.y), w = v(el.w), h = v(el.h); // prettier-ignore
      const r = Math.min(el.rx ?? 0, w / 2, h / 2);
      const d = r
        ? `M${f(x + r)} ${f(y)}H${f(x + w - r)}A${f(r)} ${f(r)} 0 0 1 ${f(x + w)} ${f(y + r)}` +
          `V${f(y + h - r)}A${f(r)} ${f(r)} 0 0 1 ${f(x + w - r)} ${f(y + h)}H${f(x + r)}` +
          `A${f(r)} ${f(r)} 0 0 1 ${f(x)} ${f(y + h - r)}V${f(y + r)}A${f(r)} ${f(r)} 0 0 1 ${f(x + r)} ${f(y)}Z`
        : polyD([[x, y], [x + w, y], [x + w, y + h], [x, y + h]], true); // prettier-ignore
      return filled(d, 2 * (w + h));
    }
    case "circle": {
      const r = v(el.r);
      return filled(ellipseD(v(el.cx), v(el.cy), r, r), 2 * Math.PI * r);
    }
    case "ellipse": {
      const rx = v(el.rx), ry = v(el.ry); // prettier-ignore
      return filled(ellipseD(v(el.cx), v(el.cy), rx, ry), ellipseLen(rx, ry));
    }
    case "polygon": {
      const pts = el.points.map(([x, y]) => toBoard(v(x), v(y)));
      const closed = el.closed !== false;
      if (!closed) return [base(polyLen(pts), polyD(pts))];
      return filled(polyD(pts, true), polyLen(pts, true));
    }
    case "point": {
      const [x, y] = toBoard(v(el.x), v(el.y));
      const r = el.r ?? 5;
      return [base(2 * Math.PI * r, ellipseD(x, y, r, r), { stroke: null, fill: el.id, width: 0 })];
    }
    case "path":
      return filled(el.d, 400);
    case "axes": {
      const w = el.width ?? 3;
      const x0 = el.x, y0 = el.y + el.h, x1 = el.x + el.w, y1 = el.y; // prettier-ignore
      const out: Part[] = [];
      out.push(base(el.w, polyD([[x0, y0], [x1, y0]])));
      out.push(base(el.h, polyD([[x0, y0], [x0, y1]])));
      const hx = head(x0, y0, x1, y0, w);
      const hy = head(x0, y0, x0, y1, w);
      out.push(base(polyLen(hx), polyD(hx)), base(polyLen(hy), polyD(hy)));
      return out; // ticks, grid and labels: Board (from the resolved layout)
    }
    case "curve": {
      const ax = axesOf(el.on);
      if (!ax) return [];
      const m = new AxesMap(ax);
      const a = v(el.domain[0]);
      const b = v(el.domain[1]);
      if (!(b > a)) return [];
      const variable = el.var ?? "x";
      const runs: Pt[][] = [[]];
      for (const u of curveSamples(a, b, el.domain, ax)) {
        let p: Pt | null = null;
        try {
          const local = { ...env, [variable]: u };
          const du = el.fn ? u : num(el.px!, local);
          const dv = num(el.fn ?? el.py!, local);
          if (m.contains(du, dv)) p = m.map(du, dv);
        } catch {
          p = null;
        }
        if (p) runs[runs.length - 1].push(p);
        else if (runs[runs.length - 1].length) runs.push([]);
      }
      const kept = runs.filter((r) => r.length > 1);
      return kept.map((r) => base(polyLen(r), polyD(r), { clip: [ax.x, ax.y, ax.w, ax.h] }));
    }
    case "group": {
      const dx = v(el.dx ?? 0), dy = v(el.dy ?? 0), rot = v(el.rotate ?? 0), sc = v(el.scale ?? 1); // prettier-ignore
      const ox = el.ox ?? 0, oy = el.oy ?? 0; // prettier-ignore
      const transform =
        `translate(${f(dx + ox)} ${f(dy + oy)}) rotate(${f(rot)}) scale(${f(sc)}) ` +
        `translate(${f(-ox)} ${f(-oy)})`;
      return el.items.flatMap((child) =>
        shapeParts(child as Element, env, axesOf).map((p) => ({
          ...p,
          len: p.len * Math.abs(sc),
          transform: p.transform ? `${transform} ${p.transform}` : transform,
        })),
      );
    }
    default:
      return [];
  }
}

/** Grid lines of an axes at its ticks (light, drawn with the axes). */
export function gridParts(ax: Axes, xticks: number[], yticks: number[]): Part[] {
  const out: Part[] = [];
  for (const x of xticks)
    out.push({ d: polyD([[x, ax.y], [x, ax.y + ax.h]]), len: ax.h, stroke: ax.id, fill: null, width: 1, dash: false, fillOpacity: 1, thin: true }); // prettier-ignore
  for (const y of yticks)
    out.push({ d: polyD([[ax.x, y], [ax.x + ax.w, y]]), len: ax.w, stroke: ax.id, fill: null, width: 1, dash: false, fillOpacity: 1, thin: true }); // prettier-ignore
  return out;
}

/** Tick marks of an axes (from the resolved layout). */
export function tickParts(ax: Axes, xticks: number[], yticks: number[], tick: number): Part[] {
  const y0 = ax.y + ax.h;
  const w = ax.width ?? 3;
  const out: Part[] = [];
  for (const x of xticks)
    out.push({ d: polyD([[x, y0 - tick], [x, y0 + tick]]), len: 2 * tick, stroke: ax.id, fill: null, width: w, dash: false, fillOpacity: 1 }); // prettier-ignore
  for (const y of yticks)
    out.push({ d: polyD([[ax.x - tick, y], [ax.x + tick, y]]), len: 2 * tick, stroke: ax.id, fill: null, width: w, dash: false, fillOpacity: 1 }); // prettier-ignore
  return out;
}

/** Progress of each part given the element's progress p (outlines first, then fills). */
export function partProgress(parts: Part[], p: number, fade: boolean): number[] {
  if (fade) return parts.map(() => p);
  const strokes = parts.filter((x) => x.stroke && !x.thin);
  const hasFill = parts.some((x) => x.fill);
  const strokeEnd = hasFill && strokes.length ? 0.8 : 1;
  const total = strokes.reduce((n, x) => n + Math.max(x.len, 1), 0) || 1;
  let acc = 0;
  return parts.map((x) => {
    if (x.thin) return Math.min(1, p / strokeEnd);
    if (x.fill && !x.stroke) {
      if (!strokes.length) return p;
      return Math.max(0, (p - strokeEnd) / (1 - strokeEnd));
    }
    const start = (acc / total) * strokeEnd;
    acc += Math.max(x.len, 1);
    const end = (acc / total) * strokeEnd;
    return end > start ? Math.min(1, Math.max(0, (p - start) / (end - start))) : p >= end ? 1 : 0;
  });
}

export type Bounds = [number, number, number, number]; // x0, y0, x1, y1

function ptsBounds(pts: Pt[]): Bounds | null {
  if (!pts.length) return null;
  const xs = pts.map((p) => p[0]);
  const ys = pts.map((p) => p[1]);
  return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
}

/** Box of a drawing's geometry (without the stroke width), to follow it when it moves: a
 * text placed near it moves by as much as this box moves. Null if it has no geometry. */
export function inkBounds(el: Element, env: Env, axesOf: AxesOf): Bounds | null {
  const v = (x: number | string) => num(x, env);
  const on = "on" in el && el.on && el.type !== "curve" ? axesOf(el.on) : undefined;
  const toBoard = (u: number, w: number): Pt => (on ? new AxesMap(on).map(u, w) : [u, w]);
  switch (el.type) {
    case "line":
    case "arrow":
    case "brace":
      return ptsBounds([toBoard(v(el.x1), v(el.y1)), toBoard(v(el.x2), v(el.y2))]);
    case "rect": {
      const x = v(el.x), y = v(el.y); // prettier-ignore
      return [x, y, x + v(el.w), y + v(el.h)];
    }
    case "circle": {
      const r = v(el.r);
      return [v(el.cx) - r, v(el.cy) - r, v(el.cx) + r, v(el.cy) + r];
    }
    case "ellipse":
      return [v(el.cx) - v(el.rx), v(el.cy) - v(el.ry), v(el.cx) + v(el.rx), v(el.cy) + v(el.ry)];
    case "polygon":
      return ptsBounds(el.points.map(([x, y]) => toBoard(v(x), v(y))));
    case "point": {
      const [x, y] = toBoard(v(el.x), v(el.y));
      const r = el.r ?? 5;
      return [x - r, y - r, x + r, y + r];
    }
    case "axes":
      return [el.x, el.y, el.x + el.w, el.y + el.h];
    case "curve": {
      const parts = shapeParts(el, env, axesOf);
      const pts: Pt[] = [];
      for (const p of parts)
        for (const m of p.d.matchAll(/[ML](-?[\d.]+) (-?[\d.]+)/g)) pts.push([Number(m[1]), Number(m[2])]);
      return ptsBounds(pts);
    }
    case "group": {
      const dx = v(el.dx ?? 0), dy = v(el.dy ?? 0), sc = v(el.scale ?? 1); // prettier-ignore
      const rot = (v(el.rotate ?? 0) * Math.PI) / 180;
      const ox = el.ox ?? 0, oy = el.oy ?? 0; // prettier-ignore
      const tf = ([x, y]: Pt): Pt => {
        const u = (x - ox) * sc;
        const w = (y - oy) * sc;
        return [u * Math.cos(rot) - w * Math.sin(rot) + ox + dx, u * Math.sin(rot) + w * Math.cos(rot) + oy + dy];
      };
      const pts: Pt[] = [];
      for (const child of el.items) {
        const b = inkBounds(child as Element, env, axesOf);
        if (b) pts.push(tf([b[0], b[1]]), tf([b[2], b[1]]), tf([b[0], b[3]]), tf([b[2], b[3]]));
      }
      return ptsBounds(pts);
    }
    default:
      return null; // path: no bound geometry to follow
  }
}

/** Point of a box that a text placed on `side` of it keeps its distance to. */
export function sidePoint(b: Bounds, side: string): Pt {
  const cx = (b[0] + b[2]) / 2;
  const cy = (b[1] + b[3]) / 2;
  if (side === "above") return [cx, b[1]];
  if (side === "below") return [cx, b[3]];
  if (side === "left") return [b[0], cy];
  return [b[2], cy];
}
