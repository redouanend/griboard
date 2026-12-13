// S12b: Gribou asks the questions. In Interactif, with the setting « Gribou pose les
// questions » (on by default), at an « À toi » box Gribou says an opening phrase then the
// question, in its own voice (the same whatever the tutor). S13h (back after S13d): after the
// verdict it reacts in a few words (cached); then the tutor says the rest (what is missing, the
// hint, the solution, the lesson), never a second « Bravo ».
// Off, or in Exposé: the tutor asks and reacts, as in S12.
import { floor, playing } from "./floor";
import type { GribouAsked } from "./gribou-turn";
import { SaidKeys } from "./tutors";
import type { Reaction, VerdictPlan } from "./answer-flow";
import { estimateWordTimings, SPEECH_SHARE } from "./words";

// R33: « sais_pas », Gribou's neutral reaction to « je sais pas » (never « Pas tout à fait »)
export const VERDICTS = ["juste", "presque", "faux", "hors_sujet", "sais_pas"] as const;

export interface GribouInfo {
  entree: number;
  reactions: Partial<Record<Reaction, number>>; // R33: « sais_pas » missing in an older API
}

/** GET /api/voix/gribou, read with care (null: Gribou does not ask). */
export function readGribou(raw: unknown): GribouInfo | null {
  const r = raw as { entree?: unknown; reactions?: Record<string, unknown> } | null;
  if (!r || typeof r.entree !== "number" || r.entree < 1) return null;
  const reactions = {} as Record<Reaction, number>;
  for (const v of VERDICTS) reactions[v] = typeof r.reactions?.[v] === "number" ? (r.reactions[v] as number) : 0;
  return { entree: r.entree, reactions };
}

/** Gribou asks in Interactif with the setting on (Exposé: no stop, so no Gribou asking). */
export function gribouAsks(
  mode: string | undefined,
  setting: boolean | { gribou: boolean; gribouChoisi: boolean },
  niveau?: string | null,
): boolean {
  if (mode !== "interactif") return false;
  if (typeof setting === "boolean") return setting;
  // S13u: the student's own choice wins; otherwise Gribou asks in lycée (or level unknown),
  // the tutor asks in higher education (prépa / BTS / BUT, licence, master)
  return setting.gribouChoisi ? setting.gribou : gribouByLevel(niveau);
}

/** S13u: who asks by default: Gribou in lycée (Q6: and collège), or when no level is given. */
export function gribouByLevel(niveau?: string | null): boolean {
  return !niveau || niveau === "lycee" || niveau === "college";
}

/** Picks `entree.<i>` and `<verdict>.<i>`, never the variant said just before. */
export class GribouPicker {
  private said = new SaidKeys(); // SN1: never one of the 5 last phrases said
  constructor(private info: GribouInfo, private rnd: () => number = Math.random) {}
  private pick(group: string, count: number): string | null {
    return this.said.pick(group, count, this.rnd);
  }
  entry(): string | null {
    return this.pick("entree", this.info.entree);
  }
  reaction(v: Reaction): string | null {
    return this.pick(v, this.info.reactions[v] ?? 0);
  }
  /** S13j: every phrase of Gribou (preloaded at the start of the lesson). */
  keys(): string[] {
    const all = (group: string, n: number) => Array.from({ length: n }, (_, i) => `${group}.${i}`);
    return [...all("entree", this.info.entree), ...Object.entries(this.info.reactions).flatMap(([v, n]) => all(v, n ?? 0))];
  }
}

export function gribouUrl(key: string): string {
  return `/api/voix/gribou/dire/${encodeURIComponent(key)}`;
}

/** S13h: the plan of a verdict when Gribou asked: Gribou reacts first; the tutor then says only
 * the model's sentence (asked without a reaction: what is missing, a hint, what to keep) or
 * « Voyons la solution », never a cached « Bravo » / « Pas tout à fait » of its own. */
export function withGribou(plan: VerdictPlan, verdict: Reaction | null, dontKnow = false): VerdictPlan {
  if (!verdict) return plan;
  // R33: « je sais pas » is never an error: Gribou's neutral reaction, then the hint
  return { ...plan, gribou: dontKnow ? "sais_pas" : verdict, say: plan.say === "solution" ? "solution" : null };
}

/** Gribou's look: at rest, asking (hops, a bit bigger, a « ? »), happy, puzzled. */
export type Mood = "" | "ask" | "happy" | "puzzled";

export function moodOf(v: Reaction): Mood {
  return v === "juste" ? "happy" : v === "sais_pas" ? "" : "puzzled";
}

/** A line said by Gribou, shown in the subtitle with its mark. */
export interface GribouLine {
  text: string;
  words: { word: string; start: number; end: number }[] | null;
  clock: () => number; // seconds played of its audio
  who?: string; // R31: the tutor's name (its reaction to a clicked choice); none: Gribou
  read?: boolean; // R31: no sound (voice off, not cached): shown even with the subtitles off
}

/** One voice at a time for Gribou: a new phrase ends the previous one (its promise resolves). */
export class Speaker {
  private done: ((ok: boolean) => void) | null = null;
  constructor(private audio: HTMLAudioElement) {}
  /** R17: the last phrase was stopped (by another voice, the student), not failed nor ended. */
  cut = false;
  play(url: string, onStart?: () => void): Promise<boolean> {
    this.stop();
    this.cut = false;
    return new Promise((resolve) => {
      let release = () => {};
      const done = (ok: boolean) => {
        if (this.done !== done) return;
        this.done = null;
        release();
        this.audio.onended = this.audio.onerror = this.audio.onplaying = this.audio.onpause = null;
        resolve(ok);
      };
      this.done = done;
      // S13r: one voice at a time; R32: a phrase paused from outside lets the floor go
      release = floor.claim({ stop: () => this.stop(), live: playing(this.audio, performance.now()) });
      this.audio.onplaying = onStart ? () => onStart() : null; // S13i: the delays measured
      this.audio.onended = () => done(true);
      this.audio.onerror = () => done(false);
      // R32 (as S13zf for the tutor's phrases): paused from outside (the browser), the phrase is
      // over and the floor given back; else no voice of the steps until the page is loaded again
      this.audio.onpause = () => {
        if (this.audio.paused && this.done === done) done(this.audio.ended); // not a cut (R17)
      };
      this.audio.src = url;
      this.audio.play().catch(() => done(false));
    });
  }
  stop(): void {
    const d = this.done;
    if (!d) return;
    this.cut = true;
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

// --- S13h: the question made in advance ---------------------------------------------------

/** A phrase as the API gives it (GET /api/voix/gribou/dire/…, GET /fil/{id}/gribou/{step}). */
export interface Said {
  text: string;
  url: string | null;
  duration: number;
  words: GribouLine["words"];
}

/** Read with care (null: nothing usable). */
export function readSaid(raw: unknown): Said | null {
  const b = raw as { text?: unknown; url?: unknown; duration?: unknown; words?: unknown } | null;
  if (!b || typeof b.text !== "string" || !b.text) return null;
  return {
    text: b.text,
    url: typeof b.url === "string" ? b.url : null,
    duration: typeof b.duration === "number" ? b.duration : 0,
    words: Array.isArray(b.words) && b.words.length ? (b.words as GribouLine["words"]) : null,
  };
}

/** Gemini gives no word timings: Gribou's subtitle is estimated over the duration. */
export function wordsOf(s: Said): GribouLine["words"] {
  if (s.words?.length) return s.words;
  return s.duration > 0 ? estimateWordTimings(s.text, s.duration / SPEECH_SHARE) : null;
}

/** Gemini takes ≈ 5 s to make a phrase: the question is asked when its step arrives. S13i:
 * once the opening phrase is said, it is never awaited (Gribou cuts in, no blank): not there,
 * Gribou goes on with the question written in its bubble (S13h waited ≈ 3 s, then the tutor). */
export const QUESTION_LATE_MS = 0;
/** R35 (essai de 19 h, point 6): with the voice on, a question of Gribou is never only written.
 * Not ready after the opening phrase: it is awaited this long (its bubble shows it written
 * meanwhile), then asked again once (`again`: the tutor's voice); written only after that.
 * R36 (décision 20 h 30): 4 s instead of 12. */
export const QUESTION_VOICE_WAIT_MS = 4000;

export interface AskHooks {
  // Gribou's opening phrase (cached, loaded in advance); R17: false, cut by another voice
  entry: () => Promise<void | boolean>;
  usable: (s: Said | null) => boolean; // its sound is there (or the voice is off: read)
  gribou: (s: Said) => Promise<void | boolean>; // R17: false, cut by another voice
  written: () => Promise<void | boolean>; // S13i: not ready: the question written in Gribou's bubble
  wait: (ms: number) => Promise<void>;
  // R17 (feedback 89): the lesson is still at this question; false: nothing more is said
  still?: () => boolean;
  // R35: the voice is on: the question is said, never only written (awaited, then `again`)
  voiced?: () => boolean;
  // R35: the question asked again when its sound is missing (another voice)
  again?: () => Promise<Said | null>;
  // R35: shown written while its voice is awaited (the student reads meanwhile)
  waiting?: () => void;
}

/** The opening phrase, then the question prepared in advance (`ready`): said by Gribou if it
 * came in time, else shown written at once. How it was asked. R17: never started, nor said
 * after the opening phrase, once the lesson left the question (« rien »); cut by another voice
 * while the question still waits: « coupee » (the lesson asks it again). */
export async function askQuestion(ready: Promise<Said | null>, h: AskHooks, late = QUESTION_LATE_MS): Promise<GribouAsked> {
  const still = h.still ?? (() => true);
  if (!still()) return "rien";
  let got: Said | null | undefined;
  void ready.then((s) => (got = s), () => (got = null));
  const entered = await h.entry();
  if (!still()) return "rien";
  if (entered === false) return "coupee"; // another voice plays: never said over it
  let said = got !== undefined ? got : late > 0 ? await Promise.race([ready.catch(() => null), h.wait(late).then(() => null)]) : null;
  if (!still()) return "rien";
  if (!h.usable(said) && h.voiced?.()) {
    // R35: the voice is on: the question is awaited (shown written meanwhile), then asked again
    h.waiting?.();
    said = got !== undefined ? got : await Promise.race([ready.catch(() => null), h.wait(QUESTION_VOICE_WAIT_MS).then(() => null)]);
    if (!still()) return "rien";
    if (!h.usable(said) && h.again) said = await h.again().catch(() => null);
    if (!still()) return "rien";
  }
  if (h.usable(said)) {
    const ok = await h.gribou(said!);
    if (ok === false) return still() ? "coupee" : "rien";
    return "gribou";
  }
  const ok = await h.written();
  if (ok === false) return still() ? "coupee" : "rien";
  return "ecrit";
}

// --- S13i: Gribou cuts in at the end of the tutor's sentence ---------------------------------

/** Gribou stirs (moves toward the box, hops) this long before the tutor's last word ends. */
export const GRIBOU_STIR_S = 0.8;

/** Where we are in the last sentence of the tutor before the « À toi » of the same step:
 * "stir" near its end, "ask" once its last word is said (Gribou cuts in, ≤ 150 ms), else "". */
export function gribouCue(
  seg: { kind: string; stepId: string } | undefined,
  next: { kind: string; stepId: string } | undefined,
  t: number,
  words: { end: number }[],
): "" | "stir" | "ask" {
  if (!seg || !next || seg.kind !== "beat" || next.kind !== "ask" || next.stepId !== seg.stepId) return "";
  const last = words.length ? words[words.length - 1].end : Infinity;
  if (t >= last) return "ask";
  return t >= last - GRIBOU_STIR_S ? "stir" : "";
}

/** S13i: the three delays of the cut-in, measured in the browser (shown in developer mode). */
export interface GribouDelays {
  tutorToGribou?: number; // ms: end of the tutor's last sentence → Gribou's voice
  entryToQuestion?: number; // ms: end of the opening phrase → the question
  reactionToTutor?: number; // ms: end of Gribou's reaction → the tutor's voice
  // S13j: an intervention by voice, from the end of the student's speech (its last words)
  speechToText?: number; // → the text sent
  speechToVoice?: number; // → the first sound of the tutor (its cached « D'accord… »)
  speechToAnswer?: number; // → the real answer (said, or on the board)
  speechToRestated?: number; // S13m: → the question restated (first sentence of the stream)
  speechToFirstAnswer?: number; // S13r: → the first sentence of the real answer (streamed)
  clickToBoard?: number; // S13m: « C'est parti » → the board on screen
  clickToContent?: number; // S13m: → the first sentence of the lesson's content (after the opening)
  firstGribou?: number; // the first question of the lesson: end of the tutor → Gribou's voice
  clickToReaction?: number; // S13v: a click on an action → its cached phrase (aim: < 300 ms)
}
export const gribouDelays: GribouDelays & { marks: Record<string, number> } = { marks: {} };
const clock = () => (typeof performance === "undefined" ? Date.now() : performance.now());
/** Marks an instant; `from` given: the delay since that mark is kept under `key`. */
export function markDelay(name: string, from?: string, key?: keyof GribouDelays, keep = false): void {
  const t = clock();
  gribouDelays.marks[name] = t;
  const t0 = from ? gribouDelays.marks[from] : undefined;
  if (key && t0 !== undefined) {
    gribouDelays[key] = Math.round(t - t0);
    if (key === "tutorToGribou" && gribouDelays.firstGribou === undefined) gribouDelays.firstGribou = gribouDelays[key];
    if (!keep) delete gribouDelays.marks[from!];
  }
}

/** S13o: Gribou (or the tutor) may ask about the notebook now: never while an intervention is
 * going on, nor while an annex page is open or being written (the question waits for the
 * camera to be back on the notebook). */
export function mayAskNow(s: { on: boolean; started: boolean; playing: boolean; hand: string; handUp: string | null; onAnnex: boolean; annexPending: string | null }): boolean {
  return s.on && s.started && s.playing && !s.hand && s.handUp === null && !s.onAnnex && !s.annexPending;
}

// --- S13zd: a question is said once ----------------------------------------------------------

const askWords = (text: string) =>
  text
    .replace(/\$[^$]*\$/g, " ") // formulas: said in words by the tutor, never compared
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .split(/[^a-z0-9]+/)
    .filter((w) => w.length >= 3);

export const TUTOR_ASKED_SHARE = 0.5;

/** S13zd (trial of 08/12: the tutor asked the question of the « À toi » box, then Gribou asked
 * it again): the tutor's last sentence before the box is a question, and it says at least half
 * of the words of the box's question. Gribou then keeps quiet: it only reacts to the answer. */
export function tutorAsked(lastSay: string, ask: string): boolean {
  const sentences = lastSay.trim().split(/(?<=[.!?…])\s+/).filter(Boolean);
  const last = sentences[sentences.length - 1] ?? "";
  if (!/\?["»)\]]*$/.test(last)) return false;
  const wanted = [...new Set(askWords(ask))];
  if (wanted.length < 2) return false;
  const said = new Set(askWords(last));
  return wanted.filter((w) => said.has(w)).length / wanted.length >= TUTOR_ASKED_SHARE;
}
