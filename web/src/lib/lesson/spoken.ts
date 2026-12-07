// S13i: everything the application says out loud (the tutor, Gribou — opening, question,
// reactions —, relances, waiting phrases) goes through this log. While any of it plays, the
// voice watch raises its threshold; a transcript that repeats something said in the last
// ECHO_WINDOW_MS (or being said) is the application's own voice, never the student.
import { isEcho, studentWords } from "./interrupt";

export const ECHO_WINDOW_MS = 4000; // S13r: 4 s (was 3)

interface Line {
  text: string;
  end: number; // ms; Infinity while it plays
}

export class SpokenLog {
  private lines: Line[] = [];
  private playing = 0;

  constructor(private now: () => number = () => (typeof performance === "undefined" ? Date.now() : performance.now())) {}

  /** A sound starts (its text if known); call the returned function when it ends. */
  start(text = ""): () => void {
    const line: Line = { text, end: Infinity };
    this.lines.push(line);
    this.playing++;
    let ended = false;
    return () => {
      if (ended) return;
      ended = true;
      this.playing--;
      line.end = this.now();
      this.prune();
    };
  }

  /** The text of a sound already playing becomes known (Gribou's question, a relance). */
  note(text: string): void {
    if (!text) return;
    this.lines.push({ text, end: this.now() + ECHO_WINDOW_MS });
    this.prune();
  }

  /** Something of the application is playing now. */
  speaking(): boolean {
    return this.playing > 0;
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

/** One log for the page (the lesson screen and the loader share it). */
export const spoken = new SpokenLog();
