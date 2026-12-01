"use client";
// Camera of a lesson in "cahier" layout (S08e): the notebook grows downwards, the camera follows
// the view the API gives for each beat (layout.cahier.camera), with a soft move; the student may
// scroll back up (wheel, finger, scroll bar) and come back to the live view ("Suivez-moi").
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import type { Box, Cahier } from "./prepared";
import type { Segment } from "./timing";

export const VIEW_W = 1600;
export const VIEW_H = 900;
const MIN_MOVE = 0.55; // seconds, shortest camera move
const MAX_MOVE = 1.4; // longest one (a long way back up)
const PX_PER_S = 1400; // move speed between the two (virtual px per second)
const BAND = 450; // drawn region steps (virtual px): the rendered range changes rarely

/** Label of a segment in the API's camera list. */
export function beatLabel(seg: Pick<Segment, "kind" | "index">): string {
  return seg.kind === "ask" ? "question" : seg.kind === "solution" ? `solution[${seg.index}]` : `beats[${seg.index}]`;
}

/** View of each segment: the API's view of its beat, or the previous one (a beat that touches
 * nothing keeps the view); the first view before anything is written is the top. */
export function cameraTargets(lesson: Segment[], cahier: Cahier): Box[] {
  const by = new Map(cahier.camera.map((c) => [`${c.step}|${c.beat}`, c.view]));
  let cur: Box = [0, 0, VIEW_W, VIEW_H];
  return lesson.map((seg) => {
    const v = by.get(`${seg.stepId}|${beatLabel(seg)}`);
    if (v) cur = v;
    return cur;
  });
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
