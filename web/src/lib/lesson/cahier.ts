// Lesson screen in "cahier" layout (S08e): the plan that ticks itself, the lesson kept for a
// later visit ("Leçon en pause — Prêt à reprendre ?"), and the simulated generation delays of the
// tests (?retard=…). Pure functions; the screen holds the state.
import { isPiece } from "./sync";
import { offProgramme } from "./titres";
import type { Scenario } from "@/lib/scenario/types";

import type { Segment } from "@/lib/board/timing";

export type PlanState = "done" | "current" | "todo";

/** State of each entry of the plan: the step being played is current; a step is ticked once
 * the lesson went past it (or the lesson is over). Entries without a step stay to do. */
export function planStates(scenario: Scenario, lesson: Segment[], seg: number, ended: boolean): PlanState[] {
  const cur = lesson[seg]?.stepId;
  const index = new Map(scenario.steps.map((s, i) => [s.id, i]));
  let curIndex = cur !== undefined ? (index.get(cur) ?? -1) : -1;
  // S13d: a mini-step (or the rest of a cut step) belongs to the step of the plan before it
  while (curIndex > 0 && isPiece(scenario.steps[curIndex].id)) curIndex--;
  // R48: a step that is no line of the programme (the method question the code added) belongs
  // to the step it opens: that line is current from the method question on
  const off = offProgramme(scenario.header.plan);
  const opened = new Map([...off].map(([id, host]) => [host, id] as const).reverse());
  return scenario.header.plan.map((entry) => {
    const i = index.get(entry.id);
    if (isPiece(entry.id) || off.has(entry.id)) return "todo"; // not shown (S13d)
    const start = index.get(opened.get(entry.id) ?? entry.id) ?? i;
    if (start === undefined) return "todo";
    const end = i ?? start;
    if (ended || end < curIndex) return "done";
    return start <= curIndex ? "current" : "todo";
  });
}

// --- Pause and resume ---------------------------------------------------------------------------

export interface Saved {
  seg: number;
  shown: string[];
  decided: string[];
  at: number; // ms since epoch
  step?: string; // SN4: the id of the step being played (the same lesson read again: `loadResumeAtStep`)
  ended?: true; // B0g (test of 10/12, point 9): the board was finished (« Reprendre »: the whole board)
}

export const RESUME_PREFIX = "griboard.reprise.";

/** The lesson kept for a later visit, if any (unreadable or out of the lesson: none). */
export function loadResume(storage: Pick<Storage, "getItem">, name: string, segments: number): Saved | null {
  try {
    const raw = JSON.parse(storage.getItem(RESUME_PREFIX + name) ?? "null");
    if (!raw || typeof raw !== "object") return null;
    const { seg, shown, decided, at, ended } = raw as Partial<Saved>;
    const strings = (x: unknown) => (Array.isArray(x) ? x.filter((v): v is string => typeof v === "string") : []);
    // B0g: a finished board is kept too (its last segment), whatever its length now
    if (ended === true && segments > 1) return { seg: segments - 1, shown: strings(shown), decided: strings(decided), at: typeof at === "number" ? at : 0, ended: true };
    if (typeof seg !== "number" || !Number.isInteger(seg) || seg <= 0 || seg >= segments) return null;
    return { seg, shown: strings(shown), decided: strings(decided), at: typeof at === "number" ? at : 0 };
  } catch {
    return null;
  }
}

/** SN4: the position kept under `name` by another shape of the same lesson (played « au fil »
 * with its opening steps, read again without them): the first segment of the step it was at. */
export function loadResumeAtStep(storage: Pick<Storage, "getItem">, name: string, segments: readonly { stepId: string }[]): Saved | null {
  try {
    const raw = JSON.parse(storage.getItem(RESUME_PREFIX + name) ?? "null") as Partial<Saved> | null;
    if (!raw || typeof raw.step !== "string") return null;
    const strings = (x: unknown) => (Array.isArray(x) ? x.filter((v): v is string => typeof v === "string") : []);
    if (raw.ended === true && segments.length > 1) {
      return { seg: segments.length - 1, shown: strings(raw.shown), decided: strings(raw.decided), at: typeof raw.at === "number" ? raw.at : 0, step: raw.step, ended: true };
    }
    const seg = segments.findIndex((s) => s.stepId === raw.step);
    if (seg <= 0) return null;
    return { seg, shown: strings(raw.shown), decided: strings(raw.decided), at: typeof raw.at === "number" ? raw.at : 0, step: raw.step };
  } catch {
    return null;
  }
}

export function saveResume(storage: Pick<Storage, "setItem">, name: string, saved: Saved): void {
  try {
    storage.setItem(RESUME_PREFIX + name, JSON.stringify(saved));
  } catch {
    // storage refused: the lesson starts again next time
  }
}

export function clearResume(storage: Pick<Storage, "removeItem">, name: string): void {
  try {
    storage.removeItem(RESUME_PREFIX + name);
  } catch {
    // nothing kept
  }
}

// --- Simulated generation delays (tests and demos) ----------------------------------------------

export type Delay =
  | { kind: "temps"; from: number; ms: number } // segments from `from` on come `ms` after the start
  | { kind: "figure"; id: string; ms: number }; // a figure's content comes `ms` after it is drawn

/** `?retard=temps:6:3000` or `?retard=figure:graphe:3000`; anything else: no delay. */
export function parseDelay(value: string | null | undefined): Delay | null {
  const m = /^(temps|figure):([\w.-]+):(\d{1,6})$/.exec(value ?? "");
  if (!m) return null;
  const ms = Number(m[3]);
  if (m[1] === "temps") {
    const from = Number(m[2]);
    return Number.isInteger(from) && from > 0 ? { kind: "temps", from, ms } : null;
  }
  return { kind: "figure", id: m[2], ms };
}
