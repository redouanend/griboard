"use client";
// Camera of a lesson in "cahier" layout (S08e): the notebook grows downwards, the camera follows
// the view the API gives for each beat (layout.cahier.camera), with a soft move; the student may
// move the notebook like a map (S08j: drag, wheel, pinch, keys, zoom) and come back to the live
// view ("Suivez-moi").
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";

import { keepText, stepTexts } from "./cadrage";
import type { Box, Cahier, FigureLayout, Layout } from "./prepared";
import { ACTIVE, type Segment } from "./timing";

export const VIEW_W = 1600;
export const VIEW_H = 900;
const MIN_MOVE = 0.6; // seconds, shortest camera move
const MAX_MOVE = 1.2; // longest one (a long way back up)
export const LEAD = 0.6; // s at 1x: the move to the next beat (and its figures' glide) comes first
export const STEP_BACK = 1.5; // s at 1x: the step back over a section at its end
export const GLIDE_S = 0.6; // duration of a figure's glide (seconds)
export const LOOK_LEAD = 1.5; // s at 1x: a far figure is shown first at the end of the beat before (S08f2)
const PX_PER_S = 1400; // move speed between the two (virtual px per second)
const BAND = 450; // drawn region steps (virtual px): the rendered range changes rarely

// S13m: the annex boards of old layouts: a page of its own far below the notebook (ANNEX_Y0):
// the camera jumped there, stayed inside the page, and came back where it was.
export const ANNEX_Y0 = 100_000;
// A2 (« tableau sans fin »): an answer is written on the lesson's board, in a zone right of
// the notebook (from ANNEX_X0, as api/app/scenario/layout.py): the camera glides there (ZONE_GLIDE)
// and back; the student moves and zooms over the whole board.
export const ANNEX_X0 = VIEW_W + 160;
export const ZONE_GLIDE = 0.6; // s: the glide to an answer zone and back

/** S13m: a view on an annex page of an old layout (far below the notebook). */
export const onOldPage = (v: Box): boolean => v[1] + v[3] / 2 >= ANNEX_Y0 / 2;
/** A2: a view on an answer zone (right of the notebook). */
export const inZone = (v: Box): boolean => v[0] + v[2] / 2 >= ANNEX_X0;
/** A view on an answer (a zone, or an annex page of an old layout), not on the notebook. */
export const inAnnex = (v: Box): boolean => onOldPage(v) || inZone(v);

/** A2: the board's width: the notebook and its answer zones. */
export function boardWidth(pages: readonly Box[]): number {
  return Math.max(VIEW_W, ...pages.filter((p) => !onOldPage(p)).map((p) => p[0] + p[2]));
}
/** A2: the board's height: the notebook and its answer zones (old pages apart). */
export function boardHeight(height: number, pages: readonly Box[]): number {
  return Math.max(height, ...pages.filter((p) => !onOldPage(p)).map((p) => p[1] + p[3]));
}

/** The annex page (its box) of an old layout a view is on, if any: the last one starting
 * above its middle. A2: an answer zone is on the board itself (none). */
export function pageOf(v: Box, allPages: readonly Box[]): Box | null {
  if (!onOldPage(v)) return null;
  const pages = allPages.filter(onOldPage);
  const mid = v[1] + v[3] / 2;
  const above = pages.filter((p) => p[1] - VIEW_H <= mid);
  if (above.length) return above.reduce((a, b) => (b[1] > a[1] ? b : a)); // the last one above
  return pages.length ? pages.reduce((a, b) => (b[1] < a[1] ? b : a)) : null; // pulled above the first
}

/** Label of a segment in the API's camera list. */
export function beatLabel(seg: Pick<Segment, "kind" | "index">): string {
  if (seg.kind === "transition") return "transition"; // S11f: no view of its own from the API
  return seg.kind === "ask" ? "question" : seg.kind === "solution" ? `solution[${seg.index}]` : `beats[${seg.index}]`;
}

/** Index of each beat label ("step|beat") in the lesson. */
function segIndex(lesson: Segment[]): Map<string, number> {
  return new Map(lesson.map((seg, i) => [`${seg.stepId}|${beatLabel(seg)}`, i]));
}

export interface Shot {
  view: Box; // view of the beat
  overview?: Box; // the step back at the end of a section (S08f)
  look?: Box; // S08f2: a far figure shown first, before going down to write
  lookUntil?: number; // s into the beat: the camera leaves `look` in time to be on the text
  back?: number; // S11f: a passage through the plan: s before its end the camera comes back
}

/** Start (s into the beat, at 1x) of the first block written (drawn outside a figure, a
 * section, a strike); the beat's end when it writes none. */
function firstWrite(seg: Segment): number {
  for (const { act, t0 } of seg.acts) {
    // R2: striking lines of a list (the old « Au programme », far above) is what the look shows
    if (act.do === "strike" && (act as { items?: number[] | null }).items) continue;
    if (act.do === "section" || act.do === "strike" || act.do === "ask") return t0;
    if (act.do === "draw" && !(act.el as { in?: string | null }).in) return t0;
  }
  return seg.dur;
}

/** View of each segment: the API's view of its beat, or the previous one (a beat that touches
 * nothing keeps the view); the first view before anything is written is the top. */
export function cameraShots(lesson: Segment[], cahier: Cahier, plan?: { view: Box | null; back: number }): Shot[] {
  const by = new Map(cahier.camera.map((c) => [`${c.step}|${c.beat}`, c]));
  const annex = new Set((cahier.annexes ?? []).flatMap((a) => (a.steps?.length ? a.steps : [a.step]))); // R18
  let cur: Box = [0, 0, VIEW_W, VIEW_H];
  let main: Box = cur; // S13m: the notebook's view while an annex page is shown
  return lesson.map((seg, i) => {
    if (!inAnnex(cur)) main = cur;
    else if (!annex.has(seg.stepId)) cur = main; // the page closed: back exactly where it was
    // S11f: a passage through the plan shows the « Au programme », then comes back
    // S13n: at the same zoom (the camera glides to it, no more step back)
    if (seg.kind === "transition") return plan?.view && seg.dur > 0 ? { view: planShot(plan.view, cur), back: plan.back } : { view: cur };
    const c = by.get(`${seg.stepId}|${beatLabel(seg)}`);
    if (c) cur = c.zoom ? keepText(c.view, c.focus, stepTexts(lesson, i, cahier.blocks ?? []), cahier.blocks ?? []) : c.view; // M5
    const shot: Shot = { view: cur };
    // S13n: no step back at the end of a section, but the final view of the lesson
    if (c?.overview && i === lesson.length - 1) shot.overview = c.overview;
    if (c?.look) {
      shot.look = c.look;
      shot.lookUntil = Math.max(0, firstWrite(seg) - moveDuration(c.look, cur));
    }
    return shot;
  });
}

/** S13n: a view of the size of `cur` (its zoom) centred on `target` (kept inside the page's
 * width). */
export function sameZoom(target: Box, cur: Box): Box {
  const [tx, ty, tw, th] = target;
  const [, , w, h] = cur;
  if (w >= tw && h >= th && w <= tw * 1.01) return target;
  const x = Math.max(0, Math.min(VIEW_W - w, tx + tw / 2 - w / 2));
  return [x, Math.max(0, ty + th / 2 - h / 2), w, h];
}

/** R39: the view of a passage through the plan. At the zoom of the view before it (S13n) when
 * that zoom is the plan's or wider; from a closer view (a figure zoomed in, `zoom_view` of the
 * API: an animated figure, a figure taken up again) the same zoom centred on the page cut the
 * « Au programme » in the margin and showed the figure beside it: the plan's own view then. */
export function planShot(plan: Box, cur: Box): Box {
  return cur[2] < plan[2] - 0.5 ? plan : sameZoom(plan, cur);
}

export function cameraTargets(lesson: Segment[], cahier: Cahier): Box[] {
  return cameraShots(lesson, cahier).map((s) => s.view);
}

/** The next segment follows this one without a stop (same step, same kind, not a question):
 * its camera move and its figures' glides start in the short pause at the end of this one. */
export function leadsInto(lesson: Segment[], i: number): boolean {
  const a = lesson[i];
  const b = lesson[i + 1];
  return !!b && a.kind !== "ask" && b.kind === a.kind && b.step === a.step;
}

/** R41: an animation started in this segment still runs: the camera stays on its view (no
 * move to the next beat, no step back, no far figure of the next beat). */
const held = (seg: Segment, t: number) => seg.hold !== undefined && t < seg.hold;

/** Start of the tail of a segment (lesson seconds): after its actions, `w` before its end. */
const tail = (seg: Segment, w: number) => Math.max(ACTIVE * seg.dur, seg.dur - w);

/** Which segment's place the notebook shows at (seg, t): this one, or the next one in the
 * pause at its end (S08f: the move comes before the sentence; the dates do not change). */
export function placeOf(lesson: Segment[], shots: Shot[], seg: number, t: number): number {
  if (!lesson[seg] || shots[seg]?.overview || held(lesson[seg], t)) return seg;
  return leadsInto(lesson, seg) && t >= tail(lesson[seg], LEAD) ? seg + 1 : seg;
}

/** Camera target at (seg, t): the view of the beat, the step back over the section at the end
 * of its last beat, or the next beat's view in the pause before it. S08f2: a beat with `look`
 * shows the far figure first (from the end of the beat before when it follows without a stop,
 * LOOK_LEAD), then comes down in time to be on the text when it is written. */
export function cameraAt(lesson: Segment[], shots: Shot[], seg: number, t: number): Box {
  const shot = shots[seg];
  if (!shot) return [0, 0, VIEW_W, VIEW_H];
  // R39: back straight to where the next beat starts (its far figure first when it has a look)
  if (shot.back !== undefined) return t >= lesson[seg].dur - shot.back ? (shots[seg + 1] ? cameraAt(lesson, shots, seg + 1, 0) : shot.view) : shot.view;
  const still = held(lesson[seg], t); // R41
  if (shot.overview && !still && t >= tail(lesson[seg], STEP_BACK)) return shot.overview;
  if (shot.look && t < (shot.lookUntil ?? 0)) return shot.look;
  const next = shots[seg + 1];
  if (next?.look && !still && !shot.overview && leadsInto(lesson, seg)) {
    const cur = lesson[seg];
    // no time in the next beat before its text: leave the look before this beat ends
    const end = (next.lookUntil ?? 0) > 0 ? cur.dur : cur.dur - moveDuration(next.look, next.view);
    if (t >= tail(cur, LOOK_LEAD + (cur.dur - end))) return t < end ? next.look : next.view;
  }
  return shots[placeOf(lesson, shots, seg, t)].view;
}

/** T4 (tableau-design.md, section 4): the camera never moves while something is written. For
 * each segment, how long (s) its clock waits at its start for the camera's glide to end before
 * its first writing: the glide that starts with it (a blank zone, a step after a question) or
 * the end of the one started in the pause before it (LEAD). 0 when nothing moves or nothing is
 * written before the camera is there. */
export function settleTimes(lesson: Segment[], shots: Shot[]): number[] {
  return lesson.map((seg, i) => {
    if (i === 0 || !shots[i] || !shots[i - 1]) return 0;
    const to = cameraAt(lesson, shots, i, 0);
    const before = cameraAt(lesson, shots, i - 1, lesson[i - 1].dur);
    const left = nearBox(before, to)
      ? Math.max(0, moveDuration(shots[i - 1].overview ?? shots[i - 1].view, to) - LEAD) // led in
      : moveDuration(before, to);
    if (left <= 0.05) return 0;
    const write = firstWrite(seg);
    return write < left ? Math.round((left - write) * 100) / 100 : 0;
  });
}

const nearBox = (a: Box, b: Box) => a.every((v, k) => Math.abs(v - b[k]) < 0.5);

/** T4: whether the camera moves at lesson position (seg, t) while a writing is under way: the
 * test of « never during a writing », given the settle times the player waits. */
export function movesWhileWriting(lesson: Segment[], shots: Shot[], settle: number[]): string[] {
  const out: string[] = [];
  lesson.forEach((seg, i) => {
    if (i === 0) return;
    const write = firstWrite(seg) + (settle[i] ?? 0);
    const to = cameraAt(lesson, shots, i, 0);
    const before = cameraAt(lesson, shots, i - 1, lesson[i - 1].dur);
    const left = nearBox(before, to) ? Math.max(0, moveDuration(shots[i - 1].overview ?? shots[i - 1].view, to) - LEAD) : moveDuration(before, to);
    if (firstWrite(seg) < seg.dur && write < left - 0.05) out.push(`${seg.stepId}|${beatLabel(seg)}`);
  });
  return out;
}

/** Moves of the figures (S08f glides, S08f2 rows): for each figure that moves, its first box
 * and, by segment, where it is from then on (x, y, reduction). */
export interface FigureMove {
  x: number;
  y: number;
  s: number; // reduction of its local frame (1 except in a row)
}
export type Glides = Map<string, { box: Box; at: [number, FigureMove][] }>;

export function figureGlides(lesson: Segment[], layout: Layout): Glides {
  const idx = segIndex(lesson);
  const out: Glides = new Map();
  for (const [id, el] of Object.entries(layout.els)) {
    const f = el as FigureLayout;
    if (f.kind !== "figure" || !f.glides?.length) continue;
    const at = f.glides
      .map((g) => [idx.get(`${g.step}|${g.beat}`) ?? -1, { x: g.x ?? f.box[0], y: g.y, s: g.scale ?? 1 }] as [number, FigureMove])
      .filter(([i]) => i >= 0)
      .sort((a, b) => a[0] - b[0]);
    out.set(id, { box: f.box, at });
  }
  return out;
}

/** Where each figure that moved is at segment `place` (figure id -> its move). */
export function figureMoves(glides: Glides, place: number): Record<string, FigureMove> {
  const out: Record<string, FigureMove> = {};
  for (const [id, g] of glides) {
    let m: FigureMove | null = null;
    for (const [i, gm] of g.at) if (i <= place) m = gm;
    if (m && (m.x !== g.box[0] || m.y !== g.box[1] || m.s !== 1)) out[id] = m;
  }
  return out;
}

/** Box of a figure after its move (its own box when it has not moved). */
export function movedBox(box: Box, m?: FigureMove): Box {
  return m ? [m.x, m.y, box[2] * m.s, box[3] * m.s] : box;
}

/** Transform of the notebook that takes a figure (and its labels) from its first box to where
 * it is: p -> (x, y) + s * (p - box). */
export function moveOffset(box: Box, m?: FigureMove): [number, number, number] {
  return m ? [m.x - m.s * box[0], m.y - m.s * box[1], m.s] : [0, 0, 1];
}

// Free moves of the student (S08j): the notebook is moved like a map (drag, wheel, pinch, keys),
// zoomed between ZOOM_MIN and ZOOM_MAX, with an elastic edge and a short coast after a flick.
export const ZOOM_MIN = 0.3; // wide view of the board (A2: « − » goes down to 40 % of the lesson's view)
export const ZOOM_MAX = 2;
const RUBBER = 0.55; // resistance past an edge (the closer to 0, the stiffer)
export const COAST_TAU = 0.325; // s: time constant of the coast after a flick
const COAST_STOP = 25; // virtual px/s: the coast stops below this speed

/** Zoom of a view (1: the full width of the notebook). */
export const zoomOf = (v: Box) => VIEW_W / v[2];

/** Allowed range of the view's corner on one axis: inside the notebook; a view larger than it
 * is centred across (x) or kept at the top (y). */
function axisRange(size: number, extent: number, centre: boolean): [number, number] {
  if (size <= extent) return [0, extent - size];
  const c = centre ? (extent - size) / 2 : 0;
  return [c, c];
}

/** S11h: share of the view's height covered at its top and at its bottom (floating pills,
 * answer bar): the drag may bring the notebook's top edge below the top ones, its end above
 * the bottom ones. */
export type Edges = readonly [top: number, bottom: number];
export const NO_EDGES: Edges = [0, 0];

/** Bounds of the view's corner (x, y) in a notebook of this height. */
export function viewBounds(v: Box, height: number, edges: Edges = NO_EDGES, width = VIEW_W): { x: [number, number]; y: [number, number] } {
  const [lo, hi] = axisRange(v[3], Math.max(VIEW_H, height), false);
  return { x: axisRange(v[2], Math.max(VIEW_W, width), true), y: [lo - edges[0] * v[3], Math.max(lo, hi) + edges[1] * v[3]] };
}

const clamp = (p: number, [lo, hi]: [number, number]) => Math.min(hi, Math.max(lo, p));

/** The view kept inside the notebook. */
export function clampView(v: Box, height: number, edges: Edges = NO_EDGES, width = VIEW_W): Box {
  const b = viewBounds(v, height, edges, width);
  return [clamp(v[0], b.x), clamp(v[1], b.y), v[2], v[3]];
}

/** How far a pull of `over` past an edge shows (always less than `dim`, the view's size). */
export function rubber(over: number, dim: number): number {
  return (1 - 1 / ((over * RUBBER) / dim + 1)) * dim;
}

function elasticAxis(p: number, [lo, hi]: [number, number], dim: number): number {
  if (p < lo) return lo - rubber(lo - p, dim);
  if (p > hi) return hi + rubber(p - hi, dim);
  return p;
}

/** The view shown for a dragged view that may be past the edges: it resists (elastic edge). */
export function elasticView(v: Box, height: number, edges: Edges = NO_EDGES, width = VIEW_W): Box {
  const b = viewBounds(v, height, edges, width);
  return [elasticAxis(v[0], b.x, v[2]), elasticAxis(v[1], b.y, v[3]), v[2], v[3]];
}

/** S13m: the same in the notebook or, on an annex page, inside that page. */
function paged(f: (v: Box, height: number, edges: Edges, width?: number) => Box, v: Box, height: number, edges: Edges, pages: readonly Box[]): Box {
  const pg = pageOf(v, pages);
  if (!pg) return f(v, boardHeight(height, pages), edges, boardWidth(pages)); // A2: zones included
  const local = f([v[0], v[1] - pg[1], v[2], v[3]], pg[3], edges);
  return [local[0], local[1] + pg[1], local[2], local[3]];
}
export const clampPaged = (v: Box, height: number, edges: Edges, pages: readonly Box[]) => paged(clampView, v, height, edges, pages);
export const elasticPaged = (v: Box, height: number, edges: Edges, pages: readonly Box[]) => paged(elasticView, v, height, edges, pages);

// --- S11h: the notebook in full screen ----------------------------------------------------------

/** Screen px covered by the floating controls on each side (pills, Gribou, answer bar). */
export interface Insets {
  top: number;
  right: number;
  bottom: number;
  left: number;
}
/** Largest base scale (screen px per notebook px at zoom 1): on a very wide screen the
 * notebook keeps a comfortable reading width and its paper goes on at the sides. */
export const READ_SCALE_MAX = 1.2;
/** Share of a camera view kept free above and below the text by the API (MARGIN 24 and
 * VIEW_BOTTOM_ROOM 96 of 900, api/app/scenario/layout.py). */
export const ROOM_TOP = 24 / VIEW_H;
export const ROOM_BOTTOM = 96 / VIEW_H;

/** S11h: the view of the whole screen (its proportions) that shows the camera's `target` (a
 * view of the notebook) inside the part of the screen no control covers, its top under the top
 * pills: the target fills the uncovered width when the uncovered height allows it (more
 * notebook shows below), else it fits that height (the paper goes on at the sides). The scale
 * never passes READ_SCALE_MAX at zoom 1. */
export function screenView(target: Box, screen: readonly [number, number], insets: Insets, maxScale = READ_SCALE_MAX): Box {
  const [w, h] = screen;
  // the API's views keep a margin above the text and the subtitle band below it (api
  // layout.camera_view): those may go under the pills, the text between them may not
  const [tx, ty0, tw, th0] = target;
  const ty = ty0 + th0 * ROOM_TOP;
  const th = th0 * (1 - ROOM_TOP - ROOM_BOTTOM);
  const sw = Math.max(1, w - insets.left - insets.right);
  const sh = Math.max(1, h - insets.top - insets.bottom);
  if (w <= 0 || h <= 0 || tw <= 0 || th <= 0) return target;
  const s = Math.min(sw / tw, sh / th, (maxScale * VIEW_W) / tw);
  const left = insets.left + (sw - tw * s) / 2; // screen x of the target's left edge: centred
  const top = insets.top; // its top edge: under the top pills (more notebook shows below)
  return [tx - left / s, ty - top / s, w / s, h / s];
}

/** C3: screen px kept under the top pills before a card cut by the top of the screen counts as
 * seen (its last lines readable under the pills). */
export const TUCK_SLACK = 48;

/** C3: true when the full-screen view `view` cuts `card` (a block of the notebook) at the top
 * of the screen and what is left of it lies behind the top pills (`top` screen px, of a screen
 * `screenH` high): a strip nobody can read, which the lesson screen does not show. */
export function tuckedUnderTop(card: Box, view: Box, screenH: number, top: number, slack = TUCK_SLACK): boolean {
  if (screenH <= 0 || view[3] <= 0) return false;
  const s = screenH / view[3];
  const cardTop = (card[1] - view[1]) * s;
  const cardBottom = (card[1] + card[3] - view[1]) * s;
  return cardTop < 0 && cardBottom > 0 && cardBottom <= top + slack;
}

/** S11h: the share of a full-screen view covered at its top and bottom (drag bounds). */
export function screenEdges(screen: readonly [number, number], insets: Insets): Edges {
  const h = screen[1];
  return h > 0 ? [insets.top / h, insets.bottom / h] : NO_EDGES;
}

/** Zoom by `factor` around the point (px, py) of the notebook, which stays under the pointer;
 * the zoom stays between ZOOM_MIN and ZOOM_MAX. */
export function zoomView(v: Box, factor: number, px: number, py: number): Box {
  const z = Math.min(ZOOM_MAX, Math.max(ZOOM_MIN, zoomOf(v) * factor));
  const w = VIEW_W / z;
  const k = w / v[2];
  return [px - (px - v[0]) * k, py - (py - v[1]) * k, w, v[3] * k];
}

/** One frame of the coast after a flick: the speed (virtual px/s) decays exponentially;
 * returns the move over `dt` seconds and the speed left (0 below COAST_STOP). */
export function coast(vel: [number, number], dt: number): { d: [number, number]; vel: [number, number] } {
  const f = Math.exp(-dt / COAST_TAU);
  const d: [number, number] = [vel[0] * COAST_TAU * (1 - f), vel[1] * COAST_TAU * (1 - f)];
  const next: [number, number] = [vel[0] * f, vel[1] * f];
  return { d, vel: Math.hypot(next[0], next[1]) < COAST_STOP ? [0, 0] : next };
}

/** Whole distance of a coast started at speed v (virtual px/s). */
export const coastDistance = (v: number) => v * COAST_TAU;

/** Speed of a drag (virtual px/s) from its last samples [t (ms), x, y], over the last 100 ms;
 * a hand that stopped before letting go gives no speed. */
export function dragSpeed(samples: [number, number, number][], now: number): [number, number] {
  const recent = samples.filter(([t]) => now - t <= 100);
  if (recent.length < 2) return [0, 0];
  const [t0, x0, y0] = recent[0];
  const [t1, x1, y1] = recent[recent.length - 1];
  const dt = (t1 - t0) / 1000;
  return dt > 0 ? [(x1 - x0) / dt, (y1 - y0) / dt] : [0, 0];
}

const smooth = (p: number) => p * p * (3 - 2 * p);

/** View between two views (p: 0..1, eased at both ends). */
export function mixView(a: Box, b: Box, p: number): Box {
  const q = smooth(Math.min(1, Math.max(0, p)));
  return [0, 1, 2, 3].map((i) => a[i] + (b[i] - a[i]) * q) as Box;
}

/** Duration of a camera move (seconds): longer for a longer way, never a jump. */
export function moveDuration(a: Box, b: Box): number {
  if (onOldPage(a) !== onOldPage(b)) return 0; // S13m: an annex page of an old layout: a cut
  if (inZone(a) !== inZone(b)) return ZONE_GLIDE; // A2: a glide to the answer zone, and back
  const d = Math.max(Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1]), Math.abs(a[2] - b[2]));
  if (d < 0.5) return 0;
  return Math.min(MAX_MOVE, Math.max(MIN_MOVE, d / PX_PER_S));
}

/** Vertical range worth rendering around a view: one screen above and below, by steps of
 * BAND so that it changes only now and then. */
export function renderRange(view: Box): [number, number] {
  const y0 = Math.floor((view[1] - VIEW_H) / BAND) * BAND;
  const y1 = Math.ceil((view[1] + view[3] + VIEW_H) / BAND) * BAND;
  return [Math.max(0, y0), y1];
}

const NO_PAGES: readonly Box[] = [];

/** R23: `data-gliding` on the board's <svg> while the camera glides (no React render): Gribou's
 * bubble waits for the end of the glide, never over the « À toi » box meanwhile (lecon.css). */
function gliding(svg: SVGSVGElement | null, on: boolean): void {
  if (!svg) return;
  if (on) svg.setAttribute("data-gliding", "1");
  else svg.removeAttribute("data-gliding");
}
const sameBox = (a: Box, b: Box) => a.every((x, i) => Math.abs(x - b[i]) < 0.01);

export interface Camera {
  /** Ref callback of the board's <svg>: the camera writes its viewBox (no React render). */
  attach: (svg: SVGSVGElement | null) => void;
  follow: boolean; // the camera follows the lesson (false: the student moved away)
  backToLive: () => void;
  range: [number, number]; // vertical range of the notebook to render
  view: () => Box; // current view
  /** A2: the view it goes to (the student's last zoom or move), else the current one. */
  aim: () => Box;
  /** Move the view by (dx, dy) virtual px (wheel): leaves the live view; kept inside. */
  panBy: (dx: number, dy: number) => void;
  /** Same, with a short soft move (keys). */
  stepBy: (dx: number, dy: number) => void;
  /** Drag: the view follows the hand, resisting past the edges (elastic). */
  drag: (dx: number, dy: number) => void;
  /** End of a drag at this speed (virtual px/s): coast, or spring back inside the notebook. */
  release: (vx: number, vy: number) => void;
  /** Zoom by `factor` around the point (px, py) of the notebook; `soft`: a short move (keys). */
  zoomAt: (factor: number, px: number, py: number, soft?: boolean) => void;
  /** Point of the notebook under a point of the screen (client px). */
  toBoard: (clientX: number, clientY: number) => [number, number];
  /** Virtual px per screen px. */
  scale: () => number;
  /** S13m: show this view (an annex page kept in « Tes questions »): leaves the live view.
   * R26: `student`: a move asked by the student (« Vue d'ensemble »), told to `onStudentMove`. */
  look: (v: Box, student?: boolean) => void;
  /** R26: called on each move of the student (drag, wheel, pinch, keys, « − / + », « Vue
   * d'ensemble »), never on a move of the lesson; returns the unsubscribe. */
  onStudentMove: (fn: () => void) => () => void;
}

/** Camera controller: eases the view towards `target` (follow mode), or shows where the
 * student moved it (free mode). `reduced`: prefers-reduced-motion (shorter moves, no coast). */
export function useCamera(target: Box, height: number, reduced = false, edges: Edges = NO_EDGES, pages: readonly Box[] = NO_PAGES): Camera {
  const [edgeTop, edgeBottom] = edges;
  const svgRef = useRef<SVGSVGElement | null>(null);
  const cur = useRef<Box>(target);
  const [follow, setFollow] = useState(true);
  const [range, setRange] = useState<[number, number]>(() => renderRange(target));
  const move = useRef<{ from: Box; to: Box; t0: number; dur: number } | null>(null);
  const raf = useRef(0);
  const free = useRef<Box | null>(null); // where the student moved the view (past an edge while dragging)
  // R26: who wants to know that the student moved the view (the click menu closes)
  const watchers = useRef(new Set<() => void>());
  const told = useCallback(() => watchers.current.forEach((fn) => fn()), []);
  const onStudentMove = useCallback((fn: () => void) => {
    watchers.current.add(fn);
    return () => {
      watchers.current.delete(fn);
    };
  }, []);

  const apply = useCallback((v: Box) => {
    cur.current = v;
    svgRef.current?.setAttribute("viewBox", v.map((x) => Math.round(x * 100) / 100).join(" "));
    const r = renderRange(v);
    setRange((old) => (old[0] === r[0] && old[1] === r[1] ? old : r));
  }, []);

  const animate = useCallback(
    (to: Box, dur?: number) => {
      cancelAnimationFrame(raf.current);
      const from = cur.current;
      const d = (dur ?? moveDuration(from, to)) * (reduced ? 0.4 : 1);
      if (d === 0 || sameBox(from, to)) {
        apply(to);
        move.current = null;
        gliding(svgRef.current, false);
        return;
      }
      move.current = { from, to, t0: performance.now(), dur: d };
      gliding(svgRef.current, true);
      const tick = (now: number) => {
        const m = move.current;
        if (!m) return;
        const p = (now - m.t0) / 1000 / m.dur;
        apply(mixView(m.from, m.to, p));
        if (p < 1) raf.current = requestAnimationFrame(tick);
        else {
          move.current = null;
          gliding(svgRef.current, false);
        }
      };
      raf.current = requestAnimationFrame(tick);
    },
    [apply, reduced],
  );

  // follow mode: a new target starts a soft move (a move in progress is taken from where it is)
  // S13zg: before the browser paints: the cut to an annex page (duration 0) is in the same
  // image as its window (after the paint, one image showed the window on the notebook)
  const lastTarget = useRef<Box | null>(null);
  useLayoutEffect(() => {
    if (!follow) return;
    if (lastTarget.current && sameBox(lastTarget.current, target) && !move.current && sameBox(cur.current, target)) return;
    lastTarget.current = target;
    animate(target);
  }, [target, follow, animate]);
  useEffect(() => () => cancelAnimationFrame(raf.current), []);

  const attach = useCallback(
    (svg: SVGSVGElement | null) => {
      svgRef.current = svg;
      if (svg) apply(cur.current);
    },
    [apply],
  );

  const clampIn = useCallback((v: Box) => clampPaged(v, height, [edgeTop, edgeBottom], pages), [height, edgeTop, edgeBottom, pages]);

  // a gesture of the student: the camera stops following; the free view starts where it is
  const takeOver = useCallback((student = true): Box => {
    if (student) told();
    cancelAnimationFrame(raf.current);
    move.current = null;
    gliding(svgRef.current, false);
    setFollow(false);
    if (!free.current) free.current = cur.current;
    return free.current;
  }, [told]);

  const panBy = useCallback(
    (dx: number, dy: number) => {
      const v = clampIn(takeOver());
      free.current = clampIn([v[0] + dx, v[1] + dy, v[2], v[3]]);
      apply(free.current);
    },
    [takeOver, apply, clampIn],
  );
  const stepBy = useCallback(
    (dx: number, dy: number) => {
      const v = clampIn(takeOver());
      free.current = clampIn([v[0] + dx, v[1] + dy, v[2], v[3]]);
      animate(free.current, 0.3);
    },
    [takeOver, animate, clampIn],
  );
  const drag = useCallback(
    (dx: number, dy: number) => {
      const v = takeOver();
      free.current = [v[0] + dx, v[1] + dy, v[2], v[3]];
      apply(elasticPaged(free.current, height, [edgeTop, edgeBottom], pages));
    },
    [takeOver, apply, height, edgeTop, edgeBottom, pages],
  );
  const release = useCallback(
    (vx: number, vy: number) => {
      const raw = free.current ?? cur.current;
      const inside = clampIn(raw);
      free.current = inside;
      if (!sameBox(raw, inside)) {
        animate(inside, 0.35); // pulled past an edge: springs back
        return;
      }
      if (reduced || Math.hypot(vx, vy) < 25) return;
      let vel: [number, number] = [vx, vy];
      let last = performance.now();
      cancelAnimationFrame(raf.current);
      const tick = (now: number) => {
        const step = coast(vel, Math.min(0.05, (now - last) / 1000));
        last = now;
        vel = step.vel;
        const v = free.current ?? cur.current;
        const want: Box = [v[0] + step.d[0], v[1] + step.d[1], v[2], v[3]];
        const next = clampIn(want);
        if (next[0] !== want[0]) vel = [0, vel[1]]; // an edge stops the coast on its axis
        if (next[1] !== want[1]) vel = [vel[0], 0];
        free.current = next;
        apply(next);
        if (vel[0] || vel[1]) raf.current = requestAnimationFrame(tick);
      };
      raf.current = requestAnimationFrame(tick);
    },
    [animate, apply, reduced, clampIn],
  );
  const zoomAt = useCallback(
    (factor: number, px: number, py: number, soft = false) => {
      const v = clampIn(takeOver());
      free.current = clampIn(zoomView(v, factor, px, py));
      if (soft) animate(free.current, 0.25);
      else apply(free.current);
    },
    [takeOver, animate, apply, clampIn],
  );
  const backToLive = useCallback(() => {
    free.current = null;
    setFollow(true);
    lastTarget.current = null;
  }, []);

  const look = useCallback(
    (v: Box, student = false) => {
      takeOver(student);
      free.current = v;
      animate(v);
    },
    [takeOver, animate],
  );

  const view = useCallback(() => cur.current, []);
  // A2: where the view is going (the student's last zoom or move), else where it is
  const aim = useCallback(() => free.current ?? cur.current, []);
  const toBoard = useCallback((cx: number, cy: number): [number, number] => {
    const m = svgRef.current?.getScreenCTM();
    if (!m) return [cur.current[0] + cur.current[2] / 2, cur.current[1] + cur.current[3] / 2];
    const p = new DOMPoint(cx, cy).matrixTransform(m.inverse());
    return [p.x, p.y];
  }, []);
  const scale = useCallback(() => {
    const m = svgRef.current?.getScreenCTM();
    return m && m.a > 0 ? 1 / m.a : cur.current[2] / Math.max(1, svgRef.current?.clientWidth ?? VIEW_W);
  }, []);
  return useMemo(
    () => ({ attach, follow, backToLive, range, view, aim, panBy, stepBy, drag, release, zoomAt, toBoard, scale, look, onStudentMove }),
    [attach, follow, backToLive, range, view, aim, panBy, stepBy, drag, release, zoomAt, toBoard, scale, look, onStudentMove],
  );
}

/** S13q: a camera that never moves (the notebook dimmed behind an annex page window). */
export function fixedCamera(v: Box): Camera {
  const noop = () => undefined;
  return {
    attach: (svg) => svg?.setAttribute("viewBox", v.join(" ")),
    follow: true,
    backToLive: noop,
    range: [v[1] - v[3], v[1] + 2 * v[3]],
    view: () => v,
    aim: () => v,
    panBy: noop,
    stepBy: noop,
    drag: noop,
    release: noop,
    zoomAt: noop,
    toBoard: () => [v[0], v[1]],
    scale: () => 1,
    look: noop,
    onStudentMove: () => noop,
  };
}
