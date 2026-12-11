// O1: the times of an oral intervention, from the end of the student's speech (the last words
// heard): the final text sent, the decision received, the first sentence of the answer played,
// the lesson resumed. One record a turn, sent to the API (POST …/intervention/temps: journal and
// /cout → interventions[].temps). A typed intervention is not measured (nothing begun).

export type OralMark = "texte_final" | "decision" | "premiere_phrase" | "reprise";
export type OralRecord = Partial<Record<OralMark, number>> & { tour?: number };

export class OralTimes {
  private t0: number | null = null;
  private marks: Partial<Record<OralMark, number>> = {};
  private tour: number | undefined;

  constructor(
    private now: () => number = () => performance.now(),
    public sink: ((r: OralRecord) => void) | null = null,
  ) {}

  /** The student's speech ended at `endAt` (his last words); the final text goes now. A turn
   * still open (never resumed nor closed) is sent as it is first. */
  begin(endAt: number): void {
    if (this.t0 !== null) this.finish();
    this.t0 = Math.min(endAt, this.now());
    this.marks = {};
    this.tour = undefined;
    this.mark("texte_final");
  }

  /** R19: ms since the end of the speech (null: no speech measured, a sentence typed). */
  elapsed(): number | null {
    return this.t0 === null ? null : Math.max(0, Math.round(this.now() - this.t0));
  }

  get active(): boolean {
    return this.t0 !== null;
  }

  /** The turn (C3) this intervention is: its times join that intervention on the API. */
  attach(tour: number): void {
    if (this.t0 !== null && this.tour === undefined) this.tour = tour;
  }

  /** The first time only (the first sentence played, not the next ones). */
  mark(name: OralMark): void {
    if (this.t0 === null || this.marks[name] !== undefined) return;
    this.marks[name] = Math.max(0, Math.round(this.now() - this.t0));
  }

  /** The answer is over (`resumed`: the lesson goes on now): the record, sent once. */
  finish(resumed = false): OralRecord | null {
    if (this.t0 === null) return null;
    if (resumed) this.mark("reprise");
    const out: OralRecord = { ...this.marks, ...(this.tour !== undefined ? { tour: this.tour } : {}) };
    this.t0 = null;
    this.marks = {};
    this.tour = undefined;
    this.sink?.(out);
    return out;
  }
}

/** The one clock of the lesson screen (the listening, the answer and the resume share it). */
export const oralTimes = new OralTimes();

/** Sends a record to the API of the lesson `id` (never blocks, never fails the lesson). */
export function postOralTimes(id: string, r: OralRecord, f: typeof fetch = fetch): void {
  void f(`/api/generation/fil/${id}/intervention/temps`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(r),
  }).catch(() => undefined);
}
