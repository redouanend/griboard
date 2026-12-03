// S12b: Gribou asks the questions. In Interactif, with the setting « Gribou pose les
// questions » (on by default), at an « À toi » box Gribou says an opening phrase then the
// question, in its own voice (the same whatever the tutor). S13d: that is all: the tutor
// reacts to the answer (what is missing, the hint, the solution, the lesson).
// Off, or in Exposé: the tutor asks, as in S12.
import { nextVariant } from "./tutors";

export interface GribouInfo {
  entree: number;
}

/** GET /api/voix/gribou, read with care (null: Gribou does not ask). */
export function readGribou(raw: unknown): GribouInfo | null {
  const r = raw as { entree?: unknown } | null;
  if (!r || typeof r.entree !== "number" || r.entree < 1) return null;
  return { entree: r.entree };
}

/** Gribou asks in Interactif with the setting on (Exposé: no stop, so no Gribou asking). */
export function gribouAsks(mode: string | undefined, setting: boolean): boolean {
  return setting && mode === "interactif";
}

/** Picks `entree.<i>`, never the variant said just before. */
export class GribouPicker {
  private last = new Map<string, number>();
  constructor(private info: GribouInfo, private rnd: () => number = Math.random) {}
  private pick(group: string, count: number): string | null {
    if (!count) return null;
    const i = nextVariant(count, this.last.get(group), this.rnd);
    this.last.set(group, i);
    return `${group}.${i}`;
  }
  entry(): string | null {
    return this.pick("entree", this.info.entree);
  }
}

export function gribouUrl(key: string): string {
  return `/api/voix/gribou/dire/${encodeURIComponent(key)}`;
}

/** Gribou's look: at rest, asking (hops, a bit bigger, a « ? »), happy, puzzled. S13d: it no
 * longer reacts to the answer (the tutor does): only « ask » is used (the faces stay, S14). */
export type Mood = "" | "ask" | "happy" | "puzzled";

/** A line said by Gribou, shown in the subtitle with its mark. */
export interface GribouLine {
  text: string;
  words: { word: string; start: number; end: number }[] | null;
  clock: () => number; // seconds played of its audio
}

/** One voice at a time for Gribou: a new phrase ends the previous one (its promise resolves). */
export class Speaker {
  private done: ((ok: boolean) => void) | null = null;
  constructor(private audio: HTMLAudioElement) {}
  play(url: string): Promise<boolean> {
    this.stop();
    return new Promise((resolve) => {
      const done = (ok: boolean) => {
        if (this.done !== done) return;
        this.done = null;
        this.audio.onended = this.audio.onerror = null;
        resolve(ok);
      };
      this.done = done;
      this.audio.onended = () => done(true);
      this.audio.onerror = () => done(false);
      this.audio.src = url;
      this.audio.play().catch(() => done(false));
    });
  }
  stop(): void {
    const d = this.done;
    if (!d) return;
    this.audio.pause();
    d(false);
  }
  time(): number {
    return this.audio.currentTime || 0;
  }
}

/** How many words of `line` are said at `t` (the karaoke of Gribou's subtitle). */
export function saidWords(words: GribouLine["words"], t: number, text: string): number {
  if (words && words.length) return words.filter((w) => w.start <= t).length;
  return text.split(/\s+/).filter(Boolean).length; // no timings: shown whole
}
