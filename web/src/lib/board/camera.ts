"use client";
// Camera of a lesson in "cahier" layout (S08e): the notebook grows downwards, the camera follows
// the view the API gives for each beat (layout.cahier.camera), with a soft move; the student may
// scroll back up (wheel, finger, scroll bar) and come back to the live view ("Suivez-moi").
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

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

/** Label of a segment in the API's camera list. */
export function beatLabel(seg: Pick<Segment, "kind" | "index">): string {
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
}

/** Start (s into the beat, at 1x) of the first block written (drawn outside a figure, a
 * section, a strike); the beat's end when it writes none. */
function firstWrite(seg: Segment): number {
  for (const { act, t0 } of seg.acts) {
    if (act.do === "section" || act.do === "strike" || act.do === "ask") return t0;
    if (act.do === "draw" && !(act.el as { in?: string | null }).in) return t0;
  }
  return seg.dur;
}

/** View of each segment: the API's view of its beat, or the previous one (a beat that touches
 * nothing keeps the view); the first view before anything is written is the top. */
export function cameraShots(lesson: Segment[], cahier: Cahier): Shot[] {
  const by = new Map(cahier.camera.map((c) => [`${c.step}|${c.beat}`, c]));
  let cur: Box = [0, 0, VIEW_W, VIEW_H];
  return lesson.map((seg) => {
    const c = by.get(`${seg.stepId}|${beatLabel(seg)}`);
    if (c) cur = c.view;
    const shot: Shot = { view: cur };
    if (c?.overview) shot.overview = c.overview;
    if (c?.look) {
      shot.look = c.look;
      shot.lookUntil = Math.max(0, firstWrite(seg) - moveDuration(c.look, cur));
    }
    return shot;
  });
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

/** Start of the tail of a segment (lesson seconds): after its actions, `w` before its end. */
const tail = (seg: Segment, w: number) => Math.max(ACTIVE * seg.dur, seg.dur - w);

/** Which segment's place the notebook shows at (seg, t): this one, or the next one in the
 * pause at its end (S08f: the move comes before the sentence; the dates do not change). */
export function placeOf(lesson: Segment[], shots: Shot[], seg: number, t: number): number {
  if (!lesson[seg] || shots[seg]?.overview) return seg;
  return leadsInto(lesson, seg) && t >= tail(lesson[seg], LEAD) ? seg + 1 : seg;
}

/** Camera target at (seg, t): the view of the beat, the step back over the section at the end
 * of its last beat, or the next beat's view in the pause before it. S08f2: a beat with `look`
 * shows the far figure first (from the end of the beat before when it follows without a stop,
 * LOOK_LEAD), then comes down in time to be on the text when it is written. */
export function cameraAt(lesson: Segment[], shots: Shot[], seg: number, t: number): Box {
  const shot = shots[seg];
  if (!shot) return [0, 0, VIEW_W, VIEW_H];
  if (shot.overview && t >= tail(lesson[seg], STEP_BACK)) return shot.overview;
  if (shot.look && t < (shot.lookUntil ?? 0)) return shot.look;
  const next = shots[seg + 1];
  if (next?.look && !shot.overview && leadsInto(lesson, seg)) {
    const cur = lesson[seg];
    // no time in the next beat before its text: leave the look before this beat ends
    const end = (next.lookUntil ?? 0) > 0 ? cur.dur : cur.dur - moveDuration(next.look, next.view);
    if (t >= tail(cur, LOOK_LEAD + (cur.dur - end))) return t < end ? next.look : next.view;
  }
  return shots[placeOf(lesson, shots, seg, t)].view;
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

/** A full-width view at scroll position y, kept inside the notebook. */
export function scrollView(y: number, height: number): Box {
  const max = Math.max(0, height - VIEW_H);
  return [0, Math.min(max, Math.max(0, y)), VIEW_W, VIEW_H];
}

const smooth = (p: number) => p * p * (3 - 2 * p);

/** View between two views (p: 0..1, eased at both ends). */
export function mixView(a: Box, b: Box, p: number): Box {
  const q = smooth(Math.min(1, Math.max(0, p)));
  return [0, 1, 2, 3].map((i) => a[i] + (b[i] - a[i]) * q) as Box;
}

/** Duration of a camera move (seconds): longer for a longer way, never a jump. */
export function moveDuration(a: Box, b: Box): number {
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

const sameBox = (a: Box, b: Box) => a.every((x, i) => Math.abs(x - b[i]) < 0.01);

export interface Camera {
  /** Ref callback of the board's <svg>: the camera writes its viewBox (no React render). */
  attach: (svg: SVGSVGElement | null) => void;
  follow: boolean; // the camera follows the lesson (false: the student scrolled away)
  backToLive: () => void;
  range: [number, number]; // vertical range of the notebook to render
  view: () => Box; // current view
  /** Scroll by dy virtual px (wheel, finger, scroll bar): leaves the live view. */
  scrollBy: (dy: number) => void;
  scrollTo: (y: number) => void;
  scroll: number; // 0..1: position of the view in the notebook (scroll bar)
  ratio: number; // view height / notebook height
}

/** Camera controller: eases the view towards `target` (follow mode), or shows where the
 * student scrolled (free mode). `reduced`: prefers-reduced-motion (shorter moves). */
export function useCamera(target: Box, height: number, reduced = false): Camera {
  const svgRef = useRef<SVGSVGElement | null>(null);
  const cur = useRef<Box>(target);
  const [follow, setFollow] = useState(true);
  const [range, setRange] = useState<[number, number]>(() => renderRange(target));
  const [scroll, setScroll] = useState(0);
  const move = useRef<{ from: Box; to: Box; t0: number; dur: number } | null>(null);
  const raf = useRef(0);
  const free = useRef<number | null>(null); // scroll position in free mode

  const apply = useCallback(
    (v: Box) => {
      cur.current = v;
      svgRef.current?.setAttribute("viewBox", v.map((x) => Math.round(x * 100) / 100).join(" "));
      const r = renderRange(v);
      setRange((old) => (old[0] === r[0] && old[1] === r[1] ? old : r));
      const max = Math.max(1, height - VIEW_H);
      const s = Math.round((Math.min(max, v[1]) / max) * 1000) / 1000;
      setScroll((old) => (old === s ? old : s));
    },
    [height],
  );

  const animate = useCallback(
    (to: Box) => {
      cancelAnimationFrame(raf.current);
      const from = cur.current;
      const dur = moveDuration(from, to) * (reduced ? 0.4 : 1);
      if (dur === 0) {
        apply(to);
        move.current = null;
        return;
      }
      move.current = { from, to, t0: performance.now(), dur };
      const tick = (now: number) => {
        const m = move.current;
        if (!m) return;
        const p = (now - m.t0) / 1000 / m.dur;
        apply(mixView(m.from, m.to, p));
        if (p < 1) raf.current = requestAnimationFrame(tick);
        else move.current = null;
      };
      raf.current = requestAnimationFrame(tick);
    },
    [apply, reduced],
  );

  // follow mode: a new target starts a soft move (a move in progress is taken from where it is)
  const lastTarget = useRef<Box | null>(null);
  useEffect(() => {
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

  const scrollTo = useCallback(
    (y: number) => {
      cancelAnimationFrame(raf.current);
      move.current = null;
      setFollow(false);
      const v = scrollView(y, height);
      free.current = v[1];
      apply(v);
    },
    [apply, height],
  );
  const scrollBy = useCallback(
    (dy: number) => {
      // from a zoomed view, scrolling starts from the full-width view at the same height
      const base = free.current ?? cur.current[1];
      scrollTo(base + dy);
    },
    [scrollTo],
  );
  const backToLive = useCallback(() => {
    free.current = null;
    setFollow(true);
    lastTarget.current = null;
  }, []);

  const view = useCallback(() => cur.current, []);
  const ratio = useMemo(() => Math.min(1, VIEW_H / Math.max(VIEW_H, height)), [height]);
  return { attach, follow, backToLive, range, view, scrollBy, scrollTo, scroll, ratio };
}
