// Browser check of the real boxes (docs/LECTEUR.md): once a text, a formula, a list or an
// "À toi" box is fully written, its rendered box (getBBox) must stay inside the box planned
// by the validator. A small overflow (8 px at most) is fixed by shifting the element inside
// its planned box; a larger one is reported, with any overlap it causes with another text.
import type { Scenario } from "@/lib/scenario/types";

import type { Box, Layout } from "./prepared";
import type { BoardState } from "./state";

export const MAX_SHIFT = 8; // largest automatic shift, in virtual pixels
const TOL = 0.5;

export interface BoxIssue {
  id: string;
  kind: "shifted" | "overflow" | "overlap";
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
    const r0 = { x: bb.x - s[0], y: bb.y - s[1], w: bb.width, h: bb.height }; // unshifted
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
      measured.push({ id: e.id, r: { x: r0.x + fit[0], y: r0.y + fit[1], w: r0.w, h: r0.h } });
      continue;
    }
    const r = { x: bb.x, y: bb.y, w: bb.width, h: bb.height };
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
  for (const a of measured) {
    if (!flagged.has(a.id)) continue;
    for (const b of measured) {
      if (a.id === b.id || ok.has(`${a.id}|${b.id}`)) continue;
      if (intersects(a.r, b.r)) issues.push({ id: a.id, kind: "overlap", by: 0, msg: `touche « ${b.id} »` });
    }
  }
  return { issues, checked: measured.map((m) => m.id) };
}
