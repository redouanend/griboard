"use client";
// SG2: the guided tour by Gribou on one page (the lesson or the home page). Gribou walks to each
// element of the page (SG1's walk and point poses), points at it, says its phrase (bubble and
// cached voice), then goes on by itself; « Suivant » goes on at once, « Arrêter » or Escape stops.
// After the lesson steps of a finished lesson, the tour goes on on the home page. Reduced
// motion: Gribou appears beside the element, without walking.
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type CSSProperties } from "react";

import { GribouFigure } from "@/lib/lesson/GribouFigure";
import { Speaker } from "@/lib/lesson/gribou";
import type { Pose } from "@/lib/lesson/gribou-anim";
import { EDGE, gribouSpot, type Rect } from "@/lib/lesson/gribou-place";
import { loadSettings } from "@/lib/lesson/settings";

import {
  AFTER_MS, bubbleSpot, LAST, keepVisite, loadTexts, nextPresent, onStart, openFor, phraseUrl, readMs, stepsOf, SUITE_KEY, tellRunning,
  type VisitePage, type VisiteStep, type VisiteTexts,
} from "./visite-steps";
import "./visite.css";

const SIZE = 64; // Gribou's square on screen
const BUBBLE_W = 290;
const BUBBLE_H = 110; // about: two lines and the buttons
const OPEN_MS = 180; // a menu opened: its items are laid out

interface Run {
  steps: VisiteStep[];
  i: number;
  texts: VisiteTexts;
}
interface Shown {
  id: string;
  text: string;
  pose: Pose;
  flip: boolean;
  ring: Rect | null;
  bubble: CSSProperties;
}

/** The first element of the page with `data-visite="<id>"` that is laid out and on screen. */
export function findTarget(id: string): HTMLElement | null {
  for (const el of document.querySelectorAll<HTMLElement>(`[data-visite="${CSS.escape(id)}"]`)) {
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) continue;
    if (r.right <= 0 || r.bottom <= 0 || r.left >= window.innerWidth || r.top >= window.innerHeight) continue;
    if (el.closest("[hidden]") || getComputedStyle(el).visibility === "hidden") continue;
    return el;
  }
  return null;
}

/** B0g (test of 10/12): the page still moves while the title of the home page is written with
 * the felt pen (the modes went down under it): measured once it is written (5 s at most). */
export const STILL_SELECTOR = '[data-testid="home-title"][data-written="0"]';
export const STILL_MAX_MS = 5000;
const FOLLOW_MS = 250;

/** The frame around the element (its box, 6 px out). */
export function ringOf(target: HTMLElement): Rect {
  const r = target.getBoundingClientRect();
  return { x: r.left - 6, y: r.top - 6, w: r.width + 12, h: r.height + 12 };
}

const reducedMotion = () => typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

export function Visite({ page, ended = false }: { page: VisitePage; ended?: boolean }) {
  const router = useRouter();
  const [run, setRun] = useState<Run | null>(null);
  const [shown, setShown] = useState<Shown | null>(null);
  const gribou = useRef<HTMLDivElement>(null);
  const at = useRef<{ x: number; y: number } | null>(null); // where Gribou stands (null: off screen)
  const speaker = useRef<Speaker | null>(null);
  const endedNow = useRef(ended);
  useEffect(() => {
    endedNow.current = ended;
  });

  const finish = (seen: boolean) => {
    speaker.current?.stop();
    at.current = null;
    setRun(null);
    setShown(null);
    tellRunning(false);
    if (seen) keepVisite(window.localStorage, { faite: true });
  };
  const begin = async () => {
    const texts = await loadTexts();
    if (!texts) return; // no texts (API out of reach): no tour
    at.current = null;
    setShown(null);
    setRun({ steps: stepsOf(page), i: 0, texts });
    tellRunning(true);
  };
  const next = () => setRun((r) => (r ? { ...r, i: r.i + 1 } : r));
  const stop = () => {
    window.sessionStorage.removeItem(SUITE_KEY);
    finish(false);
  };

  // started by the end card or the menu « ⋯ »; on the home page, the rest of a tour begun in a lesson
  useEffect(() => onStart(() => void begin()), []); // eslint-disable-line react-hooks/exhaustive-deps -- once
  useEffect(() => {
    if (page !== "accueil" || !window.sessionStorage.getItem(SUITE_KEY)) return;
    window.sessionStorage.removeItem(SUITE_KEY);
    void begin(); // eslint-disable-line react-hooks/set-state-in-effect -- its state is set after the texts are fetched
  }, []); // eslint-disable-line react-hooks/exhaustive-deps -- once, at the arrival on the page
  useEffect(() => () => speaker.current?.stop(), []);

  // Escape stops the tour (before the menu, the focus mode or the end card hear it)
  useEffect(() => {
    if (!run) return;
    const key = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      e.preventDefault();
      e.stopImmediatePropagation();
      stop();
    };
    window.addEventListener("keydown", key, true);
    return () => window.removeEventListener("keydown", key, true);
  }, [run !== null]); // eslint-disable-line react-hooks/exhaustive-deps -- while it runs

  // one step: open what it needs, find its element (absent: skipped), walk, point, say, go on
  useEffect(() => {
    if (!run) return;
    let dead = false;
    const timers: number[] = [];
    const wait = (ms: number) => new Promise<void>((ok) => timers.push(window.setTimeout(ok, ms)));
    const opened = run.steps[run.i]?.opens;

    const say = async (id: string) => {
      const text = run.texts[id] ?? "";
      if (!text) return;
      setShown((s) => (s ? { ...s, id, text } : s));
      let heard = false;
      if (loadSettings(window.localStorage).voice) {
        speaker.current ??= new Speaker(new Audio());
        const said = await fetch(phraseUrl(id)).then((r) => (r.ok ? r.json() : null)).catch(() => null) as { url?: string | null } | null;
        if (dead) return;
        if (said?.url) heard = await speaker.current.play(said.url);
      }
      if (dead) return;
      if (!heard) await wait(readMs(text));
      await wait(AFTER_MS);
    };

    const walkTo = async (target: HTMLElement, id: string) => {
      const el = gribou.current;
      if (!el) return;
      const r = target.getBoundingClientRect();
      const box: Rect = { x: r.left, y: r.top, w: r.width, h: r.height };
      const area: Rect = { x: 0, y: 0, w: window.innerWidth, h: window.innerHeight };
      // beside the element, and if it can, clear of its neighbours (the other buttons of its bar)
      const near = target.parentElement?.getBoundingClientRect();
      const soft = near ? [{ x: near.left, y: near.top, w: near.width, h: near.height }] : [];
      const spot = gribouSpot(box, SIZE, area, [], soft) ?? { x: EDGE, y: area.h - SIZE - EDGE, side: "droite" as const };
      const still = reducedMotion();
      const from = at.current ?? { x: -SIZE - 4, y: spot.y };
      const trip = still ? 0 : Math.max(500, Math.min(1400, Math.hypot(spot.x - from.x, spot.y - from.y) * 1.6));
      const b = bubbleSpot({ x: spot.x, y: spot.y, w: SIZE, h: SIZE }, box, area, BUBBLE_W, BUBBLE_H);
      const bubble: CSSProperties = { left: Math.round(b.x), top: Math.round(b.y) };
      const ring = ringOf(target);
      // its felt arm is on its right: mirrored when the element is on its left (as in SG1)
      const pointing = { pose: "point" as Pose, flip: spot.side === "droite" };
      el.style.transition = "none";
      el.style.translate = `${Math.round(from.x)}px ${Math.round(from.y)}px`;
      void el.offsetWidth; // the start is applied before the walk
      at.current = { x: spot.x, y: spot.y };
      if (trip) {
        setShown({ id, text: "", pose: "walk", flip: spot.x < from.x, ring, bubble });
        el.style.transition = `translate ${Math.round(trip)}ms linear`;
        el.style.translate = `${Math.round(spot.x)}px ${Math.round(spot.y)}px`;
        await wait(trip);
        if (dead) return;
        setShown((s) => (s ? { ...s, ...pointing } : s));
      } else {
        el.style.translate = `${Math.round(spot.x)}px ${Math.round(spot.y)}px`;
        setShown({ id, text: "", ...pointing, ring, bubble });
      }
    };

    void (async () => {
      await wait(0);
      if (dead) return;
      const step = run.steps[run.i];
      if (!step) {
        // the steps of this page are done: on to the home page after a finished lesson
        if (page === "lecon" && endedNow.current) {
          window.sessionStorage.setItem(SUITE_KEY, "1");
          finish(false);
          router.push("/");
          return;
        }
        setShown((s) => (s ? { ...s, id: LAST, pose: "", ring: null } : { id: LAST, text: "", pose: "", flip: false, ring: null, bubble: { left: 16, top: window.innerHeight - SIZE - 26 - BUBBLE_H } }));
        if (!at.current && gribou.current) {
          at.current = { x: 16, y: window.innerHeight - SIZE - 16 };
          gribou.current.style.translate = `${at.current.x}px ${at.current.y}px`;
        }
        await say(LAST);
        if (!dead) finish(true);
        return;
      }
      if (step.opens) {
        openFor(step.opens, true);
        await wait(OPEN_MS);
        if (dead) return;
      }
      // B0g: the layout settled (the title of the home page written) before anything is measured
      for (let t = 0; t < STILL_MAX_MS && document.querySelector(STILL_SELECTOR); t += 100) {
        await wait(100);
        if (dead) return;
      }
      const target = findTarget(step.id);
      if (!target) {
        if (step.opens) openFor(step.opens, false);
        // not there (narrow screen, nothing drawn): skipped, and the next ones not there either
        // (a step that opens something is tried: its element comes once opened)
        const i = nextPresent(run.steps, run.i + 1, (s) => !!s.opens || !!findTarget(s.id));
        setRun((r) => (r ? { ...r, i: i < 0 ? r.steps.length : i } : r));
        return;
      }
      await walkTo(target, step.id);
      if (dead) return;
      // B0g: the frame follows its element if the page moves (a late font, a resize, a scroll)
      const follow = window.setInterval(() => {
        const next = ringOf(target);
        setShown((s) => {
          const r = s?.ring;
          if (!s || !r || s.id !== step.id) return s;
          const same = Math.abs(r.x - next.x) < 1 && Math.abs(r.y - next.y) < 1 && Math.abs(r.w - next.w) < 1 && Math.abs(r.h - next.h) < 1;
          return same ? s : { ...s, ring: next };
        });
      }, FOLLOW_MS);
      timers.push(follow);
      await say(step.id);
      if (dead) return;
      if (step.opens) openFor(step.opens, false);
      next();
    })();
    return () => {
      dead = true;
      timers.forEach((t) => { window.clearTimeout(t); window.clearInterval(t); });
      speaker.current?.stop();
      if (opened) openFor(opened, false);
    };
  }, [run]); // eslint-disable-line react-hooks/exhaustive-deps -- one run per step

  if (!run) return null;
  const ring = shown?.ring;
  return (
    <div className="visite" data-testid="visite" data-etape={shown?.id ?? ""}>
      {ring && <div className="visite-ring" aria-hidden="true" style={{ left: ring.x, top: ring.y, width: ring.w, height: ring.h }} />}
      <div ref={gribou} className="visite-gribou" data-testid="visite-gribou" data-pose={shown?.pose || undefined} data-flip={shown?.flip ? "1" : "0"}
        data-placed={shown ? "1" : "0"}>
        <GribouFigure mood={shown?.id === LAST ? "happy" : ""} pose={shown?.pose ?? ""} />
      </div>
      {shown && shown.text && (
        <div className="visite-bubble" role="dialog" aria-label="Visite guidée" aria-live="polite" style={shown.bubble} data-testid="visite-bubble">
          <p>{shown.text}</p>
          <div className="visite-actions">
            {shown.id !== LAST && (
              <button type="button" className="visite-next" data-action="visite-next" onClick={() => {
                speaker.current?.stop();
                next();
              }}>Suivant</button>
            )}
            <button type="button" className="visite-stop" data-action="visite-stop" onClick={shown.id === LAST ? () => finish(true) : stop}>
              {shown.id === LAST ? "Fermer" : "Arrêter"}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
