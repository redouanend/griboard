// F1: how fluid a lesson is, measured in the browser. Every time the player waits for what
// comes next (the beat or the step not written yet, or its voice not there yet): how long, and
// whether it was between two beats of the same step (« temps ») or between two steps
// (« etape »); a step that follows the one before without a wait counts 0 ms. And the freezes of
// the page (a frame of GEL_MS or more). Sent to the API at the end (POST …/fluidite: `/cout`
// gives the p50 and p95). Pure (the clock is given), tested by Vitest.

export const GEL_MS = 200; // a frame this long: the page froze (A2's limit for a glide)
const MAX_WAITS = 400;

export type Wait = { kind: "etape" | "temps"; ms: number };
export type FluidityReport = { attentes: Wait[]; gels: number; pire_gel_ms: number };

export class FluidityMeter {
  private waits: Wait[] = [];
  private since: number | null = null;
  private waitStep = "";
  private lastStep = "";
  private gels = 0;
  private worst = 0;

  constructor(private ignore: ReadonlySet<string> = new Set()) {}

  /** The player's state now: `loading` (waits for what is not written or said yet) or not, at
   * the step `stepId`, at time `now` (ms). */
  tick(loading: boolean, stepId: string, now: number): void {
    if (!stepId || this.ignore.has(stepId)) {
      this.since = null; // the opening: measured by the start (C4), not here
      this.lastStep = "";
      return;
    }
    if (loading) {
      if (this.since === null) {
        this.since = now;
        this.waitStep = stepId;
      }
      return;
    }
    if (this.since !== null) {
      const ms = Math.max(0, Math.round(now - this.since));
      this.push({ kind: stepId === this.waitStep ? "temps" : "etape", ms });
      this.since = null;
      this.lastStep = stepId;
      return;
    }
    if (this.lastStep && stepId !== this.lastStep) this.push({ kind: "etape", ms: 0 });
    this.lastStep = stepId;
  }

  /** A long frame of the page (ms). */
  frame(ms: number): void {
    if (ms < GEL_MS) return;
    this.gels += 1;
    this.worst = Math.max(this.worst, Math.round(ms));
  }

  private push(w: Wait): void {
    if (this.waits.length < MAX_WAITS) this.waits.push(w);
  }

  report(): FluidityReport {
    return { attentes: [...this.waits], gels: this.gels, pire_gel_ms: this.worst };
  }
}

/** The p-th percentile (0–100) of `values` (nearest rank), null when empty. */
export function percentile(values: readonly number[], p: number): number | null {
  if (!values.length) return null;
  const sorted = [...values].sort((a, b) => a - b);
  const rank = Math.min(sorted.length - 1, Math.max(0, Math.ceil((p / 100) * sorted.length) - 1));
  return sorted[rank];
}

/** Sends the report of the lesson `id` (never blocks, never fails the lesson). */
export function postFluidity(id: string, r: FluidityReport, f: typeof fetch = fetch): void {
  if (!r.attentes.length && !r.gels) return;
  void f(`/api/generation/fil/${id}/fluidite`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(r),
    keepalive: true,
  }).catch(() => undefined);
}
