// S11f: the passage from one section of the notebook to the next through the plan. Before each
// step that opens a section (the first one excepted), a short segment `transition`:
// 1. the camera goes to the « Au programme » of the margin, the finished item is ticked (felt
//    pen) and the next one highlighted (`next-section`, lib/board/state.ts);
// 2. the tutor says « Étape suivante : <title of the plan> » (said by the API with the step,
//    `announce` of its voice; without voice the text is only shown);
// 3. the camera comes back where the writing goes on (the view of the next beat).
// About 3 s (pace.TRANSITION_S in Python). It plays only when the lesson has its « Au programme » and the camera follows
// the lesson (« Suivez-moi »); otherwise the segment lasts 0 s (the tick is made at once).
import type { Box, Layout } from "@/lib/board/prepared";
import type { Segment } from "@/lib/board/timing";
import type { Scenario } from "@/lib/scenario/types";

import type { VoiceMap } from "./voice";

export const TRANSITION_LEAD = 0.9; // s at 1x: camera to the plan, then the tick, before the voice
export const TRANSITION_TAIL = 0.6; // s at 1x: the camera comes back after the voice
export const TRANSITION_SILENT = 3.0; // s at 1x: the passage without voice
export const TICK: [number, number] = [0.4, 0.85]; // s into the passage: the tick is traced

/** « Étape suivante : a. » from a title of the plan (tutors.next_text in Python). */
export function nextText(title: string): string {
  let t = title.trim().replace(/\.$/, "");
  if (!(t.length > 1 && t[1] === t[1].toUpperCase() && t[1] !== t[1].toLowerCase())) t = t.charAt(0).toLowerCase() + t.slice(1);
  return t ? `Étape suivante : ${t}.` : "";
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

/** Indexes of the steps preceded by a passage: they open a section, after the first section
 * and once the « Au programme » is drawn. */
export function transitionSteps(scenario: Scenario): number[] {
  const prog = programme(scenario);
  if (!prog) return [];
  const out: number[] = [];
  let first = true;
  scenario.steps.forEach((step, s) => {
    if (!acts(step).some((a) => a.do === "section")) return;
    if (!first && s > prog.step) out.push(s);
    first = false;
  });
  return out;
}

/** The lesson with its passages through the plan. `on`: the camera follows the lesson. */
export function withTransitions(lesson: Segment[], scenario: Scenario, on: boolean, voices?: VoiceMap): Segment[] {
  const steps = new Set(transitionSteps(scenario));
  if (!steps.size) return lesson;
  const out: Segment[] = [];
  let last = -1;
  for (const seg of lesson) {
    if (seg.step !== last && steps.has(seg.step)) {
      const id = seg.stepId;
      const title = scenario.header.plan.find((p) => p.id === id)?.title ?? "";
      const v = voices?.get(id);
      const said = v && v !== "none" ? (v.announce ?? null) : null;
      const dur = !on ? 0 : said ? TRANSITION_LEAD + said.duration + TRANSITION_TAIL : TRANSITION_SILENT;
      const tick: [number, number] = on ? TICK : [0, 0];
      const t: Segment = {
        step: seg.step,
        stepId: id,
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
      out.push(t);
    }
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
