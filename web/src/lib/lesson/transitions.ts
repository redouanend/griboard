// S11f: the passage from one section of the notebook to the next through the plan. Before each
// step that opens a section (the first one excepted), a short segment `transition`:
// 1. the camera goes to the « Au programme » of the margin, the finished item is ticked (felt
//    pen) and the next one highlighted (`next-section`, lib/board/state.ts);
// 2. the tutor says « Étape suivante : <title of the plan> » (said by the API with the step,
//    `announce` of its voice; without voice the text is only shown);
// 3. the camera comes back where the writing goes on (the view of the next beat).
// About 4 s (pace.TRANSITION_S in Python: 4.2 s since S13h, the announce said). It plays only when the lesson has its « Au programme » and the camera follows
// the lesson (« Suivez-moi »); otherwise the segment lasts 0 s (the tick is made at once).
import { ponctue } from "./ponctuation";
import { offProgramme, unprefixed } from "./titres";
import { isMini, isPiece } from "./sync";
import type { Box, Layout } from "@/lib/board/prepared";
import type { BoardState } from "@/lib/board/state";
import type { Segment } from "@/lib/board/timing";
import type { Scenario } from "@/lib/scenario/types";

import type { BeatVoice, VoiceMap } from "./voice";

// S13e: the passage takes its time (seen in a real lesson: the camera had no time to reach the
// plan, tick and come back before the next step began). Durations at 1x, in turn: the way to the
// plan, a pause, the tick, the announce said in full, the way back, a pause; the next step
// (voice and writing) never starts before the camera is back where the writing goes on.
export const PASSAGE = { go: 0.8, hold: 0.4, tick: 0.5, back: 0.8, settle: 0.3, shown: 1.0 };
export const TICK: [number, number] = [PASSAGE.go + PASSAGE.hold, PASSAGE.go + PASSAGE.hold + PASSAGE.tick]; // s into the passage
export const TRANSITION_LEAD = TICK[1]; // s at 1x: camera to the plan, a pause, the tick, before the voice
export const TRANSITION_TAIL = PASSAGE.back + PASSAGE.settle; // s at 1x: the camera comes back, then a pause
export const TRANSITION_SILENT = TRANSITION_LEAD + PASSAGE.shown + TRANSITION_TAIL; // without voice: the text shown

/** « Étape suivante : a. » from a title of the plan (tutors.next_text in Python). */
export function nextText(title: string): string {
  let t = unprefixed(title.trim()).replace(/\.$/, ""); // R43: « 1) … » never said
  if (!(t.length > 1 && t[1] === t[1].toUpperCase() && t[1] !== t[1].toLowerCase())) t = t.charAt(0).toLowerCase() + t.slice(1);
  return t ? ponctue(`Étape suivante : ${t}`) : "";
}

type Act = NonNullable<Scenario["steps"][number]["beats"][number]["do"]>[number];

const acts = (step: Scenario["steps"][number]): Act[] => step.beats.flatMap((b) => b.do ?? []);

/** Id of the « Au programme » list (an aside list) and the step drawing it, or null. */
export function programme(scenario: Scenario): { id: string; step: number } | null {
  for (let s = 0; s < scenario.steps.length; s++)
    for (const act of acts(scenario.steps[s]))
      if (act.do === "draw" && act.el.type === "list" && (act.el as { aside?: boolean }).aside) return { id: act.el.id, step: s };
  return null;
}

/** A passage through the plan: before step `step`, at its beat `beat` (null: before the
 * step's first segment); `title`: the section it opens when it is not the step's first one. */
export interface Passage {
  step: number;
  beat: number | null;
  title?: string;
  // R48: the step's own passage, played after the beats at its head that close the step
  // before (the take-up of a wrong answer, `reprise` of the step): said as the one at the start
  head?: true;
}

/** R48 (trial of 15/12, 17 h 40: « il dit une dernière phrase sur l'étape d'avant après le
 * passage »): the beats at the head of a step that still belong to the step before it (Q5: the
 * take-up « il fallait… », set by the API). */
export function closingBeats(step: Scenario["steps"][number]): number {
  const n = (step as { reprise?: unknown }).reprise;
  return typeof n === "number" && n > 0 ? Math.min(Math.floor(n), step.beats.length - 1) : 0;
}

/** The passages: before each section opened after the first one, once the « Au programme »
 * is drawn. S11g2: a step that opens two sections has two passages (the second one before the
 * beat that opens it, its text from the section's title). */
export function passages(scenario: Scenario): Passage[] {
  const prog = programme(scenario);
  if (!prog) return [];
  const out: Passage[] = [];
  let first = true;
  scenario.steps.forEach((step, s) => {
    if (isMini(step.id)) return; // S13d: a mini-step is not a section of the plan
    // S13d: the rest of a cut step (`q1t`) has no entry of its own in the plan: its title
    let inStep = isPiece(step.id) ? 1 : 0;
    const closing = closingBeats(step);
    step.beats.forEach((beat, b) => {
      for (const act of beat.do ?? []) {
        if (act.do !== "section") continue;
        if (!first && s > prog.step)
          out.push(inStep > 0 ? { step: s, beat: b, title: unprefixed((act as { title: string }).title) }
            : closing > 0 && b > 0 ? { step: s, beat: b, head: true } // R48: after what closes the step before
            : { step: s, beat: null });
        first = false;
        inStep++;
      }
    });
  });
  return out;
}

/** Indexes of the steps preceded by a passage (see `passages`). */
export function transitionSteps(scenario: Scenario): number[] {
  return [...new Set(passages(scenario).map((x) => x.step))];
}

/** The lesson with its passages through the plan. `on`: the camera follows the lesson. */
export function withTransitions(lesson: Segment[], scenario: Scenario, on: boolean, voices?: VoiceMap): Segment[] {
  const all = passages(scenario);
  if (!all.length) return lesson;
  const atStart = new Set(all.filter((x) => x.beat === null).map((x) => x.step));
  const atBeat = new Map(all.filter((x) => x.beat !== null && !x.head).map((x) => [`${x.step}:${x.beat}`, x.title ?? ""]));
  const atHead = new Set(all.filter((x) => x.head).map((x) => `${x.step}:${x.beat}`)); // R48
  const out: Segment[] = [];
  let last = -1;
  const passage = (seg: Segment, title: string, said: BeatVoice | null): Segment => {
    const dur = !on ? 0 : said ? TRANSITION_LEAD + said.duration + TRANSITION_TAIL : TRANSITION_SILENT;
    const tick: [number, number] = on ? TICK : [0, 0];
    const t: Segment = {
      step: seg.step,
      stepId: seg.stepId,
      kind: "transition",
      index: 0,
      say: nextText(title),
      dur,
      acts: [{ act: { do: "next-section" }, t0: tick[0], t1: tick[1] }],
    };
    if (on && said) {
      t.audio = { url: said.url, duration: said.duration, at: TRANSITION_LEAD };
      if (said.words) t.words = said.words.map((w) => ({ ...w, start: w.start + TRANSITION_LEAD, end: w.end + TRANSITION_LEAD }));
    }
    return t;
  };
  const own = (seg: Segment): Segment => {
    // R48: the method question the code added opens the section of the step after it: its title
    const named = offProgramme(scenario.header.plan).get(seg.stepId) ?? seg.stepId;
    const title = scenario.header.plan.find((p) => p.id === named)?.title ?? "";
    const v = voices?.get(seg.stepId);
    return passage(seg, title, v && v !== "none" ? (v.announce ?? null) : null);
  };
  for (const seg of lesson) {
    if (seg.step !== last && atStart.has(seg.step)) out.push(own(seg));
    const key = `${seg.step}:${seg.index}`;
    if (seg.kind === "beat" && atHead.has(key)) out.push(own(seg)); // R48: after the take-up
    if (seg.kind === "beat" && atBeat.has(key)) out.push(passage(seg, atBeat.get(key)!, null)); // said without voice (S11g2)
    last = seg.step;
    out.push(seg);
  }
  return out;
}

/** The view showing the « Au programme » (its card in the margin), the notebook's width. */
export function programmeView(scenario: Scenario, layout: Layout | undefined, viewW: number, viewH: number): Box | null {
  const prog = programme(scenario);
  const lay = prog && layout?.els[prog.id];
  if (!prog || !lay || !layout?.cahier) return null;
  const card = (lay as { aside?: Box }).aside ?? (lay as { box: Box }).box;
  const y = Math.max(0, Math.min(layout.cahier.height - viewH, card[1] + card[3] / 2 - viewH / 2));
  return [0, y, viewW, viewH];
}

/** C3: the card of the « Au programme » in the notebook (the sticky note behind its title and
 * its list), and the ids of the elements written on it. Null without one. */
export function programmeCard(scenario: Scenario, layout: Layout | undefined): { box: Box; ids: string[] } | null {
  const prog = programme(scenario);
  if (!prog || !layout?.cahier) return null;
  const ids: string[] = [];
  let top = Infinity, bottom = -Infinity, left = Infinity, right = -Infinity;
  for (const act of acts(scenario.steps[prog.step])) {
    if (act.do !== "draw" || !(act.el as { aside?: boolean }).aside) continue;
    ids.push(act.el.id);
    const card = (layout.els[act.el.id] as { aside?: Box } | undefined)?.aside; // one card may hold several blocks
    if (!card) continue;
    left = Math.min(left, card[0]); top = Math.min(top, card[1]);
    right = Math.max(right, card[0] + card[2]); bottom = Math.max(bottom, card[1] + card[3]);
  }
  return top < bottom ? { box: [left, top, right - left, bottom - top], ids } : null;
}

/** S13g: a lesson « au fil » waits at the end of step `last` for the next one, not written yet.
 * When that step opens the next section of the plan (a passage comes before it: a section is
 * already open and the next item of the plan is a step of the plan, not a mini-step), its id:
 * the camera waits on the « Au programme », the next item highlighted, instead of on the end of
 * the step. Null otherwise. Each step of the plan opens one section (the « Au programme » lists
 * the plan). */
export function waitsOnPlan(scenario: Scenario, last: string): string | null {
  const prog = programme(scenario);
  const at = scenario.steps.findIndex((s) => s.id === last);
  if (!prog || at < prog.step) return null;
  const opened = scenario.steps.slice(0, at + 1).some((s) => !isMini(s.id) && acts(s).some((a) => a.do === "section"));
  if (!opened) return null;
  const plan = scenario.header.plan;
  const owner = isPiece(last) && last.endsWith("t") ? last.slice(0, -1) : last; // `q1t`: after `q1`
  const k = plan.findIndex((p) => p.id === owner);
  const next = k >= 0 ? plan[k + 1] : undefined;
  if (k >= 0 && offProgramme(plan).has(plan[k].id)) return null; // R48: its section is already open
  if (!next || isPiece(next.id) || scenario.steps.some((s) => s.id === next.id)) return null;
  return next.id;
}

/** S13g: the board while the camera waits on the plan (see `waitsOnPlan`), until the tick of
 * the passage: the « Au programme » shows the next item highlighted, the one before ticked. */
export function planAhead(state: BoardState): BoardState {
  if (!state.els.some((e) => e.aside)) return state;
  return { ...state, els: state.els.map((e) => (e.aside && !e.aside.ended ? { ...e, aside: { ...e.aside, current: e.aside.current + 1, p: 1 } } : e)) };
}

/** R48 (2nd trial of 15/12, A): the board of a finished lesson until the tutor, back on the
 * « Au programme », ticks its last line: that line still in progress (highlighted). */
export function planBeforeEnd(state: BoardState): BoardState {
  if (!state.els.some((e) => e.aside?.ended)) return state;
  return { ...state, els: state.els.map((e) => (e.aside?.ended ? { ...e, aside: { ...e.aside, ended: false } } : e)) };
}
