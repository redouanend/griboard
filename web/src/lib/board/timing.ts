// Rhythm of a lesson without voice (docs/LECTEUR.md): a beat lasts as long as its sentence
// takes to read, and its actions share that time in order, each by its weight.
import type { WordTiming } from "@/lib/lesson/words";
import type { Beat, Draw, Scenario } from "@/lib/scenario/types";

export type Action = NonNullable<Beat["do"]>[number];

export const READING_CPS = 15; // characters read per second at 1x (about 170 words/min)
export const MIN_BEAT = 1.5; // shortest beat, in seconds at 1x
export const ACTIVE = 0.85; // share of a beat used by its actions (the rest: a short pause)
export const ASK_DUR = 0.8; // the "À toi" box fades in
/** S11f: characters the hand writes per second at most (a formula: 0.6 per LaTeX character);
 * a beat whose writing needs more than its voice lasts longer (clock.WRITE_CPS in Python). */
export const WRITE_CPS = 14;
/** S13n: the writing that outlasts the voice is silent: at most this long (s at 1x), the hand
 * writes faster beyond (a table, a long text: never ≈ 40 s of silent writing; clock.MUTE_MAX_S). */
export const MUTE_MAX = 1.5;

/** S13n: a beat lasts its voice, longer when its writing needs it, but never more than MUTE_MAX
 * of silent writing (the writing then goes faster to end in time). */
export function withWriting(said: number, floor: number): number {
  return Math.max(said, Math.min(floor, said + MUTE_MAX));
}

/** Duration of a beat at 1x, in seconds, from the length of its sentence. */
export function beatDuration(say: string, cps = READING_CPS): number {
  const chars = say.replace(/\s+/g, " ").trim().length;
  return Math.max(MIN_BEAT, chars / cps);
}

function textLength(el: Draw["el"]): number {
  switch (el.type) {
    case "text":
      return el.text.length;
    case "math":
      return el.tex.length * 0.6;
    case "list":
      return el.items.reduce((n, s) => n + s.length, 0);
    default:
      return 0;
  }
}

/** SN3: is this action written letter by letter (a text, a formula, a list, a title)? */
export function writes(act: Action): boolean {
  return written(act) > 0;
}

/** Characters the hand writes for an action (0: not written letter by letter). */
function written(act: Action): number {
  if (act.do === "draw" && !act.fade && (act.el.type === "text" || act.el.type === "math" || act.el.type === "list"))
    return textLength(act.el);
  if (act.do === "section") return act.title.length;
  return 0;
}

/** S11f: shortest beat (s at 1x) in which no text is written faster than `cps` (each action
 * gets ACTIVE × its weight share of the beat; clock.write_floor in Python). */
export function writeFloor(actions: Action[], cps = WRITE_CPS): number {
  const weights = beatWeights(actions);
  const total = weights.reduce((a, b) => a + b, 0);
  let need = 0;
  actions.forEach((act, i) => {
    const chars = written(act);
    if (chars && weights[i] > 0) need = Math.max(need, ((chars / cps) * total) / weights[i]);
  });
  return need / ACTIVE;
}

/** Weight of an action in the share of its beat (0: instant). */
export function actionWeight(act: Action): number {
  switch (act.do) {
    case "draw": {
      if (act.fade) return 0.5;
      const el = act.el;
      if (el.type === "text" || el.type === "math" || el.type === "list")
        return Math.max(1, textLength(el) / 24);
      if (el.type === "note") return 0.8;
      if (el.type === "axes") return 1.5;
      if (el.type === "group") return 1 + 0.25 * el.items.length;
      return 1;
    }
    case "erase":
      return 0.4;
    case "highlight":
      return 0.6;
    case "section":
      return Math.max(1, act.title.length / 24);
    case "strike":
      return 0.5;
    case "circle":
    case "underline":
    case "mark":
    case "box":
    case "cross":
    case "tick":
      return MARK_WEIGHTS[act.do];
    default:
      return 0; // point, animate, clock, set
  }
}

/** Felt-pen marks (S08g): a quick gesture, a tick quicker (clock.MARK_WEIGHTS in Python). */
export const MARK_WEIGHTS = { circle: 0.6, underline: 0.5, mark: 0.6, box: 0.7, tick: 0.3, cross: 0.4 } as const;

/** Figure a faded drawing goes in (cahier), else null. */
function figureOf(act: Action): string | null {
  return act.do === "draw" && act.fade ? ((act.el as { in?: string | null }).in ?? null) : null;
}

/** Weights of the actions of a beat (clock.beat_weights in Python): a figure appears at once
 * (one fade); the faded drawings that follow one another in the same figure share one slot
 * (the first one carries the weight). */
export function beatWeights(actions: Action[]): number[] {
  let prev: string | null = null;
  return actions.map((act) => {
    const fig = figureOf(act);
    let w: number;
    if (act.do === "draw" && act.el.type === "figure") w = (act.el.items ?? []).length ? 0.5 : 0;
    else if (fig !== null && fig === prev) w = 0;
    else w = actionWeight(act);
    prev = fig;
    return w;
  });
}

export interface Timed {
  act: Action | { do: "ask" } | { do: "next-section" }; // S11f: the passage through the plan
  t0: number; // seconds from the start of the beat, at 1x
  t1: number;
}

/** SN2: a figure is built step by step, like a teacher draws it: the frame first, then the
 * curves and shapes, the remarkable points, at last the labels (rank of each drawing). */
export const FIGURE_RANKS: Record<string, number> = {
  axes: 0, guide: 1, line: 2, path: 2, curve: 2, circle: 2, ellipse: 2, rect: 2, polygon: 2, arc: 2, waves: 2, use: 2, group: 2,
  arrow: 3, dot: 3, brace: 4, dimension: 4, text: 4, math: 4,
};
/** SN2: the build of one figure lasts at most this long (s at 1x), and never past its beat. */
export const FIGURE_BUILD_MAX_S = 4;
/** SN2: time given to each stage when the beat leaves room (s at 1x). */
export const FIGURE_STAGE_S = 0.7;

/** SN2: no staged build when the student asked for less animation (the figure fades in whole). */
function reducedMotion(): boolean {
  return typeof window !== "undefined" && typeof window.matchMedia === "function" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/** SN2: time slots of the drawings of one figure that used to fade in together (`run`, all
 * with the slot [t0, t1]): one stage per rank present, in order, inside [t0, min(end of the
 * active part of the beat, t0 + FIGURE_BUILD_MAX_S)]. Same drawings, same boxes: only when
 * each one appears changes; the length of the beat does not. */
export function stageFigure(run: Timed[], active: number): void {
  if (run.length < 2) return;
  const rank = (t: Timed) => FIGURE_RANKS[(t.act as { el?: { type?: string } }).el?.type ?? ""] ?? 2;
  const ranks = [...new Set(run.map(rank))].sort((a, b) => a - b);
  if (ranks.length < 2) return;
  const { t0, t1 } = run[0];
  const end = Math.max(t1, Math.min(active, t0 + FIGURE_BUILD_MAX_S, t0 + ranks.length * FIGURE_STAGE_S));
  const stage = (end - t0) / ranks.length;
  for (const t of run) {
    const k = ranks.indexOf(rank(t));
    t.t0 = t0 + k * stage;
    t.t1 = t.t0 + stage;
  }
}

/** Actions of a beat with their time slots, in order (SN2: the slots of the drawings of a
 * figure are staged, so `t0` does not always grow with the order).
 * SN3: `share`, the part of `dur` the actions use (a tutor who writes fast ends earlier). */
export function splitBeat(actions: Action[], dur: number, staged = !reducedMotion(), share = ACTIVE): Timed[] {
  const weights = beatWeights(actions);
  const total = weights.reduce((a, b) => a + b, 0);
  const active = dur * share;
  let t = 0;
  let run: Timed | null = null; // first faded drawing of the current figure
  let runFig: string | null = null;
  const runs: Timed[][] = [];
  const out = actions.map((act, i) => {
    const share = total > 0 ? (active * weights[i]) / total : 0;
    const fig = figureOf(act);
    let out: Timed = { act, t0: t, t1: t + share };
    if (fig !== null && fig === runFig && run) {
      out = { act, t0: run.t0, t1: run.t1 };
      runs[runs.length - 1].push(out);
    } else if (fig !== null) {
      run = out;
      runs.push([out]);
    }
    runFig = fig;
    t += share;
    return out;
  });
  if (staged) for (const r of runs) stageFigure(r, active);
  return out;
}

export interface Segment {
  step: number; // index in scenario.steps
  stepId: string;
  kind: "beat" | "ask" | "solution" | "transition"; // S11f: lib/lesson/transitions.ts
  index: number; // beat index (beats or solution), 0 for the ask box
  say: string;
  dur: number; // at 1x
  acts: Timed[];
  words?: WordTiming[]; // timing of each word of `say`, given by the voice (S11); else estimated
  // S11c: the beat said (lib/lesson/voice.ts); S11f: `at`, s into the segment it starts at
  // SN1: `from`, s into the file the beat starts at (a beat said in a group of sentences)
  audio?: { url: string; duration: number; at?: number; from?: number };
  /** R41: s into the segment its animations end (vars.holdMotions): the camera stays on its view
   * until then, and the segment lasts at least that long plus a short pause. */
  hold?: number;
}

/** Every beat of the lesson in playing order; solutions follow their question's box. */
export function buildLesson(scenario: Scenario, cps = READING_CPS): Segment[] {
  const out: Segment[] = [];
  scenario.steps.forEach((step, s) => {
    const beat = (kind: Segment["kind"], b: Beat, index: number) => {
      const dur = withWriting(beatDuration(b.say, cps), writeFloor(b.do ?? []));
      out.push({ step: s, stepId: step.id, kind, index, say: b.say, dur, acts: splitBeat(b.do ?? [], dur) });
    };
    step.beats.forEach((b, i) => beat("beat", b, i));
    if (step.question) {
      out.push({
        step: s,
        stepId: step.id,
        kind: "ask",
        index: 0,
        say: "",
        dur: ASK_DUR,
        acts: [{ act: { do: "ask" }, t0: 0, t1: ASK_DUR }],
      });
      step.question.solution.forEach((b, i) => beat("solution", b, i));
    }
  });
  return out;
}

/** Is this segment played, given the steps whose solution was asked for? */
export function isPlayed(seg: Segment, shown: ReadonlySet<string>): boolean {
  // R27: a mini-step of an intervention after a going back is never played again (« ↷q1 »)
  if (shown.size && shown.has(`\u21b7${seg.stepId}`)) return false;
  return seg.kind !== "solution" || shown.has(seg.stepId);
}

/** Next played segment after `i` (or -1 at the end). */
export function nextSegment(lesson: Segment[], i: number, shown: ReadonlySet<string>): number {
  for (let j = i + 1; j < lesson.length; j++) if (isPlayed(lesson[j], shown)) return j;
  return -1;
}

export function prevSegment(lesson: Segment[], i: number, shown: ReadonlySet<string>): number {
  for (let j = i - 1; j >= 0; j--) if (isPlayed(lesson[j], shown)) return j;
  return 0;
}

export interface AdvanceRules {
  shown: ReadonlySet<string>; // steps whose solution is played
  decided: ReadonlySet<string>; // questions answered (the lesson goes on after their box)
  pauseAtStepEnd?: boolean | ((stepId: string) => boolean); // S13u: or only after these steps
  pauseAtBeatEnd?: boolean; // step-by-step mode: every beat waits for "Suivant"
  overtime?: number; // a motion still running at the end of the lesson: played to its end
  /** Segments generated so far (progressive generation): the next one waits. Live generation
   * (S08h) gives the length of the lesson received so far: its last segment waits too. */
  ready?: number;
  /** S13ze: the lesson stops at the end of this segment (a sentence cut said again after an
   * annex page: what follows is chosen by the screen), as at the end of a beat. */
  haltAt?: number | null;
}

/** Position `dt` seconds (at 1x, already multiplied by the speed) after `pos`, and why it
 * stopped if it did: a question waits, the lesson ends, a step ends (test option) or a beat
 * ends (step-by-step mode; the ask box itself does not wait twice). */
export function advance(
  lesson: Segment[],
  pos: { seg: number; t: number },
  dt: number,
  rules: AdvanceRules,
): { pos: { seg: number; t: number }; stop: "ask" | "end" | "step" | "beat" | "gen" | null } {
  let i = pos.seg;
  let t = pos.t + dt;
  const overtime = rules.overtime ?? 0;
  while (t >= lesson[i].dur) {
    const cur = lesson[i];
    if (cur.kind === "ask" && !rules.decided.has(cur.stepId)) return { pos: { seg: i, t: cur.dur }, stop: "ask" };
    if (rules.haltAt === i) return { pos: { seg: i, t: cur.dur }, stop: "beat" };
    const next = nextSegment(lesson, i, rules.shown);
    // S13zc: the end of an annex page waits for « On reprend ? » even when what follows is not
    // written yet, or after the end of the lesson (only the steps named, never step by step)
    const annexEnd = rules.pauseAtStepEnd;
    if (typeof annexEnd === "function" && annexEnd(cur.stepId) && (next < 0 || lesson[next].step !== cur.step)) return { pos: { seg: i, t: cur.dur }, stop: "step" };
    if (next < 0) {
      // live generation: the end of what was received is not the end of the lesson
      if (rules.ready !== undefined && rules.ready >= lesson.length) return { pos: { seg: i, t: cur.dur }, stop: "gen" };
      if (t < cur.dur + overtime) break; // the last motion goes on
      return { pos: { seg: i, t: cur.dur + overtime }, stop: "end" };
    }
    if (rules.ready !== undefined && next >= rules.ready) return { pos: { seg: i, t: cur.dur }, stop: "gen" };
    const atEnd = rules.pauseAtStepEnd;
    if (atEnd && lesson[next].step !== cur.step && (atEnd === true || atEnd(cur.stepId))) return { pos: { seg: i, t: cur.dur }, stop: "step" };
    if (rules.pauseAtBeatEnd && cur.kind !== "ask" && cur.dur > 0) return { pos: { seg: i, t: cur.dur }, stop: "beat" };
    t -= cur.dur;
    i = next;
  }
  return { pos: { seg: i, t }, stop: null };
}

/** R27 (test of 12/12, feedback 9): the place of the player once the lesson is built again
 * (`old` -> `lesson`). A change of programme cuts the step being played after the sentence the
 * student spoke over (its question too): a player already further in that step, or on its
 * question, goes to the end of what is left of it (the new programme then starts from its first
 * beat); a lesson now shorter than the place: its last segment, at its end (before: `lesson[seg]`
 * undefined, the page crashed). Anything else: unchanged. */
export function keptPosition(old: readonly Pick<Segment, "stepId">[], lesson: readonly Pick<Segment, "stepId" | "dur">[], pos: { seg: number; t: number }): { seg: number; t: number } {
  if (!lesson.length) return pos;
  const was = old[pos.seg]?.stepId;
  const here = lesson[pos.seg];
  if (was !== undefined && here?.stepId === was) return pos;
  if (was !== undefined) {
    let j = -1;
    for (let k = 0; k < lesson.length; k++) if (lesson[k].stepId === was) j = k;
    if (j >= 0 && j < pos.seg) return { seg: j, t: lesson[j].dur };
  }
  if (!here) {
    const j = lesson.length - 1;
    return { seg: j, t: lesson[j].dur };
  }
  return pos;
}
