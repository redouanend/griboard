// V3 (« parler d'abord, agir ensuite », docs/recherche/parler-d-abord.md § 4): the browser
// reads the stream of POST …/intervention/parole (INTERVENTION_MODE=parole):
//   {"type": "phrase", text, voice, index, reaction?}  a sentence to say now (the cached
//      reaction to a verdict known by the code first, `reaction: true`)
//   {"type": "actions", tableau, ecrire, refus}  the board acts, carried out at the end of the
//      sentence being said; `ecrire`: a mini-step begins, no sentence after the one being said
//   {"type": "fin", …}  the same fields as POST …/intervention (`fait`, `solution`, …)
// Pure (no DOM): the order of the events is tested by Vitest.

import { readActs, type BoardAct } from "./actions";

export interface SaidLine {
  text: string;
  url: string | null;
  reaction: boolean;
}

export interface ActionsLine {
  acts: BoardAct[];
  writes: boolean; // a mini-step begins: the speech stops after the sentence being said
  refused: boolean;
}

/** A `phrase` line, or null when it is not one (or carries no text). */
export function readPhrase(line: Record<string, unknown>): SaidLine | null {
  if (line.type !== "phrase" || typeof line.text !== "string" || !line.text.trim()) return null;
  const url = (line.voice as { url?: unknown } | null | undefined)?.url;
  return { text: line.text.trim(), url: typeof url === "string" && url ? url : null, reaction: line.reaction === true };
}

/** An `actions` line, or null when it is not one. */
export function readActions(line: Record<string, unknown>): ActionsLine | null {
  if (line.type !== "actions") return null;
  const refused = line.refus === true;
  return { acts: refused ? [] : readActs(line.tableau), writes: !refused && !!line.ecrire && typeof line.ecrire === "object", refused };
}

/** The cached phrase that announces the action done (`fait`), or null. */
export function readFait(out: Record<string, unknown>): { text: string; url: string | null } | null {
  const f = out.fait as { text?: unknown; voice?: { url?: unknown } | null } | null | undefined;
  if (!f || typeof f.text !== "string" || !f.text.trim()) return null;
  const url = f.voice?.url;
  return { text: f.text.trim(), url: typeof url === "string" && url ? url : null };
}

/** The `fin` line read as the answer of POST …/intervention (its sentences were already said:
 * no voice to play again). Any other line (error, plafond, stale) is kept as it is. */
export function finAnswer(out: Record<string, unknown>): Record<string, unknown> {
  if (out.type !== "fin") return out;
  return { ...out, type: "intervention", voice: null, chemin: out.chemin === "agent" ? "agent" : "parole" };
}

/** The reading time of a sentence without sound (the voice off): as Gribou's lines. */
export function readMs(text: string): number {
  return Math.min(4000, 600 + text.length * 45);
}

type Item = { kind: "phrase"; line: SaidLine } | { kind: "actions"; line: ActionsLine };

export interface TurnIO {
  say: (line: SaidLine) => Promise<void>; // shown (karaoke) and said; resolves at its end
  act: (line: ActionsLine) => Promise<void>; // the board acts carried out
}

/** One turn of the speech path, in order: each sentence said after the previous one; the
 * actions at the end of the sentence being said (at once when none is); a mini-step stops the
 * sentences not begun yet; `idle()` resolves once everything is said and done (Gribou and the
 * rest of the answer wait for it, R27). */
export class SpeechTurn {
  private queue: Item[] = [];
  private running = false;
  private waiters: (() => void)[] = [];
  stopped = false; // a mini-step began, or a question was asked: no more sentence
  said: string[] = [];
  dropped: string[] = [];
  acted = false; // the board acts of the `actions` line were carried out (not again at `fin`)
  started = false; // a first sentence began (the acknowledgement is then useless)

  constructor(private io: TurnIO) {}

  /** A line of the stream (`phrase` or `actions`; anything else is ignored). */
  line(raw: Record<string, unknown>): void {
    const phrase = readPhrase(raw);
    if (phrase) return this.phrase(phrase);
    const actions = readActions(raw);
    if (actions) this.actions(actions);
  }

  phrase(line: SaidLine): void {
    if (this.stopped) {
      this.dropped.push(line.text);
      return;
    }
    this.started = true;
    // V3 (DECISIONS 12/12 17 h 39): the speech stops on its question (the API never sends a
    // sentence after it; kept here too): the lesson waits for the answer
    if (!line.reaction && line.text.endsWith("?")) this.stopped = true;
    this.queue.push({ kind: "phrase", line });
    void this.pump();
  }

  actions(line: ActionsLine): void {
    if (line.writes) {
      // the mini-step takes the floor: the sentences not begun yet are not said
      this.stopped = true;
      for (const item of this.queue) if (item.kind === "phrase") this.dropped.push(item.line.text);
      this.queue = this.queue.filter((item) => item.kind !== "phrase");
    }
    if (line.acts.length) this.acted = true;
    // at the end of the sentence being said: before the sentences still waiting
    const at = this.queue.findIndex((item) => item.kind === "phrase");
    this.queue.splice(at < 0 ? this.queue.length : at, 0, { kind: "actions", line });
    void this.pump();
  }

  /** Everything said and done (at once when nothing was). */
  idle(): Promise<void> {
    if (!this.running && !this.queue.length) return Promise.resolve();
    return new Promise((resolve) => this.waiters.push(resolve));
  }

  private async pump(): Promise<void> {
    if (this.running) return;
    this.running = true;
    while (this.queue.length) {
      const item = this.queue.shift()!;
      try {
        if (item.kind === "phrase") {
          this.said.push(item.line.text);
          await this.io.say(item.line);
        } else if (item.line.acts.length) await this.io.act(item.line);
      } catch {
        // a voice or an act that fails never blocks the turn
      }
    }
    this.running = false;
    const waiters = this.waiters;
    this.waiters = [];
    for (const w of waiters) w();
  }
}
