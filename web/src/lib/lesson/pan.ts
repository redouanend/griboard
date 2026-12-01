"use client";
// Gestures of the notebook (S08j): the student moves it like a map.
// - mouse: drag anywhere (open / closed hand); wheel = vertical, Shift + wheel = horizontal;
//   Ctrl + wheel (or a touchpad pinch, sent as Ctrl + wheel) = zoom around the pointer;
// - finger: one finger drags, two fingers pinch (zoom) and drag;
// A plain click (no drag) keeps its role (QCM choice, block frame, buttons); a drag that starts
// on a button does not click it. Native listeners: the wheel must be able to prevent the
// browser's own zoom (React's wheel listener is passive).
import { useEffect, useRef, type RefObject } from "react";

import { dragSpeed, type Camera } from "@/lib/board/camera";

/** Screen px a pointer must travel before a press becomes a drag. */
export const DRAG_MIN: Record<string, number> = { mouse: 4, pen: 8, touch: 10 };
/** Places where a press is not a drag of the notebook (overlays with their own use). */
const NO_PAN = "input, textarea, select, [contenteditable], .stack, .board-opened, .resume-card, .live-stop, [data-no-pan]";

/** Wheel delta in screen px (lines and pages turned into px). */
export function wheelPx(delta: number, mode: number, page: number): number {
  return mode === 1 ? delta * 16 : mode === 2 ? delta * page : delta;
}

/** Zoom factor of a Ctrl + wheel (a mouse notch ≈ ×0.74 / ×1.35; a touchpad pinch is smoother). */
export function wheelZoom(dy: number): number {
  return Math.exp(-Math.max(-50, Math.min(50, dy)) * 0.006);
}

interface Press {
  x: number;
  y: number;
  type: string;
}

export function usePanGestures(frame: RefObject<HTMLElement | null>, camera: Camera | undefined): void {
  const cam = useRef(camera);
  useEffect(() => {
    cam.current = camera;
  });
  const on = !!camera;

  useEffect(() => {
    const el = frame.current;
    if (!el || !on) return;
    const presses = new Map<number, Press>();
    let first: { id: number; x0: number; y0: number } | null = null; // the press that may become a drag
    let dragging = false;
    let pinch: { dist: number; mx: number; my: number } | null = null;
    let samples: [number, number, number][] = []; // [ms, virtual x, virtual y] of the hand
    let hand: [number, number] = [0, 0]; // total move of the hand (virtual px)
    let swallowClick = false;

    const pair = () => {
      const [a, b] = [...presses.values()];
      return { dist: Math.hypot(a.x - b.x, a.y - b.y), mx: (a.x + b.x) / 2, my: (a.y + b.y) / 2 };
    };
    const startDrag = (id: number) => {
      dragging = true;
      swallowClick = true;
      el.dataset.grabbing = "1";
      try {
        el.setPointerCapture(id);
      } catch {
        // the pointer is already gone
      }
    };
    const end = () => {
      if (dragging && cam.current) {
        const v = pinch ? [0, 0] : dragSpeed(samples, performance.now());
        cam.current.release(-v[0], -v[1]);
      }
      dragging = false;
      pinch = null;
      first = null;
      samples = [];
      delete el.dataset.grabbing;
    };

    const down = (e: PointerEvent) => {
      if (e.pointerType === "mouse" && e.button !== 0) return;
      if ((e.target as Element | null)?.closest?.(NO_PAN)) return;
      swallowClick = false;
      presses.set(e.pointerId, { x: e.clientX, y: e.clientY, type: e.pointerType });
      if (presses.size === 1) {
        first = { id: e.pointerId, x0: e.clientX, y0: e.clientY };
        hand = [0, 0];
        samples = [[performance.now(), 0, 0]];
      } else if (presses.size === 2) {
        pinch = pair();
        if (!dragging) startDrag(e.pointerId);
      }
    };
    const moveTo = (e: PointerEvent) => {
      const p = presses.get(e.pointerId);
      const c = cam.current;
      if (!p || !c) return;
      if (e.buttons === 0) {
        // a lost pointerup (e.g. on a button that disappeared): this press is over
        presses.delete(e.pointerId);
        if (!presses.size) end();
        return;
      }
      const dx = e.clientX - p.x;
      const dy = e.clientY - p.y;
      p.x = e.clientX;
      p.y = e.clientY;
      if (pinch && presses.size >= 2) {
        const now = pair();
        const k = c.scale();
        c.drag(-(now.mx - pinch.mx) * k, -(now.my - pinch.my) * k);
        if (pinch.dist > 0 && now.dist > 0) {
          const [px, py] = c.toBoard(now.mx, now.my);
          c.zoomAt(now.dist / pinch.dist, px, py);
        }
        pinch = now;
        return;
      }
      if (!first || first.id !== e.pointerId) return;
      if (!dragging) {
        if (Math.hypot(e.clientX - first.x0, e.clientY - first.y0) < (DRAG_MIN[p.type] ?? 8)) return;
        startDrag(e.pointerId);
      }
      const k = c.scale();
      hand = [hand[0] + dx * k, hand[1] + dy * k];
      samples.push([performance.now(), hand[0], hand[1]]);
      if (samples.length > 12) samples.shift();
      c.drag(-dx * k, -dy * k);
    };
    const up = (e: PointerEvent) => {
      if (!presses.delete(e.pointerId)) return;
      if (dragging) e.stopPropagation(); // the end of a drag is not a tap (block frame)
      if (presses.size === 1 && pinch) {
        // one finger left after a pinch: it drags on from where it is
        pinch = null;
        const [id, p] = [...presses.entries()][0];
        first = { id, x0: p.x, y0: p.y };
        samples = [];
        return;
      }
      if (!presses.size) end();
    };
    const click = (e: MouseEvent) => {
      if (!swallowClick) return;
      swallowClick = false;
      e.stopPropagation();
      e.preventDefault();
    };
    const wheel = (e: WheelEvent) => {
      const c = cam.current;
      if (!c || (e.target as Element | null)?.closest?.(NO_PAN)) return;
      e.preventDefault();
      const page = el.clientHeight || 600;
      const dy = wheelPx(e.deltaY, e.deltaMode, page);
      const dx = wheelPx(e.deltaX, e.deltaMode, page);
      if (e.ctrlKey || e.metaKey) {
        const [px, py] = c.toBoard(e.clientX, e.clientY);
        c.zoomAt(wheelZoom(dy), px, py);
        return;
      }
      const k = c.scale();
      if (e.shiftKey && !dx) c.panBy(dy * k, 0);
      else if (dx || dy) c.panBy(dx * k, dy * k);
    };

    el.addEventListener("pointerdown", down);
    el.addEventListener("pointermove", moveTo);
    el.addEventListener("pointerup", up);
    el.addEventListener("pointercancel", up);
    el.addEventListener("click", click, true);
    el.addEventListener("wheel", wheel, { passive: false });
    return () => {
      el.removeEventListener("pointerdown", down);
      el.removeEventListener("pointermove", moveTo);
      el.removeEventListener("pointerup", up);
      el.removeEventListener("pointercancel", up);
      el.removeEventListener("click", click, true);
      el.removeEventListener("wheel", wheel);
      delete el.dataset.grabbing;
    };
  }, [frame, on]);
}
