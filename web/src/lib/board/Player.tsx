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
import { advance, buildLesson, nextSegment, prevSegment, READING_CPS } from "./timing";
import { buildTracks, lessonTime, probeTimes } from "./vars";
import type { BoardFont } from "./text";

import { SPEEDS } from "./speeds";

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

export interface Perf {
  fps: number;
  frameMs: number; // mean time to compute and render a frame (ms)
  worstMs: number; // longest interval between two frames (ms)
}

export interface PlayerControl {
  /** Pause at lesson time `time` (seconds at 1x, played segments only). */
  seekTime: (time: number) => void;
  segments: () => { step: string; kind: string; index: number; start: number; dur: number }[];
  motions: () => { var: string; t0: number; t1: number }[];
  play: () => void;
}

export function Player(props: PlayerProps) {
  const { prepared, theme, font, dev, speeds = SPEEDS, pauseAtStepEnd, onIssues, onPerf, controlRef } = props;
  const { autoplay, initialSpeed } = props;
  const scenario = prepared.scenario;
  const lesson = useMemo(() => buildLesson(scenario, READING_CPS), [scenario]);
  const [pos, setPos] = useState<Position>({ seg: 0, t: 0 });
  const [playing, setPlaying] = useState(!!autoplay);
  const [speed, setSpeed] = useState(initialSpeed ?? 1);
  const [shown, setShown] = useState<Set<string>>(new Set());
  const [decided, setDecided] = useState<Set<string>>(new Set());
  const [choices, setChoices] = useState<Record<string, ChoiceResult>>({});
  const [noteOverride, setNoteOverride] = useState<Record<string, boolean>>({});
  const [shifts, setShifts] = useState<Record<string, [number, number]>>({});
  const [ended, setEnded] = useState(false);
  const [stepPause, setStepPause] = useState(false);

  const tracks = useMemo(() => buildTracks(scenario, lesson, shown), [scenario, lesson, shown]);
  // a motion still running at the end of the lesson is played to its end
  const overtime = useMemo(() => {
    const ends = tracks.motions.map((m) => m.t1).filter(Number.isFinite);
    return Math.max(0, ...ends.map((t) => t - tracks.end));
  }, [tracks]);
  const seg = lesson[pos.seg];
  const waiting = seg.kind === "ask" && pos.t >= seg.dur && !decided.has(seg.stepId);

  // Clock: requestAnimationFrame while playing.
  const posRef = useRef(pos);
  const frameStart = useRef(0);
  const jumps = useRef(0); // a jump (seek, previous / next beat) cancels a frame in flight
  const jump = useCallback((p: Position) => {
    jumps.current++;
    posRef.current = p;
    setPos(p);
  }, []);

  const perf = useRef({ n: 0, work: 0, worst: 0, since: 0 });
  useLayoutEffect(() => {
    posRef.current = pos;
    if (frameStart.current) {
      perf.current.work += performance.now() - frameStart.current;
      frameStart.current = 0;
    }
  });
  useEffect(() => {
    if (!playing || waiting || ended || stepPause) return;
    let raf = 0;
    let last = performance.now();
    perf.current = { n: 0, work: 0, worst: 0, since: last };
    let gen = jumps.current;
    const tick = (now: number) => {
      if (gen !== jumps.current) {
        // the position was just set by a jump: start again from there next frame
        gen = jumps.current;
        last = now;
        raf = requestAnimationFrame(tick);
        return;
      }
      const dt = ((now - last) / 1000) * speed;
      const pf = perf.current;
      pf.n++;
      pf.worst = Math.max(pf.worst, now - last);
      if (now - pf.since >= 500 && pf.n > 1) {
        onPerf?.({ fps: (pf.n * 1000) / (now - pf.since), frameMs: pf.work / pf.n, worstMs: pf.worst });
        perf.current = { n: 0, work: 0, worst: 0, since: now };
      }
      last = now;
      frameStart.current = performance.now();
      const { pos: next, stop } = advance(lesson, posRef.current, dt, { shown, decided, pauseAtStepEnd, overtime });
      setPos(next);
      if (stop === "end") {
        setEnded(true);
        setPlaying(false);
      } else if (stop === "step") setStepPause(true);
      else if (stop !== "ask") raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [playing, waiting, ended, stepPause, speed, lesson, shown, decided, pauseAtStepEnd, overtime, onPerf]);

  const state = useMemo(() => stateAt(scenario, lesson, pos, shown, tracks), [scenario, lesson, pos, shown, tracks]);
  // the browser check runs again at each probe instant of a motion (start, middle, end)
  const probes = useMemo(() => probeTimes(tracks), [tracks]);
  const probe = useMemo(() => {
    const time = lessonTime(tracks, pos);
    let k = -1;
    for (let j = 0; j < probes.length && probes[j] <= time + 1e-9; j++) k = j;
    return k < 0 ? "" : `p${k}`;
  }, [tracks, pos, probes]);

  useEffect(() => {
    if (!controlRef) return;
    controlRef.current = {
      seekTime: (time: number) => {
        let i = 0;
        for (let j = 0; j < lesson.length; j++) {
          const st = tracks.starts[j];
          if (!Number.isNaN(st) && st <= time) i = j;
        }
        setPlaying(false);
        setEnded(false);
        setStepPause(false);
        jump({ seg: i, t: Math.max(0, time - tracks.starts[i]) });
      },
      segments: () =>
        lesson.map((sg, j) => ({ step: sg.stepId, kind: sg.kind, index: sg.index, start: tracks.starts[j], dur: sg.dur })),
      motions: () => tracks.motions,
      play: () => setPlaying(true),
    };
  }, [controlRef, lesson, tracks, jump]);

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
    jump({ seg, t: 0 });
    setEnded(false);
    setStepPause(false);
    setNoteOverride({});
  }, [jump]);

  const restart = () => {
    setShown(new Set());
    setDecided(new Set());
    setChoices({});
    goTo(0);
    setPlaying(true);
  };
  const next = () => {
    const n = nextSegment(lesson, pos.seg, shown);
    if (n < 0) jump({ seg: pos.seg, t: seg.dur });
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
    <div className="player" data-status={status} data-seg={pos.seg} data-step={seg.stepId} data-time={state.time.toFixed(3)}>
      <Board prepared={prepared} state={state} theme={theme} font={font} dev={dev} rough={props.rough} openNotes={openNotes}
        onToggleNote={(id) => setNoteOverride({ ...noteOverride, [id]: !openNotes.has(id) })}
        onChoice={onChoice} choices={choices} onIssues={onIssues} shifts={shifts} onShift={onShift} probe={probe} />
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
