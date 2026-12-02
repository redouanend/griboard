"use client";
// Plays a prepared scenario beat by beat: play / pause, previous / next beat, restart, speed.
// A question waits for the student: a choice is corrected locally, "Montrer la solution"
// plays its solution beats, "Continuer" goes on without them.
import type { Scenario } from "@/lib/scenario/types";

import { Board, type Theme } from "./Board";
import type { BoxIssue } from "./check";
import type { Prepared } from "./prepared";
import type { BoardFont } from "./text";
import { usePlayer, type Perf, type PlayerControl } from "./usePlayer";

import { SPEEDS } from "./speeds";

export type { Perf, PlayerControl } from "./usePlayer";

export interface PlayerProps {
  prepared: Prepared & { scenario: Scenario };
  theme: Theme;
  font: BoardFont;
  dev?: boolean;
  rough?: number; // hand-drawn intensity (0: off)
  speeds?: number[]; // the dev page adds a test speed
  pauseAtStepEnd?: boolean; // the end-to-end test takes a capture at the end of each step
  initialSpeed?: number;
  autoplay?: boolean;
  onIssues?: (issues: BoxIssue[], checked: string[]) => void;
  onPerf?: (perf: Perf) => void; // frames per second and time per frame, twice a second
  controlRef?: { current: PlayerControl | null }; // the dev page and the end-to-end test
}

export function Player(props: PlayerProps) {
  const { prepared, theme, font, dev, speeds = SPEEDS, pauseAtStepEnd, onIssues, onPerf, controlRef } = props;
  const p = usePlayer(prepared.scenario, { autoplay: props.autoplay, initialSpeed: props.initialSpeed, pauseAtStepEnd, onPerf, controlRef });
  const { seg, state, pos, playing, ended, stepPause, waiting, speed, choices } = p;
  const result = choices[seg.stepId];

  return (
    <div className="player" data-status={p.status} data-seg={pos.seg} data-step={seg.stepId} data-time={state.time.toFixed(3)}>
      <Board prepared={prepared} state={state} theme={theme} font={font} dev={dev} rough={props.rough} openNotes={p.openNotes}
        onToggleNote={p.toggleNote} subtitle
        onChoice={p.onChoice} choices={choices} onIssues={onIssues} shifts={p.shifts} onShift={p.onShift} probe={p.probe} />
      <div className="controls">
        <button onClick={p.restart}>Recommencer</button>
        <button onClick={p.prev} aria-label="Temps précédent">◀ Temps</button>
        {stepPause ? (
          <button data-action="resume" onClick={p.resume}>Étape suivante</button>
        ) : (
          <button data-action="play" onClick={p.togglePlay}>
            {playing && !ended ? "Pause" : "Lecture"}
          </button>
        )}
        <button onClick={p.next} aria-label="Temps suivant">Temps ▶</button>
        <label>
          Vitesse{" "}
          <select value={speed} onChange={(e) => p.setSpeed(Number(e.target.value))} aria-label="Vitesse">
            {speeds.map((s) => <option key={s} value={s}>{s.toString().replace(".", ",")}×</option>)}
          </select>
        </label>
        <span className="where">
          Étape {seg.stepId} · {seg.kind === "solution" ? `solution ${seg.index + 1}` : seg.kind === "ask" ? "question" : seg.kind === "transition" ? "plan" : `temps ${seg.index + 1}`}
          {ended ? " · fin" : ""}
        </span>
      </div>
      {waiting && (
        <div className="ask-actions">
          {result && <span className={result.correct ? "ok" : "ko"}>{result.correct ? "Juste !" : "Pas tout à fait."}</span>}
          <button data-action="solution" onClick={() => p.decide(seg.stepId, true)}>Montrer la solution</button>
          <button data-action="continue" onClick={() => p.decide(seg.stepId, false)}>Continuer</button>
        </div>
      )}
    </div>
  );
}
