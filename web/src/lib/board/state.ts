// What the board shows at a moment of the lesson: a pure function of the position.
import { evaluate, type Env } from "@/lib/scenario/expr";
import type { Draw, Header, Question, Scenario } from "@/lib/scenario/types";

import { isPlayed, type Segment } from "./timing";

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
}

export interface BoardState {
  board: number; // index of the board shown
  seg: number;
  say: string;
  env: Env;
  els: ElState[]; // visible on the shown board, in drawing order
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

/** State of the board at `pos`; solutions are played only for the steps in `shown`. */
export function stateAt(
  scenario: Scenario,
  lesson: Segment[],
  pos: Position,
  shown: ReadonlySet<string>,
): BoardState {
  const values = initialValues(scenario.header);
  const els = new Map<string, ElState>();
  let board = -1;
  let order = 0;
  let lastStep = -1;
  for (let i = 0; i <= pos.seg && i < lesson.length; i++) {
    const seg = lesson[i];
    if (!isPlayed(seg, shown)) continue;
    if (seg.step !== lastStep) {
      // end of the previous step: its "À toi" box goes away
      for (const e of els.values()) if (e.isAsk) els.delete(e.id);
      lastStep = seg.step;
      if (scenario.steps[seg.step].board) {
        board++;
      }
    }
    const t = i === pos.seg ? pos.t : Infinity;
    for (const timed of seg.acts) {
      if (t < timed.t0) break;
      const p = timed.t1 > timed.t0 ? clamp01((t - timed.t0) / (timed.t1 - timed.t0)) : 1;
      const act = timed.act;
      switch (act.do) {
        case "draw":
          els.set(act.el.id, {
            id: act.el.id,
            el: act.el,
            isAsk: false,
            board,
            order: order++,
            seg: i,
            draw: p,
            fade: !!act.fade,
            erase: 0,
            hl: null,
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
          });
          break;
        }
        case "erase":
          for (const id of act.ids) {
            const e = els.get(id);
            if (!e) continue;
            if (p >= 1) els.delete(id);
            else e.erase = p;
          }
          break;
        case "highlight": {
          const e = els.get(act.id);
          if (e) e.hl = { color: act.color ?? null, p };
          break;
        }
        case "set":
          values[act.var] = act.value;
          break;
        default:
          break; // point (Gribou, S14), animate and clock (S05)
      }
    }
  }
  const seg = lesson[pos.seg];
  return {
    board: Math.max(0, board),
    seg: pos.seg,
    say: seg?.say ?? "",
    env: headerEnv(scenario.header, values),
    els: [...els.values()].filter((e) => e.board === board).sort((a, b) => a.order - b.order),
  };
}
