"use client";
// Playing logic of a prepared scenario, shared by the dev player and the lesson screen:
// clock (requestAnimationFrame), position, questions, solutions, sticky notes, step mode.
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";

import { nextTick } from "@/lib/lesson/away";
import { withTransitions } from "@/lib/lesson/transitions";
import { withVoice, type Pauses, type VoiceMap } from "@/lib/lesson/voice";
import type { VoiceClock } from "@/lib/lesson/voiceClock";
import type { Scenario } from "@/lib/scenario/types";

import type { ChoiceResult } from "./Board";
import { checkChoice } from "./qcm";
import { stateAt, type Position } from "./state";
import { advance, buildLesson, keptPosition, nextSegment, prevSegment, READING_CPS } from "./timing";
import { buildTracks, holdMotions, lessonTime, probeTimes } from "./vars";
import { BASE_PACE } from "./speeds";

export interface Perf {
  fps: number;
  frameMs: number; // mean time to compute and render a frame (ms)
  worstMs: number; // longest interval between two frames (ms)
}

export interface PlayerControl {
  /** Pause at lesson time `time` (seconds at 1x, played segments only). */
  seekTime: (time: number) => void;
  /** Pause at the exact end of segment `seg` (seekTime(start + dur) lands on the next one). */
  seekEnd: (seg: number) => void;
  segments: () => { step: string; kind: string; index: number; start: number; dur: number }[];
  motions: () => { var: string; t0: number; t1: number }[];
  play: () => void;
}

export interface PlayerOptions {
  autoplay?: boolean;
  initialSpeed?: number;
  pauseAtStepEnd?: boolean | ((stepId: string) => boolean); // e2e captures; S13u: annex pages
  stepMode?: boolean; // each beat waits for "Suivant" (step-by-step setting)
  onPerf?: (perf: Perf) => void;
  controlRef?: { current: PlayerControl | null };
  /** Segments generated so far (progressive generation, S08e): the lesson waits at the end of
   * the last one; undefined: all of them. */
  ready?: number;
  /** S11c: the voice of the steps said so far (the sound leads the time of its beats). */
  voices?: VoiceMap;
  voicePause?: number;
  voicePauses?: Pauses; // SN1: pauses by the meaning of the beat
  voiceStepPause?: number; // S11f: pause after the last beat of a step
  /** S11f: the passages through the plan play (the camera follows the lesson). */
  transitions?: boolean;
  /** S11e: the sound leads the time of the said beats (lib/lesson/voiceClock.ts). */
  voiceClock?: VoiceClock | null;
  /** S13ze: stop at the end of this segment (lib/lesson/detour.ts). */
  haltAt?: number | null;
  /** T4: seconds the clock waits at the start of a segment for the camera's glide to end
   * (camera.settleTimes): the camera never moves while something is written. */
  settle?: (seg: number) => number;
}

export type PlayerStatus = "ended" | "waiting" | "step-end" | "beat-end" | "loading" | "playing" | "paused";

export function usePlayer(scenario: Scenario, opts: PlayerOptions = {}) {
  const { pauseAtStepEnd, stepMode, onPerf, controlRef, ready, voices, voicePause, voicePauses, voiceStepPause, voiceClock, haltAt } = opts;
  const settleRef = useRef(opts.settle);
  useLayoutEffect(() => {
    settleRef.current = opts.settle;
  });
  // T4: the segment whose start waited for the camera (once per entry), and how long is left
  const held = useRef<{ seg: number; left: number }>({ seg: -1, left: 0 });
  const transitions = opts.transitions ?? true;
  const lesson = useMemo(
    // R41: an animation is seen whole before the next beat (vars.holdMotions)
    () => withTransitions(holdMotions(withVoice(buildLesson(scenario, READING_CPS), voices, voicePause, voiceStepPause, voicePauses), scenario.header), scenario, transitions, voices),
    [scenario, voices, voicePause, voiceStepPause, voicePauses, transitions],
  );
  const [rawPos, setPos] = useState<Position>({ seg: 0, t: 0 });
  // R27 (feedback 9): the lesson built again under the player (a step cut by a change of
  // programme): never a place past what is left of it (the page crashed on `lesson[seg]`)
  const [seen, setSeen] = useState(lesson);
  let pos = rawPos;
  if (seen !== lesson) {
    setSeen(lesson);
    const kept = keptPosition(seen, lesson, rawPos);
    if (kept !== rawPos) {
      pos = kept;
      setPos(kept);
    }
  }
  const [playing, setPlaying] = useState(!!opts.autoplay);
  const [speed, setSpeed] = useState(opts.initialSpeed ?? 1);
  const [shown, setShown] = useState<Set<string>>(new Set());
  const [decided, setDecided] = useState<Set<string>>(new Set());
  const [choices, setChoices] = useState<Record<string, ChoiceResult>>({});
  const [noteOverride, setNoteOverride] = useState<Record<string, boolean>>({});
  const [shifts, setShifts] = useState<Record<string, [number, number]>>({});
  const [ended, setEnded] = useState(false);
  const [stepPause, setStepPause] = useState(false);
  const [beatPause, setBeatPause] = useState(false);
  const [genWait, setGenWait] = useState(false); // the next beat is not generated yet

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
  // a seek pauses at once: a frame already scheduled must not move the time before the effect
  // that stops the loop runs (passive effects run after the paint)
  const halted = useRef(false);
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
  // the next beat came: the lesson goes on by itself
  const upcoming = nextSegment(lesson, pos.seg, shown);
  if (genWait && (ready === undefined || (upcoming >= 0 && upcoming < ready))) setGenWait(false);
  useEffect(() => {
    if (!playing || waiting || ended || stepPause || beatPause || genWait) return;
    let cancel = () => {};
    // S13zf: a hidden tab no longer stops the lesson (a timer stands in for the frames)
    const again = () => {
      cancel = nextTick(tick);
    };
    let last = performance.now();
    perf.current = { n: 0, work: 0, worst: 0, since: last };
    let gen = jumps.current;
    halted.current = false;
    const tick = (now: number) => {
      if (halted.current) return;
      if (gen !== jumps.current) {
        // the position was just set by a jump: start again from there next frame
        gen = jumps.current;
        last = now;
        again();
        return;
      }
      const dt = ((now - last) / 1000) * speed * BASE_PACE; // S13u: the new 1×
      const pf = perf.current;
      pf.n++;
      pf.worst = Math.max(pf.worst, now - last);
      if (now - pf.since >= 500 && pf.n > 1) {
        onPerf?.({ fps: (pf.n * 1000) / (now - pf.since), frameMs: pf.work / pf.n, worstMs: pf.worst });
        perf.current = { n: 0, work: 0, worst: 0, since: now };
      }
      const real = (now - last) / 1000;
      last = now;
      frameStart.current = performance.now();
      {
        // T4: entering a segment, the clock waits for the camera's glide (no writing meanwhile)
        const at = posRef.current;
        const h = held.current;
        if (h.seg !== at.seg) {
          h.seg = at.seg;
          h.left = at.t < 0.25 ? (settleRef.current?.(at.seg) ?? 0) : 0;
        }
        if (h.left > 0) {
          h.left -= real;
          again();
          return;
        }
      }
      const rules = { shown, decided, pauseAtStepEnd, pauseAtBeatEnd: stepMode, overtime, ready, haltAt };
      let step = dt;
      if (voiceClock) {
        // S11e: while a beat is said, its time is the audio's (it waits for the audio to play)
        const at = posRef.current;
        const sg = lesson[at.seg];
        const off = sg.audio?.at ?? 0; // S11f: the announce of a passage starts after the tick
        const beat = sg.audio && sg.kind !== "ask" && at.t >= off ? { pass: `${at.seg}|${gen}`, url: sg.audio.url, duration: sg.audio.duration, from: sg.audio.from } : null;
        step = beat ? voiceClock.step(beat, at.t - off, dt, now) + off - at.t : voiceClock.step(null, at.t, dt, now) - at.t;
      }
      const { pos: next, stop } = advance(lesson, posRef.current, step, rules);
      setPos(next);
      if (stop === "end") {
        setEnded(true);
        setPlaying(false);
      } else if (stop === "step") setStepPause(true);
      else if (stop === "beat") setBeatPause(true);
      else if (stop === "gen") setGenWait(true);
      else if (stop !== "ask") again();
    };
    again();
    return () => cancel();
  }, [playing, waiting, ended, stepPause, beatPause, genWait, speed, lesson, shown, decided, pauseAtStepEnd, stepMode, overtime, onPerf, ready, voiceClock, haltAt]);
  // S11e: the sound pauses with the lesson, at its speed; the next beat's audio is loaded ahead
  const running = playing && !waiting && !ended && !stepPause && !beatPause && !genWait;
  useEffect(() => {
    voiceClock?.setOn(running);
  }, [voiceClock, running]);
  useEffect(() => {
    voiceClock?.setSpeed(speed);
  }, [voiceClock, speed]);
  const coming = nextSegment(lesson, pos.seg, shown);
  const comingUrl = coming >= 0 ? (lesson[coming].audio?.url ?? null) : null;
  useEffect(() => {
    voiceClock?.preload(comingUrl);
  }, [voiceClock, comingUrl]);
  const voiceWait = running && !!voiceClock?.waiting;

  const state = useMemo(() => stateAt(scenario, lesson, pos, shown, tracks, ended), [scenario, lesson, pos, shown, tracks, ended]);
  // the browser check runs again at each probe instant of a motion (start, middle, end)
  const probes = useMemo(() => probeTimes(tracks), [tracks]);
  const probe = useMemo(() => {
    const time = lessonTime(tracks, pos);
    let k = -1;
    for (let j = 0; j < probes.length && probes[j] <= time + 1e-9; j++) k = j;
    return k < 0 ? "" : `p${k}`;
  }, [tracks, pos, probes]);

  const seekTime = useCallback(
    (time: number) => {
      let i = 0;
      for (let j = 0; j < lesson.length; j++) {
        const st = tracks.starts[j];
        if (!Number.isNaN(st) && st <= time) i = j;
      }
      halted.current = true;
      setPlaying(false);
      setEnded(false);
      setStepPause(false);
      setBeatPause(false);
      jump({ seg: i, t: Math.max(0, time - tracks.starts[i]) });
    },
    [lesson, tracks, jump],
  );
  useEffect(() => {
    if (!controlRef) return;
    controlRef.current = {
      seekTime,
      seekEnd: (seg: number) => {
        halted.current = true;
        setPlaying(false);
        setEnded(false);
        setStepPause(false);
        setBeatPause(false);
        jump({ seg, t: lesson[seg].dur });
      },
      segments: () =>
        lesson.map((sg, j) => ({ step: sg.stepId, kind: sg.kind, index: sg.index, start: tracks.starts[j], dur: sg.dur })),
      motions: () => tracks.motions,
      play: () => setPlaying(true),
    };
  }, [controlRef, lesson, tracks, seekTime, jump]);

  // Sticky notes: unfolded while the beat that draws them is played (open: true), or on click;
  // folded again once that beat is over (a pause at the end of the step, the end of the lesson),
  // so that the unfolded sheet never stays over the drawing the validator placed under it.
  const openNotes = useMemo(() => {
    const out = new Set<string>();
    for (const e of state.els) {
      if (e.isAsk || (e.el as { type?: string }).type !== "note") continue;
      const auto = e.seg === pos.seg && pos.t < seg.dur && (e.el as { open?: boolean }).open !== false && !ended;
      if (noteOverride[e.id] ?? auto) out.add(e.id);
    }
    return out;
  }, [state, pos.seg, pos.t, seg.dur, noteOverride, ended]);
  const toggleNote = useCallback(
    (id: string) => setNoteOverride((o) => ({ ...o, [id]: !openNotes.has(id) })),
    [openNotes],
  );

  const goTo = useCallback(
    (s: number) => {
      jump({ seg: s, t: 0 });
      setEnded(false);
      setStepPause(false);
      setBeatPause(false);
      setNoteOverride({});
    },
    [jump],
  );
  // S13zc: a step added once the lesson is over (a question asked after the end, answered on
  // an annex page): it is played; before, the player stayed ended and the page never came
  const length = useRef(lesson.length);
  useEffect(() => {
    const before = length.current;
    length.current = lesson.length;
    if (!ended || lesson.length <= before || before <= 0) return;
    goTo(before);
    setPlaying(true);
  }, [lesson.length, ended, goTo]);

  const restart = () => {
    setShown(new Set());
    setDecided(new Set());
    setChoices({});
    goTo(0);
    setPlaying(true);
  };
  const next = () => {
    const n = nextSegment(lesson, pos.seg, shown);
    if (ready !== undefined && n >= ready) return; // not generated yet
    if (n < 0) jump({ seg: pos.seg, t: seg.dur });
    else goTo(n);
  };
  /** Back to a lesson in progress (pause and resume, S08e): position and answers kept. */
  const restore = (at: number, shownSteps: string[], decidedSteps: string[]) => {
    setShown(new Set(shownSteps));
    setDecided(new Set(decidedSteps));
    goTo(Math.min(Math.max(0, at), lesson.length - 1));
    setPlaying(true);
  };
  /** "Terminer la leçon": the end of the lesson, everything written. */
  const finish = () => {
    halted.current = true;
    setPlaying(false);
    setStepPause(false);
    setBeatPause(false);
    const all = new Set(scenario.steps.filter((s) => s.question).map((s) => s.id));
    setDecided(all);
    const last = lesson.length - 1;
    jump({ seg: last, t: lesson[last].dur + overtime });
    setEnded(true);
  };
  /** R27: a going back: the steps `again` wait for a new answer (their question undecided,
   * their solution and choice forgotten); the mini-steps `skip` are not played again. */
  const forget = (again: ReadonlySet<string>, skip: readonly string[] = []) => {
    setShown((s) => {
      const out = new Set([...s].filter((id) => !again.has(id)));
      for (const id of skip) out.add(`\u21b7${id}`);
      return out;
    });
    setDecided((d) => new Set([...d].filter((id) => !again.has(id))));
    setChoices((c) => Object.fromEntries(Object.entries(c).filter(([id]) => !again.has(id))));
  };
  const prev = () => goTo(pos.t > 0.5 ? pos.seg : prevSegment(lesson, pos.seg, shown));
  /** Go on after a pause at the end of a beat or a step. */
  const resume = () => {
    setStepPause(false);
    setBeatPause(false);
    next();
    setPlaying(true);
  };
  /** `wait` (S08k2, lesson « au fil »): what follows the step may be written again after the
   * answer: the lesson does not jump to the next step, the play loop goes on when it is ready. */
  const decide = (stepId: string, withSolution: boolean, wait = false) => {
    const shownNext = withSolution ? new Set(shown).add(stepId) : shown;
    if (withSolution) setShown(shownNext);
    setDecided(new Set(decided).add(stepId));
    const n = nextSegment(lesson, pos.seg, shownNext);
    if (n < 0 && ready === undefined) {
      setEnded(true);
      setPlaying(false);
    } else if (n >= 0 && (ready === undefined || n < ready) && !(wait && lesson[n].stepId !== stepId)) goTo(n);
  };
  /** "Passer": a question waiting shows its solution; elsewhere, go to the next step. */
  const skip = () => {
    if (waiting) return decide(seg.stepId, true);
    let n = nextSegment(lesson, pos.seg, shown);
    while (n >= 0 && lesson[n].step === seg.step) n = nextSegment(lesson, n, shown);
    if (n < 0) {
      jump({ seg: pos.seg, t: seg.dur });
      return;
    }
    // the question box of the current step is left undecided: jump to its box first
    const ask = lesson.findIndex((s, j) => j > pos.seg && j < n && s.kind === "ask" && !decided.has(s.stepId));
    goTo(ask >= 0 ? ask : n);
  };
  /** S13q: leave the steps `ids` at once (an annex page closed by the student): the next
   * segment of another step, or the end of the last segment while the next one is written. */
  const leave = (ids: ReadonlySet<string>) => {
    const n = lesson.findIndex((s, j) => j > pos.seg && !ids.has(s.stepId));
    if (n >= 0) return goTo(n);
    const last = lesson.length - 1;
    if (last < 0) return;
    jump({ seg: last, t: lesson[last].dur });
    setStepPause(false);
    setBeatPause(false);
  };
  /** Jump to the first segment of step `s` (progress bar). */
  const goToStep = (s: number) => {
    const j = lesson.findIndex((sg) => sg.step === s);
    if (j >= 0) goTo(j);
  };
  const onChoice = (stepId: string, index: number) => {
    const step = scenario.steps.find((s) => s.id === stepId);
    if (!step?.question || !waiting || seg.stepId !== stepId) return;
    const answer = step.question.answer as { type: string; index?: number };
    const right = answer.type === "choice" && typeof answer.index === "number" ? answer.index : undefined;
    setChoices({ ...choices, [stepId]: { index, correct: checkChoice(step.question, index) === true, right } });
  };
  const onShift = useCallback((id: string, d: [number, number]) => setShifts((s) => ({ ...s, [id]: d })), []);
  const status: PlayerStatus = ended
    ? "ended"
    : waiting
      ? "waiting"
      : stepPause
        ? "step-end"
        : beatPause
          ? "beat-end"
          : genWait && playing
            ? "loading"
            : playing
              ? "playing"
              : "paused";
  // the beat after this one is not generated yet ("Visualisation…" while the voice goes on)
  const nextMissing = ready !== undefined && !ended && (() => {
    const n = nextSegment(lesson, pos.seg, shown);
    return n >= ready || n < 0;
  })();
  const togglePlay = () => {
    if (ended) restart();
    else if (stepPause || beatPause) resume();
    else setPlaying(!playing);
  };

  return {
    lesson, tracks, pos, seg, state, probe, speed, setSpeed, playing, setPlaying, togglePlay,
    waiting, ended, stepPause, beatPause, status, shown, decided, choices, openNotes, toggleNote,
    shifts, onShift, restart, next, prev, resume, decide, skip, goTo, goToStep, forget, leave, onChoice, seekTime,
    restore, finish, nextMissing, voiceWait,
  };
}

export type PlayerApi = ReturnType<typeof usePlayer>;
