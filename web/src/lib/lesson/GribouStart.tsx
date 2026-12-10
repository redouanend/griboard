// G2: the start screen of a lesson « au fil »: Gribou big in the middle of the board, drawing
// (its felt arm scribbles, a doodle grows beside it: an SVG drawing, never a spinner), and
// under it the bar of the real stages of the server (gribou-start.ts). It never takes a click.
// Once the programme starts, it fades away (≈ 0.45 s) and leaves nothing behind.
import { useEffect, useState } from "react";

import { GribouFigure } from "./GribouFigure";
import { currentNotch, type Notch } from "./gribou-start";

export const START_FADE_MS = 450;

export function GribouStart({ notches, shown, gone }: { notches: Notch[]; shown: boolean; gone: boolean }) {
  // once gone, kept for its fade, then removed
  const [faded, setFaded] = useState(false);
  useEffect(() => {
    if (!gone) return;
    const t = window.setTimeout(() => setFaded(true), START_FADE_MS);
    return () => window.clearTimeout(t);
  }, [gone]);
  if (faded || (!shown && !gone)) return null;
  const current = currentNotch(notches);
  return (
    <div className="gribou-start" data-testid="gribou-start" data-gone={gone ? "1" : undefined} aria-live="polite">
      <div className="gribou-start-scene" aria-hidden="true">
        <span className="gribou-start-figure" data-pose="draw">
          <GribouFigure mood="" pose="draw" />
        </span>
        <svg className="gribou-start-scribble" viewBox="0 0 120 60" aria-hidden="true">
          <path d="M6 44 q10 -30 20 -4 t20 -2 q6 -22 16 -6 t18 2 q8 -18 18 -4 t16 0" pathLength={1} />
        </svg>
      </div>
      <ol className="gribou-start-bar" data-testid="start-bar">
        {notches.map((n) => (
          <li key={n.key} data-notch={n.key} data-done={n.done ? "1" : undefined} data-current={n.key === current ? "1" : undefined}
            aria-current={n.key === current ? "step" : undefined}>
            <span className="gribou-start-track" />
            <span className="gribou-start-label">
              <span className="gribou-start-tick" aria-hidden="true">{n.done ? "✓" : ""}</span>
              {n.label}
            </span>
          </li>
        ))}
      </ol>
    </div>
  );
}
