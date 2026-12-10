// SG1: Gribou animated. In the lesson it is hidden at rest; it comes for its questions and
// reactions (S12b, S13h: unchanged), and on its own, in the browser only (no model, no voice):
//  - a peek: its head leans in from an edge between two sentences, looks at the board, leaves;
//  - walk and show: it walks to beside an element the tutor highlights, points at it, leaves;
//  - waiting (« Je prépare la suite… »): it thinks, draws in the air or taps its foot;
//  - circling: it follows the tip of a loop or a box being traced, felt pen in hand.
// It never covers the text on the board, the subtitle, the answer bar nor the pills (no free
// place: it does not come). Reduced motion: no peek, walk nor circling; still poses only.
import { useEffect, useRef, useState, type RefObject } from "react";
import { EDGE, HARD, gribouSpot, homeOf, overlaps, rectIn, type Rect, type Side } from "./gribou-place";
import { scaleOfAct } from "./gribou-size";

export type GribouLevel = "anime" | "discret" | "cache";
export const GRIBOU_LEVELS: { key: GribouLevel; label: string }[] = [
  { key: "anime", label: "Animé" },
  { key: "discret", label: "Discret" },
  { key: "cache", label: "Caché" },
];
export type Act = "peek" | "walk" | "circle" | "wait";
export type Pose = "" | "peek" | "walk" | "point" | "pen" | "think" | "draw" | "tap" | "clap" | "scratch";

export const PEEK_FIRST_S: [number, number] = [20, 35]; // the first one, into the lesson
export const PEEK_EVERY_S: [number, number] = [60, 120]; // then one every 1 to 2 min at most
export const PEEK_MS = 2600; // in, a look at the board, out
export const PEEK_IN_MS = 450;
export const PEEK_SHOWN = 0.72; // share of Gribou past a side edge (its head and eyes)
export const PEEK_SHOWN_BAS = 0.58; // G2: past the bottom edge: the top of its head and its eyes
export const WALK_GAP_S = 25; // between two walks
export const WALK_HOLD_MS = 1500; // it points
export const WAIT_AFTER_MS = 1200; // a wait shorter than this: it does not come
export const SCALE = 1.15;
export const SCALE_BIG = 1.4; // « parfois un peu plus gros »

/** What each level lets Gribou do on its own. Its questions and reactions come at every level
 * but « caché » (then its voice and its subtitle only). */
export function allows(level: GribouLevel, reduced: boolean, act: Act): boolean {
  if (level === "cache") return false;
  if (act === "wait") return true; // a still pose with reduced motion (CSS)
  return level === "anime" && !reduced;
}

/** When the next peek may come (s), `rand` in [0, 1). */
export function nextPeekAt(now: number, rand: number, first = false): number {
  const [lo, hi] = first ? PEEK_FIRST_S : PEEK_EVERY_S;
  return now + lo + rand * (hi - lo);
}

/** A peek only when it is due, between two sentences, never while a formula is written, and
 * never while Gribou is busy (a question, a reaction, another act) or the student speaks. */
export function mayPeek(s: { level: GribouLevel; reduced: boolean; now: number; dueAt: number | null; betweenSentences: boolean; writesFormula: boolean; busy: boolean }): boolean {
  return allows(s.level, s.reduced, "peek") && s.dueAt !== null && s.now >= s.dueAt && s.betweenSentences && !s.writesFormula && !s.busy;
}

export function mayWalk(s: { level: GribouLevel; reduced: boolean; now: number; lastAt: number | null; busy: boolean }): boolean {
  return allows(s.level, s.reduced, "walk") && !s.busy && (s.lastAt === null || s.now - s.lastAt >= WALK_GAP_S);
}

/** Circling with the felt pen: once per step at most. */
export function mayCircle(s: { level: GribouLevel; reduced: boolean; busy: boolean; stepId: string; done: ReadonlySet<string> }): boolean {
  return allows(s.level, s.reduced, "circle") && !s.busy && !!s.stepId && !s.done.has(s.stepId);
}

/** One appearance in three is bigger. */
export function isBig(n: number): boolean {
  return n % 3 === 1;
}

/** G2: while it waits (a short wait), it scratches its head, thinking (SG1: three poses). */
export function waitPose(n: number): Pose {
  void n;
  return "scratch";
}

export interface Peek {
  x: number; // of Gribou's square once leant in
  y: number;
  edge: "gauche" | "droite" | "bas";
  from: number; // its x when out of the screen (« bas »: its y)
}

/** G2: Gribou, big, rises from the bottom edge: only the top of its head and its eyes show,
 * at a place along the edge where the part that shows covers nothing (`avoid`: the interface
 * but the bar of the controls, which spans the whole width, and everything written). Its
 * corner (bottom left) first, then along the edge; nowhere: null (a side edge). */
export function bottomPeekSpot(area: Rect, size: number, avoid: Rect[]): Peek | null {
  const shown = size * PEEK_SHOWN_BAS;
  const y = area.y + area.h - shown;
  const xs = [EDGE, 0.12, 0.25, 0.7, 0.82].map((k) => (k < 1 ? area.x + k * area.w : area.x + k));
  xs.push(area.x + area.w - size - EDGE);
  for (const x of xs) {
    if (x < area.x || x + size > area.x + area.w) continue;
    const seen: Rect = { x, y, w: size, h: shown };
    if (avoid.some((a) => overlaps(seen, a))) continue;
    return { edge: "bas", x, y, from: area.y + area.h + 4 };
  }
  return null;
}

/** Where Gribou's head leans in: the left or the right edge (`first`), at a height where the
 * part that shows covers nothing (`avoid`: the interface and everything written on the board). */
export function peekSpot(area: Rect, size: number, avoid: Rect[], first: "gauche" | "droite" = "gauche"): Peek | null {
  const shown = size * PEEK_SHOWN;
  const edges: Peek["edge"][] = first === "gauche" ? ["gauche", "droite"] : ["droite", "gauche"];
  for (const edge of edges) {
    for (const k of [0.42, 0.3, 0.55, 0.2, 0.66]) {
      const y = area.y + k * area.h - size / 2;
      const seen: Rect = { x: edge === "gauche" ? area.x : area.x + area.w - shown, y, w: shown, h: size };
      if (y < area.y + EDGE || y + size > area.y + area.h - EDGE) continue;
      if (avoid.some((a) => overlaps(seen, a))) continue;
      return edge === "gauche"
        ? { edge, x: area.x + shown - size, y, from: area.x - size - 4 }
        : { edge, x: area.x + area.w - shown, y, from: area.x + area.w + 4 };
    }
  }
  return null;
}

/** Beside an element shown by the tutor, clear of the interface and of everything written
 * (no such place: it does not walk). */
export function walkSpot(target: Rect, size: number, area: Rect, avoid: Rect[]): { x: number; y: number; side: Side } | null {
  const cx = target.x + target.w / 2;
  const cy = target.y + target.h / 2;
  // the element itself (and the figure it is a part of) is what it points at, not an obstacle
  const others = avoid.filter((r) => !(cx >= r.x && cx <= r.x + r.w && cy >= r.y && cy <= r.y + r.h));
  return gribouSpot(target, size, area, others);
}

/** Where Gribou stands while a loop is traced: beside it (then above, below), its felt towards
 * it, clear of the interface and of every written piece (`ink`: lines of text and formulas)
 * but the circled one; no such place: it does not come. */
export function circleSpot(loop: Rect, size: number, area: Rect, hard: Rect[], ink: Rect[]): { x: number; y: number; side: Side } | null {
  const cx = loop.x + loop.w / 2;
  const cy = loop.y + loop.h / 2;
  const others = ink.filter((r) => !(cx >= r.x && cx <= r.x + r.w && cy >= r.y && cy <= r.y + r.h));
  return gribouSpot(loop, size, area, [...hard, ...others]);
}

export interface ActsInput {
  level: GribouLevel;
  reduced: boolean;
  on: boolean; // the notebook lesson is started and plays
  busy: boolean; // a question, a reaction, the student's turn: Gribou's own acts stop
  seg: number; // the sentence in progress (a change: between two sentences)
  time: number; // lesson time (s at 1x): the peeks and walks are spaced on it
  writesFormula: boolean;
  shown: string; // id of an element already on the board the tutor shows now, or ""
  tracing: string; // key of a loop or a box being traced now, or ""
  stepId: string;
  waiting: boolean; // « Je prépare la suite… »
}
export interface ActNow {
  act: Act;
  pose: Pose;
  flip: boolean;
  look: -1 | 0 | 1;
}

function rects(parent: HTMLElement, el: HTMLElement, origin: DOMRect, selectors: string[]): Rect[] {
  return selectors.flatMap((sel) => [...parent.querySelectorAll(sel)]).filter((n) => n !== el && !el.contains(n)).map((n) => rectIn(n, origin)).filter((r) => r.w > 0 && r.h > 0);
}

/** One style of Gribou's node ("" removes it), or its `data-edge`. */
function put(el: HTMLElement, key: "transition" | "translate" | "opacity" | "--g-scale" | "data-edge", value: string): void {
  if (key === "data-edge") el.setAttribute(key, value);
  else if (value) el.style.setProperty(key, value);
  else el.style.removeProperty(key);
}

const WRITTEN = ["[data-el]", "[data-mark]", ".visualizing"];
// G2: along the bottom edge, the interface by what really shows: the subtitles' pills (their
// rows span the whole width), never the bar of the controls (it does too)
const BOTTOM_HARD = [...HARD.filter((h) => ![".lesson-controls", ".subtitle", ".gribou-subtitle"].includes(h)), ".subtitle .pill"];
const INK = ["[data-el] text", "[data-el] svg", "[data-el] foreignObject"];

/** Drives Gribou's own acts on its DOM node (the CSS `translate`, like its visits). */
export function useGribouActs(gribou: RefObject<HTMLElement | null>, input: ActsInput): ActNow | null {
  const [now, setNow] = useState<ActNow | null>(null);
  const o = useRef(input);
  const stop = useRef<(() => void) | null>(null);
  const dueAt = useRef<number | null>(null);
  const walkedAt = useRef<number | null>(null);
  const circled = useRef(new Set<string>());
  const count = useRef(0);
  const running = useRef(false);
  const kind = useRef<Act | null>(null);
  useEffect(() => {
    o.current = input;
  });

  const end = () => {
    stop.current?.();
    stop.current = null;
    running.current = false;
    const el = gribou.current;
    if (el) {
      put(el, "transition", "");
      put(el, "translate", "");
      put(el, "--g-scale", "");
      put(el, "opacity", "");
    }
    setNow(null);
  };
  const begin = (el: HTMLElement, act: Act) => {
    running.current = true;
    kind.current = act;
    count.current++;
    const k = scaleOfAct(act); // G2: big for a peek, medium for a wait, small otherwise
    put(el, "--g-scale", String(k));
    return el.offsetWidth * k;
  };
  const seconds = () => o.current.time;
  const state = () => ({ level: o.current.level, reduced: o.current.reduced, busy: o.current.busy || running.current || !o.current.on });

  // anything of its own stops when Gribou is needed (a question, a reaction) or the lesson stops
  useEffect(() => {
    if (running.current && (input.busy || input.level === "cache" || (!input.on && kind.current !== "wait"))) end();
  }); // eslint-disable-line react-hooks/exhaustive-deps -- checked at every render
  useEffect(() => () => stop.current?.(), []);

  // 1. a peek, between two sentences
  useEffect(() => {
    const el = gribou.current;
    const parent = el?.offsetParent as HTMLElement | null;
    if (!el || !parent || !o.current.on) return;
    const t = seconds();
    if (dueAt.current === null) {
      dueAt.current = nextPeekAt(t, Math.random(), true);
      return;
    }
    if (!mayPeek({ ...state(), now: t, dueAt: dueAt.current, betweenSentences: true, writesFormula: o.current.writesFormula })) return;
    const origin = parent.getBoundingClientRect();
    const area = { x: 0, y: 0, w: origin.width, h: origin.height };
    const size = begin(el, "peek");
    const written = rects(parent, el, origin, WRITTEN);
    const spot = bottomPeekSpot(area, size, [...rects(parent, el, origin, BOTTOM_HARD), ...written])
      ?? peekSpot(area, size, [...rects(parent, el, origin, HARD), ...written], Math.random() < 0.5 ? "gauche" : "droite");
    if (!spot) {
      count.current--;
      end(); // eslint-disable-line react-hooks/set-state-in-effect -- no free edge now: at a next sentence
      return;
    }
    dueAt.current = nextPeekAt(t, Math.random());
    const home = homeOf(el, size);
    const bas = spot.edge === "bas";
    const at = (v: number) => (bas ? `${Math.round(spot.x - home.x)}px ${Math.round(v - home.y)}px` : `${Math.round(v - home.x)}px ${Math.round(spot.y - home.y)}px`);
    put(el, "transition", "none");
    put(el, "translate", at(spot.from));
    put(el, "data-edge", spot.edge);
    setNow({ act: "peek", pose: "peek", flip: false, look: spot.edge === "gauche" ? 1 : spot.edge === "droite" ? -1 : 0 });
    const timers = [
      window.setTimeout(() => {
        put(el, "transition", `translate ${PEEK_IN_MS}ms cubic-bezier(0.3, 1.4, 0.5, 1)`);
        put(el, "translate", at(bas ? spot.y : spot.x));
      }, 40),
      window.setTimeout(() => {
        put(el, "transition", `translate ${PEEK_IN_MS}ms ease-in`);
        put(el, "translate", at(spot.from));
      }, PEEK_MS - PEEK_IN_MS),
      window.setTimeout(end, PEEK_MS),
    ];
    stop.current = () => timers.forEach((x) => window.clearTimeout(x));
  }, [input.seg]); // eslint-disable-line react-hooks/exhaustive-deps -- at each new sentence only

  // 2. walk to an element the tutor shows, point at it, walk away
  useEffect(() => {
    const el = gribou.current;
    const parent = el?.offsetParent as HTMLElement | null;
    const id = input.shown;
    if (!el || !parent || !id) return;
    if (!mayWalk({ ...state(), now: seconds(), lastAt: walkedAt.current })) return;
    const size = begin(el, "walk");
    const home = homeOf(el, size);
    const t0 = performance.now();
    let raf = 0;
    let trip = 0;
    let from = 0;
    let phase: "wait" | "in" | "hold" | "out" = "wait";
    let last = "";
    let dead = false;
    const quit = () => {
      dead = true;
      window.cancelAnimationFrame(raf);
      end();
    };
    const tick = () => {
      if (dead) return;
      raf = window.requestAnimationFrame(tick);
      const t = performance.now() - t0;
      if (phase === "out") {
        if (t > WALK_GAP_MS + trip + WALK_HOLD_MS + trip) quit();
        return;
      }
      if (t < WALK_GAP_MS) return; // the camera glides to the element first
      const mark = parent.querySelector(`[data-highlight="${CSS.escape(id)}"], [data-pointed="${CSS.escape(id)}"]`) ?? parent.querySelector(`[data-el="${CSS.escape(id)}"]`);
      const origin = parent.getBoundingClientRect();
      const area = { x: 0, y: 0, w: origin.width, h: origin.height };
      const spot = mark ? walkSpot(rectIn(mark, origin), size, area, rects(parent, el, origin, [...HARD, ...WRITTEN])) : null;
      if (phase === "wait") {
        if (!spot) return quit(); // no place beside it: it does not come
        walkedAt.current = seconds();
        from = spot.x + size / 2 < area.w / 2 ? -size - 4 : area.w + 4;
        trip = Math.max(500, Math.min(900, Math.abs(spot.x - from) * 2.2));
        put(el, "transition", "none");
        put(el, "translate", `${Math.round(from - home.x)}px ${Math.round(spot.y - home.y)}px`);
        void el.offsetWidth; // the start is applied before the walk
        put(el, "transition", `translate ${trip}ms linear`);
        setNow({ act: "walk", pose: "walk", flip: from > spot.x, look: 0 });
        phase = "in";
      }
      if (phase === "in" && t > WALK_GAP_MS + trip) {
        phase = "hold";
        put(el, "transition", "none");
        // its felt arm is on its right: mirrored when the element is on its left
        setNow({ act: "walk", pose: "point", flip: spot?.side === "droite", look: 0 });
      }
      if (phase === "hold" && (t > WALK_GAP_MS + trip + WALK_HOLD_MS || !spot)) {
        phase = "out";
        put(el, "transition", `translate ${trip}ms linear`);
        put(el, "translate", `${Math.round(from - home.x)}px ${last.split(" ")[1] ?? "0px"}`);
        setNow({ act: "walk", pose: "walk", flip: from > 0, look: 0 });
        return;
      }
      if (!spot) return;
      const next = `${Math.round(spot.x - home.x)}px ${Math.round(spot.y - home.y)}px`;
      if (next !== last) put(el, "translate", last = next);
    };
    stop.current = () => {
      dead = true;
      window.cancelAnimationFrame(raf);
    };
    tick();
  }, [input.shown]); // eslint-disable-line react-hooks/exhaustive-deps -- when an element is shown

  // 4. a loop or a box is traced: Gribou traces it, felt pen in hand (once per step)
  useEffect(() => {
    const el = gribou.current;
    const parent = el?.offsetParent as HTMLElement | null;
    if (!el || !parent || !input.tracing) return;
    const stepId = o.current.stepId;
    if (!mayCircle({ ...state(), stepId, done: circled.current })) return;
    circled.current.add(stepId);
    const size = begin(el, "circle"); // G2: small beside the loop
    const home = homeOf(el, size);
    let raf = 0;
    let seen = false;
    let gone = 0;
    let dead = false;
    put(el, "transition", "none");
    const quit = () => {
      dead = true;
      window.cancelAnimationFrame(raf);
      end();
    };
    const tick = () => {
      if (dead) return;
      raf = window.requestAnimationFrame(tick);
      const path = parent.querySelector<SVGPathElement>('[data-mark="circle"] path[data-tip="path"], [data-mark="box"] path[data-tip="path"]');
      if (!path) {
        gone ||= performance.now();
        if (!seen || performance.now() - gone > 450) quit(); // a short look at its work, then away
        return;
      }
      if (seen) return;
      const origin = parent.getBoundingClientRect();
      const loop = rectIn(path, origin);
      const spot = circleSpot(loop, size, { x: 0, y: 0, w: origin.width, h: origin.height }, rects(parent, el, origin, HARD), rects(parent, el, origin, INK));
      if (!spot) return quit(); // no free place beside the loop: the trace goes on without it
      seen = true;
      put(el, "translate", `${Math.round(spot.x - home.x)}px ${Math.round(spot.y - home.y)}px`);
      setNow({ act: "circle", pose: "pen", flip: spot.side === "droite", look: 0 }); // its felt towards the loop
    };
    stop.current = () => {
      dead = true;
      window.cancelAnimationFrame(raf);
    };
    tick();
  }, [input.tracing]); // eslint-disable-line react-hooks/exhaustive-deps -- when a trace starts

  // 3. « Je prépare la suite… »: in its corner, it thinks, draws in the air or taps its foot
  useEffect(() => {
    const el = gribou.current;
    if (!el || !input.waiting) return;
    const since = performance.now();
    // it comes once the wait has lasted a little, after an act in progress if there is one
    const timer = window.setInterval(() => {
      if (performance.now() - since < WAIT_AFTER_MS || kind.current === "wait" && running.current) return;
      if (!allows(o.current.level, o.current.reduced, "wait") || o.current.busy || running.current) return;
      const pose = waitPose(count.current);
      begin(el, "wait");
      setNow({ act: "wait", pose, flip: false, look: 0 });
      stop.current = null;
    }, 300);
    return () => {
      window.clearInterval(timer);
      if (running.current && kind.current === "wait") end();
    };
  }, [input.waiting]); // eslint-disable-line react-hooks/exhaustive-deps -- while the wait lasts

  return now;
}

const WALK_GAP_MS = 350;
