"use client";
// Plays a prepared scenario beat by beat: play / pause, previous / next beat, restart, speed.
// A question waits for the student: a choice is corrected locally, "Montrer la solution"
// plays its solution beats, "Continuer" goes on without them.
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";

import type { Scenario } from "@/lib/scenario/types";

import { Board, type ChoiceResult, type Theme } from "./Board";
import type { BoxIssue } from "./check";
import type { Prepared } from "./prepared";
import { checkChoice } from "./qcm";
import { stateAt, type Position } from "./state";
import { buildLesson, nextSegment, prevSegment, READING_CPS } from "./timing";
import type { BoardFont } from "./text";

import { SPEEDS } from "./speeds";

export interface PlayerProps {
  prepared: Prepared & { scenario: Scenario };
  theme: Theme;
  font: BoardFont;
  dev?: boolean;
  speeds?: number[]; // the dev page adds a test speed
  pauseAtStepEnd?: boolean; // the end-to-end test takes a capture at the end of each step
  initialSpeed?: number;
  autoplay?: boolean;
  onIssues?: (issues: BoxIssue[], checked: string[]) => void;
}

export function Player(props: PlayerProps) {
  const { prepared, theme, font, dev, speeds = SPEEDS, pauseAtStepEnd, onIssues } = props;
  const scenario = prepared.scenario;
  const lesson = useMemo(() => buildLesson(scenario, READING_CPS), [scenario]);
  const [pos, setPos] = useState<Position>({ seg: 0, t: 0 });
  const [playing, setPlaying] = useState(!!props.autoplay);
  const [speed, setSpeed] = useState(props.initialSpeed ?? 1);
  const [shown, setShown] = useState<Set<string>>(new Set());
  const [decided, setDecided] = useState<Set<string>>(new Set());
  const [choices, setChoices] = useState<Record<string, ChoiceResult>>({});
  const [noteOverride, setNoteOverride] = useState<Record<string, boolean>>({});
  const [shifts, setShifts] = useState<Record<string, [number, number]>>({});
  const [ended, setEnded] = useState(false);
  const [stepPause, setStepPause] = useState(false);

  const seg = lesson[pos.seg];
  const waiting = seg.kind === "ask" && pos.t >= seg.dur && !decided.has(seg.stepId);

  // Clock: requestAnimationFrame while playing.
  const posRef = useRef(pos);
  useLayoutEffect(() => {
    posRef.current = pos;
  });
  useEffect(() => {
    if (!playing || waiting || ended || stepPause) return;
    let raf = 0;
    let last = performance.now();
    const tick = (now: number) => {
      const dt = ((now - last) / 1000) * speed;
      last = now;
      let { seg: i, t } = posRef.current;
      t += dt;
      let stop: "ask" | "end" | "step" | null = null;
      while (t >= lesson[i].dur) {
        const cur = lesson[i];
        if (cur.kind === "ask" && !decided.has(cur.stepId)) {
          t = cur.dur;
          stop = "ask";
          break;
        }
        const next = nextSegment(lesson, i, shown);
        if (next < 0) {
          t = cur.dur;
          stop = "end";
          break;
        }
        if (pauseAtStepEnd && lesson[next].step !== cur.step) {
          t = cur.dur;
          stop = "step";
          break;
        }
        t -= cur.dur;
        i = next;
      }
      setPos({ seg: i, t });
      if (stop === "end") {
        setEnded(true);
        setPlaying(false);
      } else if (stop === "step") setStepPause(true);
      else if (stop !== "ask") raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [playing, waiting, ended, stepPause, speed, lesson, shown, decided, pauseAtStepEnd]);

  const state = useMemo(() => stateAt(scenario, lesson, pos, shown), [scenario, lesson, pos, shown]);

  // Sticky notes: unfolded while the beat that draws them is played (open: true), or on click.
  const openNotes = useMemo(() => {
    const out = new Set<string>();
    for (const e of state.els) {
      if (e.isAsk || (e.el as { type?: string }).type !== "note") continue;
      const auto = e.seg === pos.seg && (e.el as { open?: boolean }).open !== false && !ended;
      if (noteOverride[e.id] ?? auto) out.add(e.id);
    }
    return out;
  }, [state, pos.seg, noteOverride, ended]);

  const goTo = useCallback((seg: number) => {
    setPos({ seg, t: 0 });
    setEnded(false);
    setStepPause(false);
    setNoteOverride({});
  }, []);

  const restart = () => {
    setShown(new Set());
    setDecided(new Set());
    setChoices({});
    goTo(0);
    setPlaying(true);
  };
  const next = () => {
    const n = nextSegment(lesson, pos.seg, shown);
    if (n < 0) setPos({ seg: pos.seg, t: seg.dur });
    else goTo(n);
  };
  const prev = () => goTo(pos.t > 0.5 ? pos.seg : prevSegment(lesson, pos.seg, shown));
  const decide = (stepId: string, withSolution: boolean) => {
    const shownNext = withSolution ? new Set(shown).add(stepId) : shown;
    if (withSolution) setShown(shownNext);
    setDecided(new Set(decided).add(stepId));
    const n = nextSegment(lesson, pos.seg, shownNext);
    if (n < 0) {
      setEnded(true);
      setPlaying(false);
    } else goTo(n);
  };
  const onChoice = (stepId: string, index: number) => {
    const step = scenario.steps.find((s) => s.id === stepId);
    if (!step?.question || !waiting || seg.stepId !== stepId) return;
    setChoices({ ...choices, [stepId]: { index, correct: checkChoice(step.question, index) === true } });
  };
  const onShift = useCallback((id: string, d: [number, number]) => setShifts((s) => ({ ...s, [id]: d })), []);
  const result = choices[seg.stepId];
  const status = ended ? "ended" : waiting ? "waiting" : stepPause ? "step-end" : playing ? "playing" : "paused";

  return (
    <div className="player" data-status={status} data-seg={pos.seg} data-step={seg.stepId}>
      <Board prepared={prepared} state={state} theme={theme} font={font} dev={dev} openNotes={openNotes}
        onToggleNote={(id) => setNoteOverride({ ...noteOverride, [id]: !openNotes.has(id) })}
        onChoice={onChoice} choices={choices} onIssues={onIssues} shifts={shifts} onShift={onShift} />
      <div className="controls">
        <button onClick={restart}>Recommencer</button>
        <button onClick={prev} aria-label="Temps précédent">◀ Temps</button>
        {stepPause ? (
          <button data-action="resume" onClick={() => { setStepPause(false); next(); setPlaying(true); }}>Étape suivante</button>
        ) : (
          <button data-action="play" onClick={() => (ended ? restart() : setPlaying(!playing))}>
            {playing && !ended ? "Pause" : "Lecture"}
          </button>
        )}
        <button onClick={next} aria-label="Temps suivant">Temps ▶</button>
        <label>
          Vitesse{" "}
          <select value={speed} onChange={(e) => setSpeed(Number(e.target.value))} aria-label="Vitesse">
            {speeds.map((s) => <option key={s} value={s}>{s.toString().replace(".", ",")}×</option>)}
          </select>
        </label>
        <span className="where">
          Étape {seg.stepId} · {seg.kind === "solution" ? `solution ${seg.index + 1}` : seg.kind === "ask" ? "question" : `temps ${seg.index + 1}`}
          {ended ? " · fin" : ""}
        </span>
      </div>
      {waiting && (
        <div className="ask-actions">
          {result && <span className={result.correct ? "ok" : "ko"}>{result.correct ? "Juste !" : "Pas tout à fait."}</span>}
          <button data-action="solution" onClick={() => decide(seg.stepId, true)}>Montrer la solution</button>
          <button data-action="continue" onClick={() => decide(seg.stepId, false)}>Continuer</button>
        </div>
      )}
    </div>
  );
}
