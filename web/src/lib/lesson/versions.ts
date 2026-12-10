// C3 (DECISIONS 10/12 14 h 30; « Contrôle conversationnel », sections 04, 05 and 07): nothing old
// is ever played after an interruption. Three version numbers:
// - the plan revision (`lessonRevision`), allocated by the API at each change of plan or jump
//   (`revision` of its answers): a step written for an older revision is never played;
// - the board revision (`boardRevision`), allocated here at each action that changes the board
//   (erased, undone, redone, back to a step): a step that relies on an element no longer on the
//   board is thrown away before it starts and written again without it;
// - the student's turn (`turnEpoch`), at each intervention: an answer to an older turn is
//   ignored (nothing said, nothing done).
// Pure, tested by Vitest (with a simulated clock).
import type { Scenario } from "@/lib/scenario/types";

type Step = Scenario["steps"][number];

/** The versions that produced an item (a step, a voice, a question). */
export interface Stamp {
  lesson: number;
  turn?: number;
}

export interface Versions {
  lesson: number;
  board: number;
  turn: number;
}

export const START_VERSIONS: Versions = { lesson: 0, board: 0, turn: 0 };

/** The item was produced for the active plan (and, when it has one, for the active turn). */
export function current(stamp: Stamp | undefined, v: Versions): boolean {
  if (!stamp) return true; // older answers (no revision): taken as current, as before C3
  if (stamp.lesson < v.lesson) return false;
  return stamp.turn === undefined || stamp.turn === v.turn;
}

/** The revision an answer of the API carries (`revision`), or undefined. */
export function revisionOf(body: Record<string, unknown> | null | undefined): number | undefined {
  const r = body?.revision;
  return typeof r === "number" && Number.isInteger(r) && r >= 0 ? r : undefined;
}

const base = (id: string) => id.split(".")[0];

/** The elements a step relies on without drawing them itself: what it points at, circles,
 * erases, strikes, reveals, writes next to or inside (the programme aside). */
export function stepNeeds(step: Step): string[] {
  const drawn = new Set<string>();
  const used = new Set<string>();
  for (const beat of step.beats ?? []) {
    for (const raw of (beat.do ?? []) as unknown[]) {
      const act = raw as { do?: string; id?: unknown; ids?: unknown; el?: { id?: unknown; in?: unknown; at?: { near?: unknown } } };
      if (act.do === "draw" && act.el) {
        if (typeof act.el.id === "string") drawn.add(act.el.id);
        if (typeof act.el.in === "string") used.add(act.el.in);
        if (typeof act.el.at?.near === "string") used.add(base(act.el.at.near));
        continue;
      }
      if (typeof act.id === "string") used.add(base(act.id));
      if (Array.isArray(act.ids)) for (const i of act.ids) if (typeof i === "string") used.add(base(i));
    }
  }
  return [...used].filter((id) => !drawn.has(id) && !id.startsWith("g_prog"));
}

/** What a step relies on that the student erased (empty: it may be played). */
export function missingOnBoard(step: Step, wiped: readonly string[]): string[] {
  if (!wiped.length) return [];
  const gone = new Set(wiped);
  return stepNeeds(step).filter((id) => gone.has(id));
}

/** The student's turns: each intervention begins a new one; an answer to an older turn is
 * late. An answer prepared while the student still speaks takes the turn it will become
 * (`next`), the same for every provisional try. */
export class Turns {
  private n = 0;

  get current(): number {
    return this.n;
  }

  get next(): number {
    return this.n + 1;
  }

  /** A new turn (an intervention, the student speaking over an answer). */
  begin(): number {
    this.n += 1;
    return this.n;
  }

  /** The turn `t` was taken over by a later one. */
  late(t: number): boolean {
    return t !== this.n;
  }
}

/** The board revision: one more at each change of what the board shows by the student's
 * actions (erased, undone, redone, back to a step). */
export function boardRevision(prev: { rev: number; key: string }, wiped: readonly string[], step: string): { rev: number; key: string } {
  const key = `${step}|${[...wiped].sort().join(",")}`;
  return key === prev.key ? prev : { rev: prev.rev + 1, key };
}

/** C3: the jump forward of an intervention (`plan.saut` of the API): the step it left and the
 * plan after it before the jump; null when the plan was not a jump. */
export function readJump(plan: unknown): { from: string; before: string[] } | null {
  const saut = (plan as { saut?: { de?: unknown; avant?: unknown } } | null | undefined)?.saut;
  if (!saut || typeof saut.de !== "string" || !saut.de || !Array.isArray(saut.avant)) return null;
  const before = saut.avant.filter((t): t is string => typeof t === "string" && !!t.trim()).slice(0, 8);
  return before.length ? { from: saut.de, before } : null;
}
