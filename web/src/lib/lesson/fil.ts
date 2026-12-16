// Lesson « au fil » (S08k2) on /lecon/nouvelle: the API writes the header and step 1
// (POST /generation/fil, server-sent events), then each step when the one before starts
// playing (POST /generation/fil/{id}/suite, one step ahead), knowing what the student did;
// a question of the student is a mini-step (POST /generation/fil/{id}/question). This module
// holds the state of such a lesson (pure, tested by Vitest); LiveLoader makes the calls.
import type { Scenario } from "@/lib/scenario/types";

type Header = Scenario["header"];
type Step = Scenario["steps"][number];
type PlanItem = Header["plan"][number];

export type FilMode = "interactif" | "expose";

/** What the student did at a step (sent with each call; texts are data for the model). */
export interface FilEvent {
  step: string;
  kind: "reponse" | "ne_sais_pas" | "indice" | "solution" | "question" | "intervention";
  text?: string;
  correct?: boolean | null;
  verdict?: "juste" | "presque" | "faux" | "hors_sujet"; // S12: told to the next step
  reply?: string; // S13: an intervention: what the tutor answered
}

export interface FilState {
  id: string;
  mode: FilMode;
  header: Header | null;
  steps: Step[];
  hidden: string[]; // steps whose solution was not shown (they take no place, S08k2)
  position: number | null; // place in the queue before the start
  started: boolean; // the start stream ended (valide or echec)
  status: "" | "valide" | "echec";
  reason: string;
  last: boolean; // the API said: nothing after the last step received
  busy: number; // calls in flight
  hold: number | null; // index of a step the lesson must not leave yet (a call may change what follows)
  holding: number; // calls in flight that hold the lesson (after an answer, a question, a mode change)
  holdRev: number; // ... and until a preparation of this revision is there
  error: string; // a step could not be written (« Réessayer la suite »)
  rev: number; // each change of what is laid out (steps, plan, hidden solutions)
  first?: PlanItem[]; // S13zb: the plan of the header, as the « Au programme » wrote it
  titles: string[]; // R4: every title the board took (the first one, then each other notion)
  // C3: the active plan revision (allocated by the API) and the revision each step was
  // written for: a step of an older revision is never played (asked again)
  lessonRev: number;
  revs: Record<string, number>;
  // C4: step 1 came by its first beat alone (validated): it is played, the lesson never leaves
  // it until the whole step 1 (same first beat) replaces it
  partial?: string | null;
  // R18: a mini-step written on the answer page still open when it was asked: mini-step -> the
  // first step of that page (the layout writes it there, under what is already written)
  pages?: Record<string, string>;
  // A2: an answer zone -> the element of the notebook it explains (written level with it)
  ancres?: Record<string, string>;
}

export const FIL_START: FilState = {
  id: "", mode: "interactif", header: null, steps: [], hidden: [], position: null, started: false,
  status: "", reason: "", last: false, busy: 0, hold: null, holding: 0, holdRev: 0, error: "", rev: 0,
  titles: [], lessonRev: 0, revs: {},
};

type Answer = { hold?: boolean; revision?: number };
/** S13b: a step cut by a mini-step asked at once (« Autrement », an action on a block). */
export interface Split { head: Step; tail: Step; beat: number }
export type FilAction =
  | { type: "session"; id: string; mode?: FilMode }
  | { type: "wait"; position: number }
  | { type: "header"; header: Header }
  | { type: "step"; step: Step; plan?: PlanItem[] } // the start's step 1
  // C4: step 1 by its first beat alone, the whole step follows. F1: any step (after `after`) or
  // mini-step (`mini`: placed as the mini-step will be) by the beats written so far
  | ({ type: "temps"; step: Step; after?: string; mini?: boolean; plan?: PlanItem[]; split?: Split; page?: string; ancre?: string } & Answer)
  | { type: "end"; status: "valide" | "echec" | "partiel"; reason?: string }
  | { type: "ask"; at: string; hold: boolean } // a call starts (`hold`: the lesson waits at `at`)
  | ({ type: "next"; after: string; step: Step; plan?: PlanItem[] } & Answer) // the step after `after`
  // a mini-step after `after`; S13b: `split`: the step `after` cut after a beat (head, the
  // mini-step, then the rest of the step `tail`)
  | ({ type: "mini"; after: string; step: Step; plan?: PlanItem[]; split?: Split; page?: string; ancre?: string; entiere?: Step } & Answer)
  | ({ type: "last"; after: string } & Answer) // nothing after `after`
  | ({ type: "failed"; reason: string } & Answer)
  | ({ type: "dropped" } & Answer) // out of date: a later call gives the step
  | { type: "decided"; step: string; shown: boolean }
  | { type: "mode"; mode: FilMode }
  // S13zb: the student wanted something else: the plan after `after` rewritten, the steps
  // received after it thrown away (the next one is asked again)
  // B0g: another notion: new title; R4: `cut`: the step `after` stopped after the beat being said
  | { type: "replan"; after: string; plan: PlanItem[]; title?: string; cut?: Step; revision?: number }
  // C3: the step `step` relies on elements the student erased: it and what follows are thrown
  // away before they start (the step is asked again, without them)
  | { type: "reject"; step: string }
  // S11g: a page loaded again takes up the lesson written so far (GET /generation/fil/{id})
  | { type: "restore"; id: string; mode?: FilMode; header: Header | null; steps: Step[]; hidden?: string[]; started: boolean; revision?: number; pages?: Record<string, string>; ancres?: Record<string, string> };

const withPlan = (header: Header | null, plan?: PlanItem[]): Header | null =>
  header && plan && plan.length ? { ...header, plan: plan as Header["plan"] } : header;

/** Steps up to `after` (included), then `step`: what came after `after` is replaced. */
function after(steps: Step[], id: string, step: Step): Step[] {
  const i = steps.findIndex((s) => s.id === id);
  return i < 0 ? steps : [...steps.slice(0, i + 1), step];
}

/** A call answered: one call less in flight; the lesson waits for the preparation of `rev`. */
function answered(state: FilState, ev: Answer, rev: number): FilState {
  const out = { ...state, busy: Math.max(0, state.busy - 1), rev };
  if (ev.hold) {
    out.holding = Math.max(0, state.holding - 1);
    out.holdRev = Math.max(state.holdRev, rev);
  }
  return out;
}

/** C3: an answer written for an older plan revision than the active one. */
const older = (state: FilState, ev: Answer): boolean => ev.revision !== undefined && ev.revision < state.lessonRev;

/** C3: the revision the step `id` was written for, and the active one (never lower). */
function stamped(state: FilState, id: string, revision: number | undefined): Pick<FilState, "lessonRev" | "revs"> {
  if (revision === undefined) return { lessonRev: state.lessonRev, revs: state.revs };
  return { lessonRev: Math.max(state.lessonRev, revision), revs: { ...state.revs, [id]: revision } };
}

export function filReducer(state: FilState, ev: FilAction): FilState {
  switch (ev.type) {
    case "session":
      return { ...state, id: ev.id, mode: ev.mode ?? state.mode };
    case "wait":
      return { ...state, position: ev.position };
    case "header":
      return { ...state, header: ev.header, first: state.first ?? ev.header.plan, titles: state.titles.length ? state.titles : [ev.header.title], position: null, rev: state.rev + 1 };
    case "temps": {
      if (ev.after) {
        // F1: placed as the whole step will be (no call answered yet: `busy` and `holding` stay)
        if (older(state, ev)) return state;
        const placed = filReducer({ ...state, busy: state.busy + 1 }, { ...ev, type: ev.mini ? "mini" : "next", after: ev.after, hold: false });
        return { ...placed, busy: state.busy, holdRev: state.holdRev, partial: ev.step.id };
      }
      if (state.steps.length) return state;
      return { ...state, steps: [ev.step], partial: ev.step.id, position: null, rev: state.rev + 1 };
    }
    case "step":
      // C4: the whole step 1 takes the place of its first beat (played, maybe)
      if (state.partial && state.steps.length === 1 && state.steps[0].id === ev.step.id) {
        return { ...state, steps: [ev.step], partial: null, header: withPlan(state.header, ev.plan), position: null, rev: state.rev + 1 };
      }
      if (state.steps.length) return state;
      return { ...state, steps: [ev.step], header: withPlan(state.header, ev.plan), position: null, rev: state.rev + 1 };
    case "end":
      return { ...state, started: true, status: ev.status === "valide" ? "valide" : "echec", reason: ev.reason ?? "", position: null };
    case "ask": {
      const out = { ...state, busy: state.busy + 1, error: "" };
      if (!ev.hold) return out;
      const i = state.steps.findIndex((s) => s.id === ev.at);
      return { ...out, holding: state.holding + 1, hold: i >= 0 ? i : state.hold };
    }
    case "mini": {
      if (state.partial === ev.step.id && ev.type === "mini") {
        // F1: the whole mini-step takes the place of its beats (played, maybe)
        let base: FilState = { ...state, partial: null };
        if (ev.entiere) {
          // its cut was given up: the step cut is whole again, its rest gone
          const tail = `${ev.step.id}t`;
          base = { ...base, steps: base.steps.filter((st) => st.id !== tail).map((st) => (st.id === ev.after ? ev.entiere! : st)) };
          return filReducer(base, { ...ev, entiere: undefined, split: undefined });
        }
        return filReducer(base, ev);
      }
      if (ev.ancre && state.ancres?.[ev.step.id] !== ev.ancre) {
        // A2: the zone of this answer is written level with this element of the notebook
        return filReducer({ ...state, ancres: { ...state.ancres, [ev.step.id]: ev.ancre } }, ev);
      }
      if (ev.page) {
        // R18: written on the page still open, right after its last mini-step: what comes after
        // it (the rest of a step cut, the step prepared) stays, played after the page
        if (older(state, ev)) return answered(state, ev, state.rev);
        const next = { ...answered(state, ev, state.rev + 1), ...stamped(state, ev.step.id, ev.revision) };
        const i = state.steps.findIndex((s) => s.id === ev.after);
        const steps = i < 0 ? [...state.steps, ev.step] : [...state.steps.slice(0, i + 1), ev.step, ...state.steps.slice(i + 1).filter((s) => s.id !== ev.step.id)];
        return { ...next, steps, header: withPlan(state.header, ev.plan), pages: { ...state.pages, [ev.step.id]: ev.page } };
      }
      if (!ev.split) return filReducer(state, { ...ev, type: "next" });
      if (older(state, ev)) return answered(state, ev, state.rev); // C3: an older plan
      const next = { ...answered(state, ev, state.rev + 1), ...stamped(state, ev.step.id, ev.revision) };
      const i = state.steps.findIndex((s) => s.id === ev.after);
      const steps = i < 0 ? state.steps : [...state.steps.slice(0, i), ev.split.head, ev.step, ev.split.tail];
      return { ...next, steps, header: withPlan(state.header, ev.plan), last: false };
    }
    case "next": {
      if (older(state, ev)) return answered(state, ev, state.rev); // C3: an older plan
      const next = { ...answered(state, ev, state.rev + 1), ...stamped(state, ev.step.id, ev.revision) };
      const partial = state.partial === ev.step.id ? null : state.partial; // F1: whole now
      return { ...next, steps: after(state.steps, ev.after, ev.step), header: withPlan(state.header, ev.plan), last: false, partial };
    }
    case "last": {
      if (older(state, ev)) return answered(state, ev, state.rev); // C3: the end of an older plan
      const i = state.steps.findIndex((s) => s.id === ev.after);
      const next = answered(state, ev, state.rev + 1);
      return { ...next, steps: i < 0 ? state.steps : state.steps.slice(0, i + 1), last: true };
    }
    case "failed":
      return { ...answered(state, ev, state.rev), error: ev.reason || "erreur" };
    case "dropped":
      return answered(state, ev, state.rev);
    case "decided": {
      if (ev.shown || state.hidden.includes(ev.step)) return state;
      // R46: the step after this question may be there already (asked at the verdict): the
      // lesson still waits for the preparation without the hidden solution
      const held = state.hold !== null && state.steps[state.hold]?.id === ev.step;
      return { ...state, hidden: [...state.hidden, ev.step], rev: state.rev + 1, ...(held ? { holdRev: Math.max(state.holdRev, state.rev + 1) } : {}) };
    }
    case "mode":
      return { ...state, mode: ev.mode };
    case "replan": {
      const i = state.steps.findIndex((st) => st.id === ev.after);
      if (i < 0 || !state.header || !ev.plan.length) return state;
      const planned = withPlan(state.header, ev.plan);
      // B0g (DECISIONS 10/12): another notion asked in the middle of the lesson: same board, its title updated
      const header = planned && ev.title?.trim() ? { ...planned, title: ev.title.trim() } : planned;
      const kept = state.steps.slice(0, i + 1);
      if (ev.cut && ev.cut.id === ev.after) kept[i] = ev.cut;
      const hidden = ev.cut ? state.hidden.filter((h) => h !== ev.after) : state.hidden;
      const titles = header && header.title !== state.header.title ? [...new Set([...state.titles, state.header.title, header.title])] : state.titles;
      const lessonRev = ev.revision === undefined ? state.lessonRev : Math.max(state.lessonRev, ev.revision);
      // R48 (2nd trial of 15/12: « oui » to the exercise offered, then the board loaded for
      // ever): the steps kept belong to the new plan too. Stamped with the revision they were
      // written for (every step of the real API is), they stayed « older » than the new one
      // and `playable` never let the lesson past the first of them: the exercise, though
      // written, was never played. They take the new revision.
      const revs = lessonRev > state.lessonRev
        ? { ...state.revs, ...Object.fromEntries(kept.filter((st) => st.id in state.revs).map((st) => [st.id, lessonRev])) }
        : state.revs;
      return { ...state, first: state.first ?? state.header.plan, header, steps: kept, hidden, titles, last: false, rev: state.rev + 1, lessonRev, revs };
    }
    case "reject": {
      const i = state.steps.findIndex((st) => st.id === ev.step);
      if (i <= 0) return state; // never the first step (nothing to ask it after)
      const gone = new Set(state.steps.slice(i).map((st) => st.id));
      return { ...state, steps: state.steps.slice(0, i), hidden: state.hidden.filter((h) => !gone.has(h)), last: false, rev: state.rev + 1 };
    }
    case "restore": {
      const ids = new Set(ev.steps.map((st) => st.id));
      return {
        ...state, id: ev.id, mode: ev.mode ?? state.mode, header: ev.header, steps: ev.steps,
        hidden: (ev.hidden ?? []).filter((h) => ids.has(h)), position: null,
        started: ev.started, status: ev.started ? "valide" : state.status, rev: state.rev + 1,
        lessonRev: ev.revision ?? state.lessonRev,
        ...(ev.pages ? { pages: ev.pages } : {}),
        ...(ev.ancres ? { ancres: ev.ancres } : {}),
        titles: ev.header ? [...new Set([...state.titles, ev.header.title])] : state.titles,
      };
    }
    default:
      return state;
  }
}

/** The lesson received so far, for /scenario/preparer?partiel=1 (with what was played). */
type FilBody = { sans_solution: string[]; pages?: Record<string, string>; ancres?: Record<string, string> };
export function filScenario(state: FilState): (Scenario & { fil: FilBody }) | null {
  if (!state.header || !state.steps.length) return null;
  // R18: the mini-steps written on the page of another one (only those still in the lesson)
  const ids = new Set(state.steps.map((s) => s.id));
  const pages = Object.fromEntries(Object.entries(state.pages ?? {}).filter(([k, v]) => ids.has(k) && ids.has(v)));
  // A2: each answer zone level with the element it explains (zones still in the lesson)
  const ancres = Object.fromEntries(Object.entries(state.ancres ?? {}).filter(([k]) => ids.has(k)));
  const fil: FilBody = { sans_solution: state.hidden };
  if (Object.keys(pages).length) fil.pages = pages;
  if (Object.keys(ancres).length) fil.ancres = ancres;
  return { header: state.header, steps: state.steps, fil } as Scenario & { fil: FilBody };
}

/** How many steps the player may play: those prepared, but not past a step held while a
 * call or a preparation may still change what follows it (answer, question, mode). */
export function playable(state: FilState, preparedSteps: number, preparedRev: number): number {
  let n = Math.min(state.steps.length, preparedSteps);
  // C3: never past a step written for an older plan revision (it is asked again)
  const old = state.steps.findIndex((st) => (state.revs[st.id] ?? state.lessonRev) < state.lessonRev);
  if (old >= 0) n = Math.min(n, old);
  if (state.hold !== null && (state.holding > 0 || preparedRev < state.holdRev)) n = Math.min(n, state.hold + 1);
  if (state.partial) {
    // C4, F1: never past a step while only its first beats are there
    const i = state.steps.findIndex((st) => st.id === state.partial);
    n = Math.min(n, i < 0 ? n : i + 1);
  }
  return n;
}

/** The whole lesson was received and prepared: the player may end after its last step. */
export function filDone(state: FilState, preparedSteps: number, preparedRev: number): boolean {
  return state.last && state.busy === 0 && preparedRev >= state.rev && preparedSteps >= state.steps.length;
}

/** The answer of /suite or /question as an action. */
export function filAnswer(kind: "suite" | "question", at: string, body: Record<string, unknown>, hold = false, stale = false): FilAction {
  if (stale || body.type === "stale") return { type: "dropped", hold };
  // R11: asked about a step a mini-step was inserted after meanwhile: the API says after which
  // step its answer goes (never the mini-step thrown away)
  if (typeof body.apres === "string" && body.apres) at = body.apres;
  // C3: the plan revision the answer was written for (an older one is dropped by the reducer)
  const r = body.revision;
  const revision = typeof r === "number" && Number.isInteger(r) && r >= 0 ? r : undefined;
  const rv = revision === undefined ? {} : { revision };
  if (body.type === "end") return { type: "last", after: at, hold, ...rv };
  if (body.type === "step" && body.step) {
    const step = body.step as Step;
    const plan = body.plan as PlanItem[] | undefined;
    const split = body.split as Split | undefined;
    const page = typeof body.page === "string" && body.page ? body.page : undefined; // R18
    const ancre = typeof body.ancre === "string" && body.ancre ? { ancre: body.ancre.slice(0, 60) } : {}; // A2
    if (kind === "question" && page) return { type: "mini", after: at, step, plan, hold, ...rv, page, ...ancre };
    const entiere = body.entiere && typeof body.entiere === "object" ? { entiere: body.entiere as Step } : {}; // F1
    if (kind === "question") return { type: "mini", after: at, step, plan, hold, ...rv, ...ancre, ...entiere, ...(split?.head && split.tail ? { split } : {}) };
    return { type: "next", after: at, step, plan, hold, ...rv };
  }
  return { type: "failed", reason: String(body.reason ?? body.detail ?? "erreur"), hold };
}

/** F1: a line {"type": "temps"} of …/suite/flux or …/intervention/etape/flux as an action: the
 * step made of the beats written so far, placed as the whole step will be; null when unusable. */
export function filTemps(kind: "suite" | "question", at: string, body: Record<string, unknown>): FilAction | null {
  const placed = filAnswer(kind, at, { ...body, type: "step" });
  if (placed.type !== "next" && placed.type !== "mini") return null;
  const { type, ...rest } = placed;
  if ("entiere" in rest) delete (rest as { entiere?: Step }).entiere;
  return { ...rest, type: "temps", mini: type === "mini", hold: false };
}

/** S13b: the voice of a step cut by a mini-step: its beats up to the cut stay with the head,
 * the others (and the solution) go to the rest of the step; null when there is no voice yet. */
export function splitVoice<V extends { sig: string; beats: unknown[]; solution: unknown[] }>(
  old: V | "none" | undefined, split: Split, sigs: { head: string; tail: string },
): { head: V; tail: V } | null {
  if (!old || old === "none") return null;
  return {
    head: { ...old, sig: sigs.head, beats: old.beats.slice(0, split.beat + 1), solution: [] },
    tail: { ...old, sig: sigs.tail, beats: old.beats.slice(split.beat + 1), announce: null },
  };
}

/** R4: the step cut by a change of notion (`coupe` of the intervention), if it is `at`. */
export function readCut(raw: unknown, at: string): { step: Step; beat: number } | null {
  const c = raw as { step?: { id?: unknown; beats?: unknown }; beat?: unknown } | null | undefined;
  if (!c?.step || c.step.id !== at || !Array.isArray(c.step.beats) || !c.step.beats.length) return null;
  if (typeof c.beat !== "number" || c.beat < 0) return null;
  return { step: c.step as unknown as Step, beat: c.beat };
}

/** S13b: the first element a mini-step draws (the line to the block it is about starts there). */
export function firstDrawn(step: Step): string | null {
  for (const beat of step.beats) {
    for (const act of beat.do ?? []) {
      const el = (act as { do?: string; el?: { id?: string; in?: string | null } }).el;
      if ((act as { do?: string }).do === "draw" && el?.id && !el.in) return el.id;
    }
  }
  return null;
}
