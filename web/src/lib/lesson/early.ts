// S13v: the answer prepared from the provisional results. While the student speaks, the words
// recognised so far, stable for STABLE_MS, are sent to the intervention at once; nothing is
// said until the end of the speech (VoiceFloor), and then only an answer prepared with the
// final text. The sentence goes on or changes: the call is aborted (it still counts in the
// lesson's cap: the API counts it when it starts) and prepared again. Pure, tested by Vitest.

export const STABLE_MS = 300;
export const EARLY_MAX_DROPS = 3; // S13y: answers thrown away for one question; then no more is prepared
const NEGATIONS = new Set(["pas", "ne", "n", "non", "jamais", "plus", "rien", "sans"]);

/** The words of a sentence, lower case, without punctuation (« L'aire ? » → l, aire). */
export function wordsOf(text: string): string[] {
  return text.toLocaleLowerCase("fr").split(/[^\p{L}\p{N}]+/u).filter(Boolean);
}

/** The final text is the provisional one (same words; at most one word recognised otherwise,
 * the same number of words, never a negation): the prepared answer stands. */
export function sameQuestion(prepared: string, final: string): boolean {
  const a = wordsOf(prepared);
  const b = wordsOf(final);
  if (!a.length || a.length !== b.length) return false;
  const diff = a.flatMap((w, i) => (w === b[i] ? [] : [i]));
  if (diff.length === 0) return true;
  return diff.length === 1 && a.length >= 4 && !NEGATIONS.has(a[diff[0]]) && !NEGATIONS.has(b[diff[0]]);
}

/** A stream of lines recorded as they come, played back later (to a listener added at the end
 * of the speech): the lines already come first, in order, then the next ones as they come. */
export class Tape<L, R> {
  private lines: L[] = [];
  private listeners = new Set<(line: L) => void>();
  readonly result: Promise<R>;
  done = false; // S13y: the stream came whole (the API counted it, a mini-step may be written)

  constructor(start: (push: (line: L) => void) => Promise<R>) {
    this.result = start((line) => {
      this.lines.push(line);
      for (const f of this.listeners) f(line);
    });
    void this.result.then(() => (this.done = true), () => undefined);
  }

  play(onLine: (line: L) => void): Promise<R> {
    for (const line of this.lines) onLine(line);
    this.listeners.add(onLine);
    return this.result.finally(() => this.listeners.delete(onLine));
  }
}

interface Timers {
  set: (f: () => void, ms: number) => number;
  clear: (id: number) => void;
}
const WINDOW_TIMERS: Timers = {
  set: (f, ms) => window.setTimeout(f, ms) as unknown as number,
  clear: (id) => window.clearTimeout(id),
};

/** The intervention prepared while the student speaks (see the top of the file). */
export class EarlyAnswer<T> {
  private timer = 0;
  private last = "";
  private pending: { text: string; value: T; abort: AbortController } | null = null;
  calls = 0; // started (each one counts in the cap)
  dropped = 0; // aborted: the sentence went on, changed, or the final text differed
  private run = 0; // S13y: dropped since the last end of speech

  constructor(
    private start: (text: string, signal: AbortSignal) => T,
    private timers: Timers = WINDOW_TIMERS,
    private stableMs = STABLE_MS,
    private onDrop: (value: T) => void = () => undefined, // S13y: thrown away (the API is told)
  ) {}

  /** The words recognised so far (provisional): prepared once stable for `stableMs`. */
  heard(text: string): void {
    const now = text.trim();
    if (!now || wordsOf(now).join(" ") === wordsOf(this.last).join(" ")) return;
    this.last = now;
    this.timers.clear(this.timer);
    // the sentence goes on or changes: what was prepared is for another sentence
    if (this.pending && wordsOf(this.pending.text).join(" ") !== wordsOf(now).join(" ")) this.drop();
    this.timer = this.timers.set(() => {
      if (this.pending || this.run >= EARLY_MAX_DROPS) return;
      const abort = new AbortController();
      this.calls++;
      this.pending = { text: this.last, value: this.start(this.last, abort.signal), abort };
    }, this.stableMs);
  }

  /** The end of the speech, with the final text: the answer prepared for it, or null (none, or
   * prepared for another sentence: aborted). */
  take(final: string): T | null {
    this.timers.clear(this.timer);
    const p = this.pending;
    this.pending = null;
    this.last = "";
    this.run = 0;
    if (!p) return null;
    if (sameQuestion(p.text, final)) return p.value;
    p.abort.abort();
    this.dropped++;
    this.onDrop(p.value);
    return null;
  }

  /** Nothing prepared any more (the lesson left, a question « À toi » awaited…). */
  reset(): void {
    this.timers.clear(this.timer);
    this.last = "";
    this.drop();
    this.run = 0;
  }

  private drop(): void {
    if (!this.pending) return;
    this.pending.abort.abort();
    const value = this.pending.value;
    this.pending = null;
    this.dropped++;
    this.run++;
    this.onDrop(value);
  }
}

/** S13ze: the answer of an intervention never came whole: the stream was cut or the API failed
 * (its last line is not the answer), after the question was perhaps restated already. */
export function lostAnswer(out: Record<string, unknown>): boolean {
  return out.type !== "intervention" && out.type !== "plafond" && out.type !== "refus";
}

/** Why it was lost, for the console (never a word of the student). */
export function lostCause(out: Record<string, unknown>): string {
  if (out.type !== "error") return `flux coupé après « ${String(out.type ?? "rien")} »`;
  return String(out.reason ?? "erreur");
}
