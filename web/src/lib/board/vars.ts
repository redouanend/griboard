// Clock of the animated variables (docs/LECTEUR.md, "Variables animées"). The value of a
// variable is a pure function of the lesson time: the events (`set`, `animate`, `clock`) are
// placed on one time line (seconds at 1x since the start of the lesson, played segments only)
// and folded up to the instant asked. Going back, restarting or changing the speed therefore
// gives the same values as playing straight through (no real-time replay).
//
// Same conventions as the Python replay (timeline.py): an animation started in a beat goes on
// when the next beat starts, until it ends or until the next `set` / `animate` / `clock` of
// the same variable; `clock` runs towards the bound (max if rate > 0, min if rate < 0) and
// stops there; `rate: 0` stops it where it is.
import { estimateWordTimings } from "@/lib/lesson/words";
import type { Env } from "@/lib/scenario/expr";
import type { Header, Scenario } from "@/lib/scenario/types";

import { isPlayed, type Segment } from "./timing";

export type Ease = "smooth" | "linear";

export type VarEvent =
  | { t: number; var: string; kind: "set"; value: number }
  | { t: number; var: string; kind: "animate"; to: number; dur: number; ease: Ease }
  | { t: number; var: string; kind: "clock"; rate: number };

/** What a variable does from `t0` on. */
type Motion =
  | { kind: "still"; v: number }
  | { kind: "animate"; t0: number; from: number; to: number; dur: number; ease: Ease }
  | { kind: "clock"; t0: number; from: number; rate: number; bound: number };

export interface VarSpec {
  name: string;
  init: number;
  min: number;
  max: number;
}

export interface Tracks {
  vars: VarSpec[];
  events: VarEvent[]; // sorted by time, stable (actions of a beat keep their order)
  starts: number[]; // start of each segment on the lesson time line (NaN: not played)
  end: number; // end of the last played segment
  motions: { var: string; t0: number; t1: number }[]; // when a variable moves (for checks)
}

/** Ease-in-out (smoothstep) or linear progress, p in 0..1. */
export function ease(p: number, kind: Ease): number {
  const x = Math.min(1, Math.max(0, p));
  return kind === "linear" ? x : x * x * (3 - 2 * x);
}

function valueOf(m: Motion, t: number): number {
  switch (m.kind) {
    case "still":
      return m.v;
    case "animate": {
      if (m.dur <= 0 || t >= m.t0 + m.dur) return m.to;
      return m.from + (m.to - m.from) * ease((t - m.t0) / m.dur, m.ease);
    }
    case "clock": {
      const v = m.from + m.rate * Math.max(0, t - m.t0);
      return m.rate > 0 ? Math.min(v, m.bound) : Math.max(v, m.bound);
    }
  }
}

/** Time at which a motion stops changing (Infinity: never, as a still value never moves). */
function endOf(m: Motion): number {
  if (m.kind === "animate") return m.t0 + Math.max(0, m.dur);
  if (m.kind === "clock") return m.t0 + Math.abs(m.bound - m.from) / Math.abs(m.rate);
  return -Infinity;
}

function apply(m: Motion, ev: VarEvent, spec: VarSpec): Motion {
  const now = valueOf(m, ev.t);
  if (ev.kind === "set") return { kind: "still", v: ev.value };
  if (ev.kind === "animate")
    return { kind: "animate", t0: ev.t, from: now, to: ev.to, dur: ev.dur, ease: ev.ease };
  if (ev.rate === 0) return { kind: "still", v: now };
  const bound = ev.rate > 0 ? spec.max : spec.min;
  return { kind: "clock", t0: ev.t, from: now, rate: ev.rate, bound };
}

export function varSpecs(header: Header): VarSpec[] {
  return (header.vars ?? []).map((v) => ({ name: v.name, init: v.init, min: v.min, max: v.max }));
}

/** Events of one variable time line, given the lesson and the solutions shown. */
export function buildTracks(scenario: Scenario, lesson: Segment[], shown: ReadonlySet<string>): Tracks {
  const vars = varSpecs(scenario.header);
  const events: VarEvent[] = [];
  const starts: number[] = [];
  let t = 0;
  lesson.forEach((seg) => {
    if (!isPlayed(seg, shown)) {
      starts.push(NaN);
      return;
    }
    starts.push(t);
    for (const timed of seg.acts) {
      const act = timed.act;
      const at = t + timed.t0;
      if (act.do === "set") events.push({ t: at, var: act.var, kind: "set", value: act.value });
      else if (act.do === "animate")
        events.push({ t: at, var: act.var, kind: "animate", to: act.to, dur: act.dur, ease: act.ease ?? "smooth" });
      else if (act.do === "clock") events.push({ t: at, var: act.var, kind: "clock", rate: act.rate });
    }
    t += seg.dur;
  });
  return { vars, events, starts, end: t, motions: motionsOf(vars, events) };
}

function motionsOf(vars: VarSpec[], events: VarEvent[]): Tracks["motions"] {
  const out: Tracks["motions"] = [];
  const spec = new Map(vars.map((v) => [v.name, v]));
  const cur = new Map<string, Motion>(vars.map((v) => [v.name, { kind: "still", v: v.init }]));
  const close = (name: string, m: Motion, until: number) => {
    if (m.kind === "still") return;
    const t1 = Math.min(endOf(m), until);
    if (t1 > m.t0) out.push({ var: name, t0: m.t0, t1 });
  };
  for (const ev of events) {
    const s = spec.get(ev.var);
    if (!s) continue;
    const m = cur.get(ev.var)!;
    close(ev.var, m, ev.t);
    cur.set(ev.var, apply(m, ev, s));
  }
  for (const [name, m] of cur) close(name, m, Infinity);
  return out.sort((a, b) => a.t0 - b.t0);
}

/** R41 (test of 15/12: « il enchaîne direct, on n'a même pas le temps de voir »): an `animate`
 * shorter than this (s at 1x) is played this long, the shortest of the examples made by hand
 * (cone: the way back to « l'eau est à cinq pieds », 3 s); repaired the same way by the API. */
export const ANIM_MIN = 3;
/** R41: the short pause between the end of an animation and the next beat (s at 1x). */
export const ANIM_PAUSE = 0.6;
/** R41, R44: the longest wait for an animation (s at 1x, from the start of its beat): a longer one
 * goes on under the next beats, as before. 10 s (Redouane, 15/12; 15 s in R41): the clock of the
 * cone made by hand (12.5 s) ends 2.5 s into the next beat. */
export const ANIM_WAIT_MAX = 10;

/** R41: the lesson where an animation is seen whole: an `animate` lasts at least ANIM_MIN, a
 * `clock` whose run to its bound would be shorter is slowed to last ANIM_MIN (R44), and
 * the beat that starts a motion (`animate`, `clock`) lasts until that motion ends (at most
 * ANIM_WAIT_MAX after the beat's start), plus ANIM_PAUSE: the next beat (and the camera's move to
 * it) never starts before. `hold`: s into the beat the motions end (the camera stays on the view
 * of the beat until then). The sentence said may end earlier: its silence waits; a gesture of the
 * student (next beat, « Passer », a word) cuts it as any pause. A clock's end depends on its
 * value at the start: taken with every segment played before it (a solution not shown that sets
 * the same variable may make the real one end a little sooner or later). */
export function holdMotions(lesson: Segment[], header: Header): Segment[] {
  const vars = varSpecs(header);
  if (!vars.length) return lesson;
  const spec = new Map(vars.map((v) => [v.name, v]));
  const cur = new Map<string, Motion>(vars.map((v) => [v.name, { kind: "still", v: v.init }]));
  let t = 0;
  return lesson.map((seg) => {
    let acts = seg.acts;
    if (acts.some((a) => a.act.do === "animate" && a.act.dur < ANIM_MIN))
      acts = acts.map((a) => (a.act.do === "animate" && a.act.dur < ANIM_MIN ? { ...a, act: { ...a.act, dur: ANIM_MIN } } : a));
    const started = new Map<string, Motion>();
    const slowed = new Map<(typeof acts)[number], (typeof acts)[number]>();
    for (const timed of [...acts].sort((a, b) => a.t0 - b.t0)) {
      const { act, t0 } = timed;
      if (act.do !== "set" && act.do !== "animate" && act.do !== "clock") continue;
      const s = spec.get(act.var);
      if (!s) continue;
      const ev: VarEvent =
        act.do === "set"
          ? { t: t + t0, var: act.var, kind: "set", value: act.value }
          : act.do === "animate"
            ? { t: t + t0, var: act.var, kind: "animate", to: act.to, dur: act.dur, ease: act.ease ?? "smooth" }
            : { t: t + t0, var: act.var, kind: "clock", rate: act.rate };
      let m = apply(cur.get(act.var)!, ev, s);
      if (act.do === "clock" && m.kind === "clock") {
        // R44: a clock reaching its bound in less than ANIM_MIN is slowed to last ANIM_MIN
        const span = (m.bound - m.from) * Math.sign(m.rate); // <= 0: already at its bound
        const run = span / Math.abs(m.rate);
        if (run > 0 && run < ANIM_MIN) {
          const rate = (Math.sign(m.rate) * span) / ANIM_MIN;
          m = { ...m, rate };
          slowed.set(timed, { ...timed, act: { ...act, rate } });
        }
      }
      cur.set(act.var, m);
      started.set(act.var, m);
    }
    if (slowed.size) acts = acts.map((a) => slowed.get(a) ?? a);
    let hold = 0;
    for (const m of started.values()) {
      const end = endOf(m) - t;
      if (m.kind !== "still" && Number.isFinite(end) && end > 0) hold = Math.max(hold, Math.min(end, ANIM_WAIT_MAX));
    }
    const dur = hold > 0 ? Math.max(seg.dur, hold + ANIM_PAUSE) : seg.dur;
    t += dur;
    if (acts === seg.acts && hold <= 0) return seg;
    if (hold <= 0) return { ...seg, acts };
    // the sentence keeps its pace (subtitles, where the student's word cuts it): the silence waits
    const words = seg.words ?? (dur > seg.dur && seg.say ? estimateWordTimings(seg.say, seg.dur) : undefined);
    return words ? { ...seg, acts, dur, hold, words } : { ...seg, acts, dur, hold };
  });
}

/** Lesson time of a position (seconds at 1x). */
export function lessonTime(tracks: Tracks, pos: { seg: number; t: number }): number {
  const s = tracks.starts[pos.seg];
  return (Number.isNaN(s) || s === undefined ? 0 : s) + pos.t;
}

/** Values of the variables at lesson time `t` (an event at exactly `t` has happened). */
export function valuesAt(tracks: Tracks, t: number): Env {
  const cur = new Map<string, Motion>(tracks.vars.map((v) => [v.name, { kind: "still", v: v.init }]));
  const spec = new Map(tracks.vars.map((v) => [v.name, v]));
  for (const ev of tracks.events) {
    if (ev.t > t) break;
    const s = spec.get(ev.var);
    if (s) cur.set(ev.var, apply(cur.get(ev.var)!, ev, s));
  }
  const out: Env = {};
  for (const [name, m] of cur) out[name] = valueOf(m, t);
  return out;
}

/** Is any variable moving at lesson time `t`? */
export function isMoving(tracks: Tracks, t: number): boolean {
  return tracks.motions.some((m) => t >= m.t0 && t < m.t1);
}

/** Instants where the browser checks the board during motions: start, middle and end of each. */
export function probeTimes(tracks: Tracks): number[] {
  const out = new Set<number>();
  for (const m of tracks.motions) {
    const t1 = Number.isFinite(m.t1) ? m.t1 : tracks.end;
    for (const t of [m.t0, (m.t0 + t1) / 2, t1]) out.add(Math.round(t * 1000) / 1000);
  }
  return [...out].sort((a, b) => a - b);
}
