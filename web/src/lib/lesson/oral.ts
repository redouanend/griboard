// O1: the times of an oral intervention, from the end of the student's speech (the last words
// heard): the final text sent, the decision received, the first sentence of the answer played,
// the lesson resumed. One record a turn, sent to the API (POST …/intervention/temps: journal and
// /cout → interventions[].temps). A typed intervention is not measured (nothing begun).

// Q1: the trace of the same intervention (what was heard, the board before and after, what the
// tutor said), sent with the times at its end (POST …/intervention/trace).

import { shownIds } from "./actions";

export type OralMark = "texte_final" | "decision" | "premiere_phrase" | "reprise" | "accuse"; // F1: accuse, the acknowledgement said
export type OralBoard = { ids: string[]; etape: string; temps: number };
export type OralTrace = {
  debut?: number; // wall clock (ms) of the end of the speech
  transcription?: string; // the final transcript
  nettoye?: string; // the text sent (cleaned, composed)
  provisoire?: string; // the last provisional transcript
  echo?: boolean; // filtered as the tutor's own voice
  ordre?: string; // a direct order recognised here
  annonce?: string; // what the tutor said
  avant?: OralBoard;
  apres?: OralBoard;
};
/** STT2: how the final text was decided (speech.ts `DoneHow`). */
export type FinalHow = "definitif" | "anticipe" | "remplace";
export type OralRecord = Partial<Record<OralMark, number>> & { tour?: number; trace?: OralTrace; fin_texte?: FinalHow };

/** Q1: the key of the last lesson traced in this browser (opened by /dev/traces). */
export const LAST_TRACED = "griboard.dev.traces";

/** Q1: the board of a trace: the ids visible (the programme and « À toi » left out), the step
 * played and the time in it (s, one decimal). */
export function oralBoard(els: readonly { id: string; draw: number; erase: number; isAsk?: boolean }[], wiped: readonly string[], etape: string, temps: number): OralBoard {
  return { ids: shownIds(els as Parameters<typeof shownIds>[0], wiped), etape, temps: Math.round(temps * 10) / 10 };
}

export class OralTimes {
  private t0: number | null = null;
  private marks: Partial<Record<OralMark, number>> = {};
  private tour: number | undefined;
  private trace: OralTrace = {};
  private heardSoFar = "";
  private how: FinalHow | undefined;
  /** Q1: the board as it is now (set by the lesson screen), read at the start and at the end. */
  public board: (() => OralBoard) | null = null;

  constructor(
    private now: () => number = () => performance.now(),
    public sink: ((r: OralRecord) => void) | null = null,
  ) {}

  /** The student's speech ended at `endAt` (his last words); the final text goes now. A turn
   * still open (never resumed nor closed) is sent as it is first. */
  begin(endAt: number, how?: FinalHow): void {
    if (this.t0 !== null) this.finish();
    this.t0 = Math.min(endAt, this.now());
    this.how = how; // STT2
    this.marks = {};
    this.tour = undefined;
    const before = this.board?.();
    this.trace = { debut: Date.now() - Math.max(0, Math.round(this.now() - this.t0)), ...(this.heardSoFar ? { provisoire: this.heardSoFar } : {}), ...(before ? { avant: before } : {}) };
    this.heardSoFar = "";
    this.mark("texte_final");
  }

  /** Q1: the last provisional words heard (kept for the next intervention). */
  heard(words: string): void {
    if (words.trim()) this.heardSoFar = words.trim().slice(0, 1000);
  }

  /** Q1: a part of the trace of the intervention being answered (nothing when none). */
  note(part: OralTrace): void {
    if (this.t0 === null) return;
    for (const [k, v] of Object.entries(part)) {
      if (v === undefined || v === "") continue;
      (this.trace as Record<string, unknown>)[k] = typeof v === "string" ? v.slice(0, k === "annonce" ? 1200 : 1000) : v;
    }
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
    const out: OralRecord = { ...this.marks, ...(this.tour !== undefined ? { tour: this.tour } : {}), ...(this.how ? { fin_texte: this.how } : {}), trace: this.trace };
    this.t0 = null;
    this.how = undefined;
    this.marks = {};
    this.tour = undefined;
    this.trace = {};
    this.sink?.(out);
    return out;
  }
}

/** The one clock of the lesson screen (the listening, the answer and the resume share it). */
export const oralTimes = new OralTimes();

/** Q1: the trace of a record, the board after it read `afterMs` later (the actions carried out,
 * the step gone back to), sent to the API of the lesson `id`; never blocks the lesson. */
export function postOralTrace(id: string, r: OralRecord, board: (() => OralBoard | undefined) | null, afterMs = 800, f: typeof fetch = fetch): void {
  const { trace = {}, tour, ...rest } = r;
  const temps = Object.fromEntries(Object.entries(rest).filter(([k]) => k !== "fin_texte")); // STT2: not a time
  setTimeout(() => {
    const apres = board?.();
    void f(`/api/generation/fil/${id}/intervention/trace`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...trace, ...(apres ? { apres } : {}), ...(tour !== undefined ? { tour } : {}), temps }),
    }).catch(() => undefined);
  }, afterMs);
}

/** Sends a record to the API of the lesson `id` (never blocks, never fails the lesson). */
export function postOralTimes(id: string, r: OralRecord, f: typeof fetch = fetch): void {
  void f(`/api/generation/fil/${id}/intervention/temps`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(r),
  }).catch(() => undefined);
}
