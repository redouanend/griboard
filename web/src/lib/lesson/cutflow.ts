// S13w: what follows a cut is one fixed sequence, held by one state in the browser:
// silence → reaction (short, cached) → answer (one only) → check (« C'est plus clair ? »,
// optional) → back (« Je reprends : … ») → lesson (the start of the sentence cut).
// A phase never comes back; a new cut during the sequence replaces it (a new number: whatever
// the cut answer still had to say is dropped), it is never added to it. Pure, tested by Vitest.

export const CUT_PHASES = ["silence", "reaction", "answer", "check", "back"] as const;
export type CutPhase = (typeof CUT_PHASES)[number];

export interface FlowMark {
  gen: number;
  phase: CutPhase | "lesson";
  t: number; // ms
}

export class CutFlow {
  private gen = 0;
  private at = -1; // index in CUT_PHASES; -1: the lesson plays
  readonly log: FlowMark[] = [];

  constructor(private now: () => number = () => (typeof performance === "undefined" ? Date.now() : performance.now())) {}

  get phase(): CutPhase | "lesson" {
    return this.at < 0 ? "lesson" : CUT_PHASES[this.at]!;
  }

  /** The student cuts (the lesson, or the sequence of an earlier cut: replaced). */
  cut(): number {
    this.gen++;
    this.at = 0;
    this.mark();
    return this.gen;
  }

  /** The number of the cut being handled, a new one when none is (typed text, raised hand). */
  begin(): number {
    return this.at === 0 ? this.gen : this.cut();
  }

  /** This sequence is still the one going on. */
  live(gen: number): boolean {
    return this.at >= 0 && gen === this.gen;
  }

  /** Forward to `phase`; false (nothing to do or say): replaced, over, or already past it. */
  to(gen: number, phase: CutPhase): boolean {
    const i = CUT_PHASES.indexOf(phase);
    if (!this.live(gen) || i <= this.at) return false;
    this.at = i;
    this.mark();
    return true;
  }

  /** The lesson resumes (the only way back to it). */
  end(gen = this.gen): boolean {
    if (!this.live(gen)) return false;
    this.at = -1;
    this.mark();
    return true;
  }

  private mark(): void {
    this.log.push({ gen: this.gen, phase: this.phase, t: Math.round(this.now()) });
    if (this.log.length > 200) this.log.shift();
  }
}
