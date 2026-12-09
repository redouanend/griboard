// S13h: Gribou joins the « À toi » box. At rest it sits in its corner (bottom left); when it
// asks a question it hops (≈ 0.7 s, interface layer above the paper) to beside the box, stays
// for the answer and its reaction, then goes back to its corner as the tutor resumes. It never
// covers the box, the subtitle, the answer bar or the controls; beside the box first (right,
// then left), else above or below (phone, box at the edge); nowhere: it stays in its corner.
// It follows the box while the camera moves.
import { useEffect, useRef, type RefObject } from "react";

export interface Rect {
  x: number;
  y: number;
  w: number;
  h: number;
}
export type Side = "droite" | "gauche" | "dessus" | "dessous";
export interface Spot {
  x: number;
  y: number;
  side: Side;
}

export const GAP = 10; // between the box and Gribou
export const EDGE = 6; // kept from the edges of the screen
export const TRIP_MS = 700; // the hop from the corner to the box (and back)

export function overlaps(a: Rect, b: Rect): boolean {
  return a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
}

function inside(a: Rect, area: Rect): boolean {
  return a.x >= area.x + EDGE && a.y >= area.y + EDGE && a.x + a.w <= area.x + area.w - EDGE && a.y + a.h <= area.y + area.h - EDGE;
}

const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));

/** Where Gribou (a square of `size`) stands by the box `bubble`, inside `area`, clear of the
 * `hard` rectangles (subtitle, bar, controls) and, if it can, of the `soft` ones (the text on
 * the board). Beside first, then above, then below; null: no room (it stays in its corner). */
export function gribouSpot(bubble: Rect, size: number, area: Rect, hard: Rect[], soft: Rect[] = []): Spot | null {
  if (!overlaps(bubble, area)) return null; // the box is off screen
  const yMid = clamp(bubble.y + bubble.h / 2 - size / 2, area.y + EDGE, area.y + area.h - EDGE - size);
  const xEnd = clamp(bubble.x + bubble.w - size, area.x + EDGE, area.x + area.w - EDGE - size);
  const spots: Spot[] = [
    { side: "droite", x: bubble.x + bubble.w + GAP, y: yMid },
    { side: "gauche", x: bubble.x - GAP - size, y: yMid },
    { side: "dessus", x: xEnd, y: bubble.y - GAP - size },
    { side: "dessous", x: xEnd, y: bubble.y + bubble.h + GAP },
  ];
  const fits = (s: Spot, avoid: Rect[]) => {
    const r = { x: s.x, y: s.y, w: size, h: size };
    return inside(r, area) && !overlaps(r, bubble) && avoid.every((a) => !overlaps(r, a));
  };
  return spots.find((s) => fits(s, [...hard, ...soft])) ?? spots.find((s) => fits(s, hard)) ?? null;
}

/** The interface Gribou never covers (its own subtitle included). */
export const HARD = [".subtitle", ".gribou-subtitle", ".answer-bar", ".chrome-pill", ".lesson-controls", ".setting-notice", ".follow-btn", ".resume-card"];

export function rectIn(el: Element, origin: DOMRect): Rect {
  const r = el.getBoundingClientRect();
  return { x: r.left - origin.left, y: r.top - origin.top, w: r.width, h: r.height };
}

/** Top left of Gribou's square of `size` (scaled from its bottom left) when it is in its corner. */
export function homeOf(el: HTMLElement, size: number): { x: number; y: number } {
  return { x: el.offsetLeft, y: el.offsetTop + el.offsetHeight - size };
}

/** One visit (or the way back, `stepId` null): moves the DOM node, no React state. */
function visit(el: HTMLElement, stepId: string | null, trip: number, at: { current: { x: number; y: number } | null }): (() => void) | undefined {
  if (!stepId) {
    if (!at.current) return;
    at.current = null;
    el.style.transition = `translate ${trip}ms ease-in-out`;
    el.style.translate = "";
    el.dataset.trip = "1";
    const t = window.setTimeout(() => delete el.dataset.trip, trip);
    return () => window.clearTimeout(t);
  }
  const parent = el.offsetParent as HTMLElement | null;
  if (!parent) return;
  let raf = 0;
  let arrived = false;
  const started = performance.now();
  const tick = () => {
    raf = window.requestAnimationFrame(tick);
    const box = parent.querySelector(`[data-el="ask:${CSS.escape(stepId)}"] > rect`);
    if (!box) return;
    const origin = parent.getBoundingClientRect();
    const size = el.offsetWidth * (el.dataset.big === "1" ? 1.4 : 1.15); // a bit bigger when it asks, sometimes more (SG1)
    const hard = HARD.flatMap((sel) => [...parent.querySelectorAll(sel)]).filter((n) => n !== el && !el.contains(n)).map((n) => rectIn(n, origin));
    const soft = [...parent.querySelectorAll("[data-el]")].filter((n) => !n.getAttribute("data-el")?.startsWith("ask:")).map((n) => rectIn(n, origin));
    const area = { x: 0, y: 0, w: origin.width, h: origin.height };
    const spot = gribouSpot(rectIn(box, origin), size, area, hard, soft);
    const home = homeOf(el, size);
    const next = spot ? { x: spot.x - home.x, y: spot.y - home.y } : { x: 0, y: 0 };
    if (!arrived) {
      arrived = true;
      el.style.transition = `translate ${trip}ms ease-in-out`;
      el.dataset.trip = "1";
      el.dataset.side = spot?.side ?? "coin";
    } else if (performance.now() - started > trip) {
      el.style.transition = "none"; // follows the camera frame by frame
      delete el.dataset.trip;
    }
    if (at.current && Math.abs(at.current.x - next.x) < 0.5 && Math.abs(at.current.y - next.y) < 0.5) return;
    at.current = next;
    el.style.translate = `${Math.round(next.x)}px ${Math.round(next.y)}px`;
    el.dataset.side = spot?.side ?? "coin";
  };
  tick();
  return () => window.cancelAnimationFrame(raf);
}

/** Moves Gribou (`gribou`, positioned in its offset parent) to the « À toi » box of `stepId`
 * and follows it while the camera moves; `stepId` null: back to its corner. The move uses the
 * CSS `translate` property (its `transform` stays for the « ask » scale). */
export function useGribouVisit(gribou: RefObject<HTMLElement | null>, stepId: string | null, reduced: boolean): void {
  const at = useRef<{ x: number; y: number } | null>(null);
  useEffect(() => {
    const el = gribou.current;
    return el ? visit(el, stepId, reduced ? 0 : TRIP_MS, at) : undefined;
  }, [gribou, stepId, reduced]);
}
