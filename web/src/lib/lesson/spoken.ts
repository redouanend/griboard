// S13i: everything the application says out loud (the tutor, Gribou — opening, question,
// reactions —, relances, waiting phrases) goes through this log. While any of it plays, the
// voice watch raises its threshold; a transcript that repeats something said in the last
// ECHO_WINDOW_MS (or being said) is the application's own voice, never the student.
import { isEcho, studentWords } from "./interrupt";

export const ECHO_WINDOW_MS = 4000; // S13r: 4 s (was 3)
// S13zd: the application silent this long: what the microphone hears is the student (an echo
// is recognised within a second of its sound)
export const ANSWER_QUIET_MS = 1500;
export const SHORT_ANSWER_WORDS = 2; // « vingt », « 20 », « l'hypoténuse », « vingt-cinq »

interface Line {
  text: string;
  end: number; // ms; Infinity while it plays
}

export class SpokenLog {
  private lines: Line[] = [];
  private playing = 0;
  private lastEnd = -Infinity; // ms: the end of the last sound
  private watchers = new Set<(line: object, text: string, ended: boolean) => void>();

  constructor(private now: () => number = () => (typeof performance === "undefined" ? Date.now() : performance.now())) {}

  /** A sound starts (its text if known); call the returned function when it ends. */
  start(text = ""): () => void {
    const line: Line = { text, end: Infinity };
    this.lines.push(line);
    this.playing++;
    for (const f of this.watchers) f(line, text, false);
    let ended = false;
    return () => {
      if (ended) return;
      ended = true;
      this.playing--;
      line.end = this.now();
      this.lastEnd = line.end;
      for (const f of this.watchers) f(line, text, true);
      this.prune();
    };
  }

  /** The text of a sound already playing becomes known (Gribou's question, a relance). */
  note(text: string): void {
    if (!text) return;
    this.lines.push({ text, end: this.now() + ECHO_WINDOW_MS });
    this.prune();
  }

  /** S13y: told of each sound that starts and ends (the tuning recording); returns its cancel. */
  watch(f: (line: object, text: string, ended: boolean) => void): () => void {
    this.watchers.add(f);
    return () => void this.watchers.delete(f);
  }

  /** Something of the application is playing now. */
  speaking(): boolean {
    return this.playing > 0;
  }

  /** S13zd: nothing of the application plays, and nothing did for `ms`. */
  quietFor(ms = ANSWER_QUIET_MS): boolean {
    return this.playing === 0 && this.now() - this.lastEnd >= ms;
  }

  /** What was said in the last `windowMs` (or is being said). */
  recent(windowMs = ECHO_WINDOW_MS): string[] {
    const t = this.now();
    return this.lines.filter((l) => l.text && t - l.end <= windowMs).map((l) => l.text);
  }

  /** The transcript repeats something the application just said. */
  isEcho(heard: string, alsoSaid = ""): boolean {
    return [alsoSaid, ...this.recent()].some((s) => s && isEcho(heard, s));
  }

  /** S13w: the student's words in a transcript (the application's own voice removed; "" when
   * it is only echo). Nothing of a transcript is shown or sent before this. */
  student(heard: string, alsoSaid = ""): string {
    return studentWords(heard, [alsoSaid, ...this.recent()]);
  }

  /** Wraps a play: marked as speaking from start to end. */
  async around<T>(text: string, play: () => Promise<T>): Promise<T> {
    const done = this.start(text);
    try {
      return await play();
    } finally {
      done();
    }
  }

  private prune(): void {
    const t = this.now();
    this.lines = this.lines.filter((l) => t - l.end <= ECHO_WINDOW_MS * 2);
  }
}

/** S13y: the one echo filter of every path of the microphone (the cut during a step, the answer
 * to « À toi », the correction, Gribou's reaction, an annex page, « C'est plus clair ? »). Give
 * it each transcript of one recognition (growing); it returns the student's words: the start
 * already found to be the application's own voice stays removed, whatever comes after.
 * S13zd: `asIs` (an answer is awaited, see `shortAnswer`): words that would be taken for an
 * echo are the student's. */
export function studentFilter(
  log: SpokenLog,
  alsoSaid: () => string = () => "",
  onEcho?: (words: string) => void,
  asIs: (words: string) => boolean = () => false,
): (transcript: string) => string {
  let echo: string[] = []; // the start of the transcript that was the application's own voice
  return (transcript) => {
    const all = transcript.trim().split(/\s+/).filter(Boolean);
    if (!echo.every((w, i) => all[i] === w)) echo = []; // the transcript started again
    const rest = all.slice(echo.length).join(" ");
    const words = log.student(rest, alsoSaid()) || (asIs(rest) ? rest : "");
    if (!words && rest) {
      onEcho?.(rest);
      // S13zd: one word alone is judged again with the next ones (« elle » is a word of the
      // question; « elle diminue » is the answer: it was sent as « diminue »)
      if (all.length - echo.length >= 2) echo = all;
    }
    return words;
  };
}

/** S13zd: one or two words heard while the application has been silent for ANSWER_QUIET_MS:
 * the answer awaited, never an echo (« vingt », « l'hypoténuse »: a one-word answer often
 * repeats a word of the question; it was thrown away). The whole question read aloud (S13i)
 * is longer: still not an answer. */
export function shortAnswer(log: SpokenLog, words: string): boolean {
  const n = words.trim().split(/\s+/).filter(Boolean).length;
  return n > 0 && n <= SHORT_ANSWER_WORDS && log.quietFor();
}

/** One log for the page (the lesson screen and the loader share it). */
export const spoken = new SpokenLog();
