// Rhythm of a lesson without voice (docs/LECTEUR.md): a beat lasts as long as its sentence
// takes to read, and its actions share that time in order, each by its weight.
import type { WordTiming } from "@/lib/lesson/words";
import type { Beat, Draw, Scenario } from "@/lib/scenario/types";

export type Action = NonNullable<Beat["do"]>[number];

export const READING_CPS = 15; // characters read per second at 1x (about 170 words/min)
export const MIN_BEAT = 1.5; // shortest beat, in seconds at 1x
export const ACTIVE = 0.85; // share of a beat used by its actions (the rest: a short pause)
export const ASK_DUR = 0.8; // the "À toi" box fades in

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
    default:
      return 0; // point, animate, clock, set
  }
}

export interface Timed {
  act: Action | { do: "ask" };
  t0: number; // seconds from the start of the beat, at 1x
  t1: number;
}

/** Actions of a beat with their time slots, in order. */
export function splitBeat(actions: Action[], dur: number): Timed[] {
  const weights = actions.map(actionWeight);
  const total = weights.reduce((a, b) => a + b, 0);
  const active = dur * ACTIVE;
  let t = 0;
  return actions.map((act, i) => {
    const share = total > 0 ? (active * weights[i]) / total : 0;
    const out = { act, t0: t, t1: t + share };
    t += share;
    return out;
  });
}

export interface Segment {
  step: number; // index in scenario.steps
  stepId: string;
  kind: "beat" | "ask" | "solution";
  index: number; // beat index (beats or solution), 0 for the ask box
  say: string;
  dur: number; // at 1x
  acts: Timed[];
  words?: WordTiming[]; // timing of each word of `say`, given by the voice (S11); else estimated
}

/** Every beat of the lesson in playing order; solutions follow their question's box. */
export function buildLesson(scenario: Scenario, cps = READING_CPS): Segment[] {
  const out: Segment[] = [];
  scenario.steps.forEach((step, s) => {
    const beat = (kind: Segment["kind"], b: Beat, index: number) => {
      const dur = beatDuration(b.say, cps);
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
  pauseAtStepEnd?: boolean;
  pauseAtBeatEnd?: boolean; // step-by-step mode: every beat waits for "Suivant"
  overtime?: number; // a motion still running at the end of the lesson: played to its end
}

/** Position `dt` seconds (at 1x, already multiplied by the speed) after `pos`, and why it
 * stopped if it did: a question waits, the lesson ends, a step ends (test option) or a beat
 * ends (step-by-step mode; the ask box itself does not wait twice). */
export function advance(
  lesson: Segment[],
  pos: { seg: number; t: number },
  dt: number,
  rules: AdvanceRules,
): { pos: { seg: number; t: number }; stop: "ask" | "end" | "step" | "beat" | null } {
  let i = pos.seg;
  let t = pos.t + dt;
  const overtime = rules.overtime ?? 0;
  while (t >= lesson[i].dur) {
    const cur = lesson[i];
    if (cur.kind === "ask" && !rules.decided.has(cur.stepId)) return { pos: { seg: i, t: cur.dur }, stop: "ask" };
    const next = nextSegment(lesson, i, rules.shown);
    if (next < 0) {
      if (t < cur.dur + overtime) break; // the last motion goes on
      return { pos: { seg: i, t: cur.dur + overtime }, stop: "end" };
    }
    if (rules.pauseAtStepEnd && lesson[next].step !== cur.step) return { pos: { seg: i, t: cur.dur }, stop: "step" };
    if (rules.pauseAtBeatEnd && cur.kind !== "ask") return { pos: { seg: i, t: cur.dur }, stop: "beat" };
    t -= cur.dur;
    i = next;
  }
  return { pos: { seg: i, t }, stop: null };
}
