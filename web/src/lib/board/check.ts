// Browser check of the real boxes (docs/LECTEUR.md): once a text, a formula, a list or an
// "À toi" box is fully written, its rendered box (getBBox) must stay inside the box planned
// by the validator. A small overflow (8 px at most) is fixed by shifting the element inside
// its planned box; a larger one is reported, with any overlap it causes with another text.
// A text placed near a moving element follows it: its planned box moves as much (`moves`).
// During a motion (`motion`: a probe instant, start / middle / end of it), any overlap
// between a text that moved and another text, not declared, is reported too (S05).
import type { Scenario } from "@/lib/scenario/types";

import type { Box, Layout } from "./prepared";
import type { BoardState } from "./state";

export const MAX_SHIFT = 8; // largest automatic shift, in virtual pixels
const TOL = 0.5;

export interface BoxIssue {
  id: string;
  kind: "shifted" | "overflow" | "overlap" | "mark";
  msg: string;
  by: number; // px (largest overflow or shift)
}

type R = { x: number; y: number; w: number; h: number };

/** Shift that brings `r` inside `plan`, or null if it is larger than the plan. */
export function fitShift(r: R, plan: Box): [number, number] | null {
  const [px, py, pw, ph] = plan;
  if (r.w > pw + TOL || r.h > ph + TOL) return null;
  const dx = r.x < px - TOL ? px - r.x : r.x + r.w > px + pw + TOL ? px + pw - (r.x + r.w) : 0;
  const dy = r.y < py - TOL ? py - r.y : r.y + r.h > py + ph + TOL ? py + ph - (r.y + r.h) : 0;
  return [dx, dy];
}

/** Largest distance by which `r` goes out of `plan`. */
export function overflowBy(r: R, plan: Box): number {
  const [px, py, pw, ph] = plan;
  return Math.max(0, px - r.x, r.x + r.w - (px + pw), py - r.y, r.y + r.h - (py + ph));
}

const intersects = (a: R, b: R) =>
  a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

function declared(scenario: Scenario): Set<string> {
  const out = new Set<string>();
  for (const s of scenario.steps)
    for (const o of s.overlaps ?? []) {
      const [a, b] = o.ids;
      out.add(`${a}|${b}`);
      out.add(`${b}|${a}`);
    }
  return out;
}

export function checkBoxes(
  svg: SVGSVGElement,
  state: BoardState,
  layout: Layout,
  scenario: Scenario,
  shifts: Record<string, [number, number]>,
  onShift?: (id: string, d: [number, number]) => void,
  moves: Record<string, [number, number]> = {},
  motion = false,
): { issues: BoxIssue[]; checked: string[] } {
  const issues: BoxIssue[] = [];
  const measured: { id: string; r: R }[] = [];
  for (const e of state.els) {
    const lay = layout.els[e.id];
    if (!lay || !("box" in lay) || e.draw < 1 || e.erase > 0) continue;
    const node = svg.querySelector<SVGGraphicsElement>(`[data-content="${CSS.escape(e.id)}"]`);
    if (!node) continue;
    const bb = node.getBBox();
    const s = shifts[e.id] ?? [0, 0];
    const mv = moves[e.id] ?? [0, 0];
    // getBBox is local: unshifted, where the anchor was when the box was planned (the move
    // is a translation of a parent group)
    const r0 = { x: bb.x - s[0], y: bb.y - s[1], w: bb.width, h: bb.height };
    const fit = fitShift(r0, lay.box);
    const over = overflowBy(r0, lay.box);
    if (fit && Math.abs(fit[0]) <= MAX_SHIFT && Math.abs(fit[1]) <= MAX_SHIFT) {
      // one shift per element (measured unshifted): never re-applied, so no feedback loop
      const moved = Math.abs(fit[0] - s[0]) > TOL || Math.abs(fit[1] - s[1]) > TOL;
      if (moved && !(e.id in shifts)) onShift?.(e.id, fit);
      if (fit[0] || fit[1])
        issues.push({
          id: e.id,
          kind: "shifted",
          by: Math.max(Math.abs(fit[0]), Math.abs(fit[1])),
          msg: `décalé de (${fit[0].toFixed(1)}, ${fit[1].toFixed(1)}) px pour rester dans sa boîte`,
        });
      measured.push({ id: e.id, r: { x: r0.x + fit[0] + mv[0], y: r0.y + fit[1] + mv[1], w: r0.w, h: r0.h } });
      continue;
    }
    const r = { x: bb.x + mv[0], y: bb.y + mv[1], w: bb.width, h: bb.height };
    measured.push({ id: e.id, r });
    issues.push({
      id: e.id,
      kind: "overflow",
      by: over,
      msg: `dépasse sa boîte prévue de ${over.toFixed(1)} px (réel ${r.w.toFixed(0)} × ${r.h.toFixed(0)}, prévu ${lay.box[2].toFixed(0)} × ${lay.box[3].toFixed(0)})`,
    });
  }
  const ok = declared(scenario);
  const flagged = new Set(issues.filter((i) => i.kind === "overflow").map((i) => i.id));
  if (motion)
    for (const [id, m] of Object.entries(moves)) if (m[0] || m[1]) flagged.add(id);
  const seen = new Set<string>();
  for (const a of measured) {
    if (!flagged.has(a.id)) continue;
    for (const b of measured) {
      if (a.id === b.id || ok.has(`${a.id}|${b.id}`) || seen.has(`${b.id}|${a.id}`)) continue;
      if (intersects(a.r, b.r)) {
        seen.add(`${a.id}|${b.id}`);
        issues.push({ id: a.id, kind: "overlap", by: 0, msg: `touche « ${b.id} »${motion ? " pendant un mouvement" : ""}` });
      }
    }
  }
  issues.push(...checkMarks(svg));
  return { issues, checked: measured.map((m) => m.id) };
}

type P = [number, number];

/** Point in a polygon (even-odd rule). */
export function inside(pt: P, poly: P[]): boolean {
  let hit = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i];
    const [xj, yj] = poly[j];
    if (yi > pt[1] !== yj > pt[1] && pt[0] < ((xj - xi) * (pt[1] - yi)) / (yj - yi) + xi) hit = !hit;
  }
  return hit;
}

/** Corners of a box that a closed loop does not contain. */
export function cornersOutside(box: Box, poly: P[]): P[] {
  const [x, y, w, h] = box;
  const corners: P[] = [[x, y], [x + w, y], [x, y + h], [x + w, y + h]];
  return corners.filter((c) => !inside(c, poly));
}

/** S13f: a finished loop (circle mark) contains its element entirely: the boxes it was drawn
 * round, and the rendered box of a whole formula (`data-content`), in screen coordinates. */
export function checkMarks(svg: SVGSVGElement): BoxIssue[] {
  const issues: BoxIssue[] = [];
  for (const g of svg.querySelectorAll<SVGGElement>('[data-mark="circle"][data-mark-done]')) {
    const ctm = g.getScreenCTM();
    if (!ctm) continue;
    const id = g.dataset.markOf ?? "";
    const poly: P[] = [];
    for (const path of g.querySelectorAll<SVGPathElement>("path")) {
      const m = path.getScreenCTM() ?? ctm;
      const len = path.getTotalLength();
      // one turn of the loop (it goes a little past its start)
      for (let i = 0; i <= 64; i++) {
        const q = path.getPointAtLength((len * 0.97 * i) / 64);
        poly.push([m.a * q.x + m.c * q.y + m.e, m.b * q.x + m.d * q.y + m.f]);
      }
      const boxes: Box[] = [];
      try {
        boxes.push(...(JSON.parse(g.dataset.markBoxes ?? "[]") as Box[]).map(([x, y, w, h]): Box => {
          const p0 = [ctm.a * x + ctm.c * y + ctm.e, ctm.b * x + ctm.d * y + ctm.f];
          const p1 = [ctm.a * (x + w) + ctm.c * (y + h) + ctm.e, ctm.b * (x + w) + ctm.d * (y + h) + ctm.f];
          return [p0[0], p0[1], p1[0] - p0[0], p1[1] - p0[1]];
        }));
      } catch {
        /* no boxes: only the rendered element */
      }
      const paths = g.querySelectorAll("path").length;
      const node = svg.querySelector<SVGGraphicsElement>(`[data-content="${CSS.escape(id)}"]`);
      if (paths === 1 && boxes.length === 1 && node?.closest("[data-kind=math]")) {
        const r = node.getBoundingClientRect();
        boxes.push([r.x, r.y, r.width, r.height]);
      }
      const out = boxes.flatMap((b) => cornersOutside(b, poly));
      if (out.length) {
        issues.push({ id, kind: "mark", by: out.length, msg: `l'entourage de « ${id} » coupe ${out.length} coin(s) de sa boîte` });
      }
      break; // one loop per path: checked one at a time below
    }
  }
  return issues;
}
