// What the board shows at a moment of the lesson: a pure function of the position.
import { isMini } from "@/lib/lesson/sync";
import { evaluate, type Env } from "@/lib/scenario/expr";
import type { Draw, Header, Mark, Question, Scenario } from "@/lib/scenario/types";

import { isPlayed, type Segment } from "./timing";
import { buildTracks, isMoving, lessonTime, valuesAt, type Tracks } from "./vars";

export type Element = Draw["el"];

export interface ElState {
  id: string;
  el: Element | Question;
  isAsk: boolean;
  board: number;
  order: number;
  seg: number; // segment where it was drawn
  draw: number; // 0..1: traced / written so far
  fade: boolean;
  erase: number; // 0..1: fading out (1: gone)
  hl: { color: string | null; p: number } | null;
  strike: number; // 0..1: struck through so far (cahier)
  itemStrike?: { items: number[]; p: number }; // S13zb: lines of a list struck (« Au programme »)
  aside?: AsideProgress; // an aside list (S08i): where the lesson is in its items
}

/** Progress of an aside list whose items match the sections, same rank (S08i): `current` is
 * the item of the section in progress (highlighted), items before it are ticked, the last
 * tick traced as the title of the next section is written (`p`); at the end of the lesson,
 * the item in progress is ticked too. */
export interface AsideProgress {
  current: number; // index of the section in progress (-1: none yet)
  p: number; // 0..1: title of that section written so far
  ended: boolean;
  // S13zb: the section rank of each item (null: a line struck by a change of plan); the
  // « Au programme » may then be several lists, read in order. Absent: the item's own index
  ranks?: (number | null)[];
}

/** Items of an aside list ticked (and the progress of the last tick) and the item in progress. */
export function asideMarks(a: AsideProgress, items: number): { ticks: number[]; current: number | null } {
  const ticks: number[] = [];
  const done = a.ended ? a.current + 1 : a.current;
  if (a.ranks) {
    for (let k = 0; k < items; k++) {
      const r = a.ranks[k];
      ticks.push(r === null || r === undefined || r >= done ? 0 : a.ended || r < done - 1 ? 1 : a.p);
    }
    const at = a.ranks.indexOf(a.current);
    return { ticks, current: !a.ended && a.current >= 0 && at >= 0 && at < items ? at : null };
  }
  for (let k = 0; k < Math.min(done, items); k++) ticks.push(a.ended || k < done - 1 ? 1 : a.p);
  const current = !a.ended && a.current >= 0 && a.current < items ? a.current : null;
  return { ticks, current };
}

/** A felt-pen mark (S08g): traced while its sentence is said, it stays until its target goes. */
export interface MarkState {
  key: string; // markKey(act): its entry in layout.marks
  act: Mark;
  target: string; // the element it is on (the first piece of an engine part)
  p: number; // 0..1: traced so far
}

/** Key of a mark in the resolved layout (api/app/scenario/marks.py, mark_key). */
export function markKey(act: Mark): string {
  return `${act.do}|${act.id}|${act.text ?? ""}|${act.nth ?? 1}`;
}

export const MARK_KINDS = new Set(["circle", "underline", "mark", "box", "tick", "cross"]);

export interface BoardState {
  board: number; // index of the board shown
  seg: number;
  say: string;
  time: number; // lesson time (seconds at 1x, played segments only)
  values: Env; // the animated variables alone
  env: Env; // constants, variables and defs
  moving: boolean; // a variable is changing at this instant
  els: ElState[]; // visible on the shown board, in drawing order
  marks: MarkState[]; // on the elements shown, in tracing order
}

export interface Position {
  seg: number;
  t: number; // seconds at 1x since the start of the segment
}

const clamp01 = (x: number) => Math.min(1, Math.max(0, x));

/** Constants, variables and the defs computed from them (header_env in Python). */
export function headerEnv(header: Header, values: Env): Env {
  const env: Env = {};
  for (const c of header.consts ?? []) env[c.name] = c.value;
  Object.assign(env, values);
  for (const d of header.defs ?? []) {
    try {
      env[d.name] = evaluate(d.expr, env);
    } catch {
      env[d.name] = NaN;
    }
  }
  return env;
}

export function initialValues(header: Header): Env {
  const values: Env = {};
  for (const v of header.vars ?? []) values[v.name] = v.init;
  return values;
}

/** End of a step (validator's replay too): the "À toi" box goes away, and so do the
 * highlight bands (a band draws the eye to the moment, not to the rest of the lesson). */
function endStep(els: Map<string, ElState>): void {
  for (const e of els.values()) {
    if (e.isAsk) els.delete(e.id);
    else e.hl = null;
  }
}

/** Drawing order of an element: a filled area on a plot (polygon `on` an axes) goes just above
 * its axes, under the lines and curves of the plot, so they never show through its
 * translucent fill (areas of a graph, 14 in the r4 review); areas keep their own order. */
function underCurves(el: Element, els: Map<string, ElState>, order: number): number {
  if (el.type !== "polygon" || !el.on || !el.fill) return order;
  const ax = els.get(el.on);
  return ax ? ax.order + (order + 1) / 1e6 : order;
}

/** State of the board at `pos`; solutions are played only for the steps in `shown`. The
 * variables come from `tracks` (vars.ts), built from the same lesson and `shown`. `ended`: the
 * lesson is over, so its last step is too (its "À toi" box and its bands go away, as in the
 * validator's replay). */
export function stateAt(
  scenario: Scenario,
  lesson: Segment[],
  pos: Position,
  shown: ReadonlySet<string>,
  tracks: Tracks = buildTracks(scenario, lesson, shown),
  ended = false,
): BoardState {
  const time = lessonTime(tracks, pos);
  const values = valuesAt(tracks, time);
  const els = new Map<string, ElState>();
  let board = -1;
  let order = 0;
  let lastStep = -1;
  const sections = new Map<string, number>(); // step id -> sections written so far
  let section = -1; // index of the section in progress (S08i: aside lists)
  let sectionP = 1;
  let announced = 0; // S11f: passages through the plan whose section is not written yet
  const marks = new Map<string, MarkState>();
  for (let i = 0; i <= pos.seg && i < lesson.length; i++) {
    const seg = lesson[i];
    if (!isPlayed(seg, shown)) continue;
    if (seg.step !== lastStep) {
      // end of the previous step: its "À toi" box and its highlight bands go away
      endStep(els);
      lastStep = seg.step;
      if (scenario.steps[seg.step].board) {
        board++;
      }
    }
    const t = i === pos.seg ? pos.t : Infinity;
    for (const timed of seg.acts) {
      if (t < timed.t0) continue; // SN2: the drawings of a figure are staged (not in order)
      const p = timed.t1 > timed.t0 ? clamp01((t - timed.t0) / (timed.t1 - timed.t0)) : 1;
      const act = timed.act;
      switch (act.do) {
        case "draw":
          els.set(act.el.id, {
            id: act.el.id,
            el: act.el,
            isAsk: false,
            board,
            order: underCurves(act.el, els, order++),
            seg: i,
            draw: p,
            fade: !!act.fade,
            erase: 0,
            hl: null,
            strike: 0,
          });
          break;
        case "ask": {
          const step = scenario.steps[seg.step];
          const id = `ask:${step.id}`;
          els.set(id, {
            id,
            el: step.question!,
            isAsk: true,
            board,
            order: order++,
            seg: i,
            draw: p,
            fade: true,
            erase: 0,
            hl: null,
            strike: 0,
          });
          break;
        }
        case "next-section": // S11f: the passage through the plan ticks the item done
          section++;
          sectionP = p;
          announced++;
          break;
        case "section": {
          // cahier: the title is written as a text `section:<step id>:<k>` (timeline.py)
          const stepId = scenario.steps[seg.step].id;
          const k = sections.get(stepId) ?? 0;
          sections.set(stepId, k + 1);
          // S11f: the passage through the plan has already moved the plan on; S13d: a title in
          // a mini-step (`q1`) is not a section of the plan
          if (isMini(stepId)) {
            /* not counted */
          } else if (announced > 0) announced--;
          else {
            section++;
            sectionP = p;
          }
          const id = `section:${stepId}:${k}`;
          els.set(id, {
            id,
            el: { type: "text", id, text: act.title, size: "l" } as Element,
            isAsk: false,
            board,
            order: order++,
            seg: i,
            draw: p,
            fade: false,
            erase: 0,
            hl: null,
            strike: 0,
          });
          break;
        }
        case "strike":
          for (const id of act.ids) {
            const e = els.get(id);
            const items = (act as { items?: number[] | null }).items;
            if (e && items) e.itemStrike = { items: [...new Set([...(e.itemStrike?.items ?? []), ...items])], p };
            else if (e) e.strike = p;
          }
          break;
        case "erase":
          for (const id of act.ids) {
            // erasing a figure erases everything drawn in it (cahier)
            const inside = [...els.values()].filter((x) => (x.el as { in?: string | null }).in === id).map((x) => x.id);
            for (const x of [id, ...inside]) {
              const e = els.get(x);
              if (!e) continue;
              if (p >= 1) els.delete(x);
              else e.erase = Math.max(e.erase, p);
            }
          }
          break;
        case "highlight": {
          const e = els.get(act.id);
          if (e) e.hl = { color: act.color ?? null, p };
          break;
        }
        case "circle":
        case "underline":
        case "mark":
        case "box":
        case "cross":
        case "tick": {
          const key = markKey(act);
          marks.delete(key); // traced again: on top
          marks.set(key, { key, act, target: act.pieces?.[0] ?? act.id, p });
          break;
        }
        default:
          break; // point (Gribou, S14); set, animate and clock: vars.ts
      }
    }
  }
  if (ended) endStep(els);
  // S13zb: a change of plan strikes lines and writes a new list: ranks read across the lists
  const asides = [...els.values()].filter((e) => (e.el as { aside?: boolean }).aside && (e.el as Element).type === "list").sort((x, y) => x.order - y.order);
  const struck = asides.some((e) => e.itemStrike);
  let rank = 0;
  for (const e of asides) {
    e.aside = { current: section, p: sectionP, ended };
    if (struck) e.aside.ranks = (e.el as { items: string[] }).items.map((_, k) => (e.itemStrike?.items.includes(k) ? null : rank++));
  }
  const seg = lesson[pos.seg];
  return {
    board: Math.max(0, board),
    seg: pos.seg,
    say: seg?.say ?? "",
    time,
    values,
    env: headerEnv(scenario.header, values),
    moving: isMoving(tracks, time),
    els: [...els.values()].filter((e) => e.board === board).sort((a, b) => a.order - b.order),
    // a mark goes with its target (erased, or its figure erased)
    marks: [...marks.values()].filter((m) => els.get(m.target)?.board === board),
  };
}
