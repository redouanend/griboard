// S13: the student interrupts at any time. Pure helpers (tested with simulated signals) and
// the browser glue of the continuous listening:
// - `stopPoint`: where the tutor stops: the end of its sentence if it ends within FINISH_MAX_S,
//   else the next natural pause (comma…) within FINISH_MAX_S, else a short fade now; and where
//   the lesson resumes (the next sentence, or the start of the sentence cut);
// - `VoiceDetector`: a voice heard locally (energy above a threshold for VOICE_MIN_MS; a higher
//   threshold while the tutor speaks): nothing is sent while the student does not speak;
// - `isEcho`: the transcript repeats the tutor's sentence: the tutor's own voice, ignored;
// - `startVoiceWatch`: getUserMedia (echo cancellation) + AnalyserNode, calls `onVoice`.

import { timed } from "./freeze";
import type { WordTiming } from "./words";

export const FINISH_MAX_S = 2; // the tutor ends its sentence (or reaches a pause) within this
export const FADE_MS = 150; // else its voice fades out this fast
export const HALF_VOLUME = 0.5; // the student already speaks: the tutor ends its sentence lower
export const VOICE_MIN_MS = 200; // a voice: above the threshold this long (S13i: 300 → 200 ms)
export const VOICE_GAP_MS = 120; // a short dip below the threshold does not reset the count
export const VOICE_LEVEL = 0.02; // RMS threshold (0..1) while the tutor is silent
export const TUTOR_LEVEL_FACTOR = 2.5; // threshold × this while the tutor speaks
// S13j: no false-alarm wait any more: the voice starts the recognition (the tutor goes on), the
// first words that are not an echo interrupt; the end of the speech: this long without new words
export const SPEECH_END_MS = 1300; // S13x: 0.7 s cut a long sentence at its first pause
export const SPEECH_END_LONG_MS = 2000; // the sentence visibly goes on (« et », « parce que », an opener)
const DANGLING = /(^|\s)(et|mais|parce que|parce qu|donc|genre|euh|heu|car|que|qu|si|ou|pourquoi|comment|quand|de|du|des|le|la|les|un|une|a|au|pour|avec|sur|dans|c est|est ce que|pas|plus|je|j|j ai|tu|il|elle|on|ne|n|qui|en|ce|cette|ces|mon|ton|son|fois|moins|racine|racine carree|racine cubique|divise par|multiplie par|puissance|a la puissance|exposant|virgule)$/; // R38: « racine de 5 fois » goes on
const OPENERS = /^(non )?(mais )?(j ai|je n ai|j avais) (toujours |vraiment )?pas (bien |tout )?compris$|^(non )?(mais )?je (ne )?comprends (toujours |vraiment )?pas$|^(attends|en fait|du coup|alors|moi|je veux dire|je voulais dire)$/;

/** S13x: the silence that ends the student's speech, from the words heard so far: longer when
 * the sentence ends on a word that calls for more, on a word cut, or is a short opener that
 * usually goes on (« j'ai pas compris… pourquoi le filtre fait trois sur trois »). S13zd: also
 * on « pas », « je », « on »… (« j'ai pas… l'exercice porte sur quoi » was sent at « j'ai pas »). */
export function speechEndMs(heard: string): number {
  const raw = heard.trim();
  if (!raw) return SPEECH_END_MS;
  if (/[-–—…]$|\.\.\.$/.test(raw)) return SPEECH_END_LONG_MS;
  const t = raw.toLocaleLowerCase("fr").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, " ").trim();
  return DANGLING.test(t) || OPENERS.test(t) ? SPEECH_END_LONG_MS : SPEECH_END_MS;
} // S13u: the student is done after ≈ 0.7 s of silence (was 600 ms)
export const LISTEN_SENTENCE = "Tu peux me couper en parlant à tout moment. Tu peux couper ton micro avec 🎙️.";

export type StopKind = "fin" | "pause" | "fondu" | "silence";

export interface StopPlan {
  kind: StopKind;
  at: number; // seconds into the segment: the voice stops here
  resumeAt: number; // seconds into the segment: the lesson resumes here
  resumeNext: boolean; // the sentence was finished: the lesson simply goes on
}

const SENTENCE_END = /[.!?…]["»)\]]*$/;
const PAUSE = /[,;:—–]["»)\]]*$/;

/** Where the tutor stops when the student wants to speak at `t` (seconds into the segment). */
export function stopPoint(words: WordTiming[], t: number, maxS = FINISH_MAX_S): StopPlan {
  if (!words.length || t >= words[words.length - 1].end) return { kind: "silence", at: t, resumeAt: t, resumeNext: true };
  // the sentence being said starts after the last sentence end already said
  let start = 0;
  for (let i = 0; i < words.length; i++) if (words[i].end <= t && SENTENCE_END.test(words[i].word)) start = i + 1;
  const sentenceStart = start < words.length ? Math.min(words[start].start, t) : t;
  const ahead = words.map((w, i) => ({ w, i })).filter(({ w }) => w.end > t && w.end - t <= maxS);
  const end = ahead.find(({ w, i }) => SENTENCE_END.test(w.word) || i === words.length - 1);
  if (end) {
    const next = words[end.i + 1];
    return { kind: "fin", at: end.w.end, resumeAt: next ? next.start : end.w.end, resumeNext: true };
  }
  const pause = ahead.find(({ w }) => PAUSE.test(w.word));
  if (pause) return { kind: "pause", at: pause.w.end, resumeAt: sentenceStart, resumeNext: false };
  return { kind: "fondu", at: t, resumeAt: sentenceStart, resumeNext: false };
}

/** A voice heard: energy above the threshold for VOICE_MIN_MS (short dips forgiven). */
export class VoiceDetector {
  private since = -1; // ms: start of the loud run
  private lastLoud = -1;

  constructor(
    private level = VOICE_LEVEL,
    private minMs = VOICE_MIN_MS,
    private factor = TUTOR_LEVEL_FACTOR,
  ) {}

  /** One measure (`rms` 0..1 at `now` ms); true once, when a voice is detected. */
  feed(rms: number, now: number, tutorSpeaking: boolean, given?: number): boolean {
    const threshold = given ?? this.level * (tutorSpeaking ? this.factor : 1);
    if (rms >= threshold) {
      if (this.since < 0 || now - this.lastLoud > VOICE_GAP_MS) this.since = now;
      this.lastLoud = now;
      if (now - this.since >= this.minMs) {
        this.reset();
        return true;
      }
      return false;
    }
    if (this.lastLoud >= 0 && now - this.lastLoud > VOICE_GAP_MS) this.since = -1;
    return false;
  }

  reset(): void {
    this.since = -1;
    this.lastLoud = -1;
  }
}

// S13i: the threshold calibrated on the room. The first ≈ 1 s of quiet readings (nothing of the
// application playing) gives the background noise; the threshold is noise × QUIET_FACTOR
// (bounded); while the application speaks, 2.5 × the noise + the echo measured (a slow average
// of the level while it speaks). A tuning saved on /dev/micro overrides all this (development).
export const CALIBRATE_MS = 1000;
export const QUIET_FACTOR = 3;
export const LEVEL_MIN = 0.006;
export const LEVEL_MAX = 0.05;
// S13x: while the application speaks the threshold is hardly raised (it was × 2.5, with the echo
// measured on top: a normal voice on a laptop microphone stayed under it). What tells the
// student from the tutor is the words recognised and the echo filter, not the energy.
export const SPEAK_CAP = 1.5;
export const NOISE_BUCKET = 20; // S13x: readings (≈ 1 s) of one bucket of the sliding minimum
export const NOISE_BUCKETS = 8; // the noise is the lowest bucket of the last ≈ 8 s of quiet

export class RoomLevel {
  private quiet: number[] = [];
  private first = -1; // the median of the first second
  private bucket: number[] = [];
  private lows: number[] = []; // the minimum of each of the last buckets

  constructor(private readings = Math.round(CALIBRATE_MS / 50)) {}

  get calibrated(): boolean {
    return this.first >= 0;
  }

  /** The background noise now: followed all along (S13x), so a calibration made while a sound
   * played, or a room that got quieter or louder, is corrected within a few seconds. */
  get noise(): number {
    if (this.lows.length) return Math.min(...this.lows);
    return this.first;
  }

  /** One reading; `speaking`: something of the application plays (never learned as noise). */
  feed(rms: number, speaking: boolean): void {
    if (speaking || !(rms > 0)) return; // zeros: the audio context is suspended
    if (!this.calibrated) {
      this.quiet.push(rms);
      if (this.quiet.length >= this.readings) {
        // the median of the quiet readings: a cough during the welcome does not count
        const sorted = [...this.quiet].sort((a, b) => a - b);
        this.first = sorted[Math.floor(sorted.length / 2)];
      }
    }
    // the sliding minimum: the student speaking for a second or two never raises it
    this.bucket.push(rms);
    if (this.bucket.length >= NOISE_BUCKET) {
      this.lows.push(Math.min(...this.bucket));
      this.bucket = [];
      if (this.lows.length > NOISE_BUCKETS) this.lows.shift();
    }
  }

  /** The threshold now (`fallback`: before the calibration, the fixed one). */
  threshold(speaking: boolean, fallback: MicTuning): number {
    if (!this.calibrated) return fallback.level * (speaking ? fallback.factor : 1);
    const quiet = Math.min(LEVEL_MAX, Math.max(LEVEL_MIN, this.noise * QUIET_FACTOR));
    return speaking ? Math.min(LEVEL_MAX, quiet * SPEAK_CAP) : quiet;
  }
}

/** RMS of a frame of samples (-1..1). */
export function rms(samples: ArrayLike<number>): number {
  let sum = 0;
  for (let i = 0; i < samples.length; i++) sum += samples[i] * samples[i];
  return samples.length ? Math.sqrt(sum / samples.length) : 0;
}

const norm = (s: string) =>
  s
    .toLowerCase()
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/[^a-z0-9]+/g, " ")
    .trim();

/** S13j: the words of a transcript after the part already found to be an echo (`from`). */
export function freshWords(transcript: string, from = 0): string {
  return transcript.slice(from).replace(/\s+/g, " ").trim();
}

// S13r: the recognition misheard the tutor's own voice (« on voit les fêtes » for « on voit
// l'effet Doppler »): an exact comparison let it through as the student. Now a transcript is an
// echo if it *sounds like* a part of what was said: words normalised, a simple French phonetic
// key (silent endings, nasals, « eau » / « au », « l'effet » ≈ « les fêtes »…), then either
// ≥ 60 % of its words found (as sounds) in what was said, or its sounds close to a stretch of
// what was said (edit distance ≤ ECHO_SOUND_RATIO of its length).
export const ECHO_WORD_SHARE = 0.6;
export const ECHO_SOUND_RATIO = 0.4;
export const ECHO_ASKING_SHARE = 0.8;
const ASKING = new Set("pourquoi comment attends attend attendez quoi stop pardon je j comprends compris peux".split(" "));

const VOWELS = "aeiouyAEIOU";
/** A rough French phonetic key of one word (upper case: nasal vowels). */
export function soundOf(word: string): string {
  let w = norm(word).replace(/ /g, "");
  if (!w) return "";
  w = w
    .replace(/^h/, "")
    .replace(/ph/g, "f")
    .replace(/qu/g, "k")
    .replace(/gu(?=[ei])/g, "g")
    .replace(/c(?=[eiy])/g, "s")
    .replace(/g(?=[eiy])/g, "j")
    .replace(/ch/g, "C")
    .replace(/(?<=[aeiouy])s(?=[aeiouy])/g, "z")
    .replace(/eaux?|aux?|au/g, "o")
    .replace(/oi/g, "wa")
    .replace(/ou/g, "u")
    .replace(/^([ldmtsc])es$/, "$1E")
    .replace(/(er|ez|et)$/, "E")
    .replace(/[stdxzp]+$/, "")
    .replace(/(ain|ein|in|im|un|um|yn)(?![aeiouy])/g, "I")
    .replace(/(an|am|en|em)(?![aeiouy])/g, "A")
    .replace(/(on|om)(?![aeiouy])/g, "O")
    .replace(/ai|ei/g, "E")
    .replace(/c|q/g, "k")
    .replace(/h/g, "")
    .replace(/y/g, "i")
    .replace(/(.)\1+/g, "$1")
    .replace(/^e(?=[^aeiouAEIO][aeiouAEIO])/, "E"); // « effet », « essai »: an é
  if (w.length > 2 && w.endsWith("e") && !VOWELS.includes(w[w.length - 2] ?? "")) w = w.slice(0, -1);
  return w;
}

/** The phonetic words of a text (an elided article joins its word: « l'effet » → « lefe »). */
export function soundsOf(text: string): string[] {
  return norm(text.replace(/\b([ldjnsmtc]|qu)['’]\s*/gi, "$1"))
    .split(" ")
    .map(soundOf)
    .filter(Boolean);
}

/** The smallest edit distance between `a` and any stretch of `b`. */
export function stretchDistance(a: string, b: string): number {
  let prev = new Array<number>(b.length + 1).fill(0);
  for (let i = 1; i <= a.length; i++) {
    const cur = [i];
    for (let j = 1; j <= b.length; j++) {
      cur[j] = Math.min(prev[j]! + 1, cur[j - 1]! + 1, prev[j - 1]! + (a[i - 1] === b[j - 1] ? 0 : 1));
    }
    prev = cur;
  }
  return Math.min(...prev);
}

/** S13w: how many words of each start of `a` (row k: its first k words) are found, in order, in
 * a stretch of `b` about as long as `a`. A bag of words (S13r) took the student's question for
 * an echo as soon as it reused common words of a long sentence of the tutor. */
export function orderedMatches(a: string[], b: string[]): number[] {
  const n = a.length;
  const best = new Array<number>(n + 1).fill(0);
  if (!n || !b.length) return best;
  const size = n + 2;
  for (let start = 0; start < Math.max(1, b.length - size + 1); start++) {
    const win = b.slice(start, start + size);
    let prev = new Array<number>(win.length + 1).fill(0);
    for (let i = 1; i <= n; i++) {
      const cur = [0];
      for (let j = 1; j <= win.length; j++) {
        cur[j] = a[i - 1] && a[i - 1] === win[j - 1] ? prev[j - 1]! + 1 : Math.max(prev[j]!, cur[j - 1]!);
      }
      if (cur[win.length]! > best[i]!) best[i] = cur[win.length]!;
      prev = cur;
    }
  }
  return best;
}

/** S13y: the longest run of consecutive words of `a` found as consecutive words of `b`. */
export function longestRun(a: string[], b: string[]): number {
  let best = 0;
  let prev = new Array<number>(b.length + 1).fill(0);
  for (let i = 1; i <= a.length; i++) {
    const cur = new Array<number>(b.length + 1).fill(0);
    for (let j = 1; j <= b.length; j++) {
      if (a[i - 1] && a[i - 1] === b[j - 1]) {
        cur[j] = prev[j - 1]! + 1;
        if (cur[j]! > best) best = cur[j]!;
      }
    }
    prev = cur;
  }
  return best;
}

export const ECHO_RUN = 3; // S13y: an echo follows what was said for at least this many words

/** The transcript repeats (or sounds like) a part of what the application said. S13y: only a
 * run of words in the same order as what was said (ECHO_RUN consecutive words, or the whole
 * transcript when it is shorter); a common word alone (« cône », « filtre ») in a sentence of
 * the student never makes it an echo. */
export function isEcho(heard: string, tutorSaid: string): boolean {
  const h = norm(heard);
  const said = norm(tutorSaid);
  if (!h || !said) return false;
  const words = h.split(" ");
  if (words.length < 2) return ` ${said} `.includes(` ${h} `) && h.length >= 4;
  if (` ${said} `.includes(` ${h} `)) return true;
  const saidWords = said.split(" ");
  // S13r: as sounds
  const hs = soundsOf(heard);
  const ss = soundsOf(tutorSaid);
  // shorter than ECHO_RUN: the whole transcript, in order (the tests below)
  const follows = words.length < ECHO_RUN || longestRun(words, saidWords) >= ECHO_RUN || longestRun(hs, ss) >= ECHO_RUN;
  // S13w: the same words in the same order (was: anywhere in what was said)
  if (follows && orderedMatches(words, saidWords)[words.length]! / words.length >= 0.85) return true;
  // S13w: a word of someone who asks (« pourquoi », « attends », « je »…) that the application
  // did not say: the student about the tutor's sentence, unless nearly all the rest follows it
  const known = new Set(saidWords);
  const asking = words.some((w) => ASKING.has(w) && !known.has(w));
  const share = asking ? ECHO_ASKING_SHARE : ECHO_WORD_SHARE;
  if (follows && hs.length >= 4 && orderedMatches(hs, ss)[hs.length]! / hs.length >= share) return true;
  // misheard words: the sounds of the whole transcript close to one stretch of what was said
  const a = hs.join("");
  if (a.length < 8) return false;
  return stretchDistance(a, ss.join("")) <= (asking ? ECHO_SOUND_RATIO / 2 : ECHO_SOUND_RATIO) * a.length;
}

// S13zd: the tutor is cut at the first word recognised that is not one of its own (trial of
// 08/12: 2–3 words took 0.6–1 s). « euh », a cough: never. CUT_MIN_WORDS: what must follow an
// echo for it to be the student going on (`studentWords`).
export const CUT_MIN_WORDS = 2;
const FILLERS = new Set("euh heu he eh hum hm hmm mm mmh ah oh ouh bah ben beh bon hein pff pfff tss".split(" "));

/** The words that count (no « euh », no « hum »). */
export function meaningful(text: string): string[] {
  return norm(text).split(" ").filter((w) => w && !FILLERS.has(w));
}

/** S13w: what the student said in a transcript, the application's own voice removed: nothing
 * when it is all echo; when it starts with an echo (≥ 3 words that follow what was said) and
 * goes on with other words, only those. Applied before anything is shown or sent. */
export function studentWords(heard: string, said: readonly string[]): string {
  const tokens = heard.trim().split(/\s+/).filter(Boolean);
  if (!tokens.length) return "";
  const any = (t: string) => said.some((s) => !!s && isEcho(t, s));
  const whole = any(tokens.join(" "));
  const keys = tokens.map((t) => soundsOf(t).join(""));
  let k = 0;
  let score = 0;
  for (const s of said) {
    if (!s) continue;
    const rows = orderedMatches(keys, soundsOf(s));
    for (let i = 3; i <= tokens.length; i++) {
      const m = rows[i]!;
      if (m >= 3 && m / i >= 0.8 && 2 * m - i > score) {
        score = 2 * m - i;
        k = i;
      }
    }
  }
  const tail = tokens.slice(k).join(" ");
  if (!tail) return "";
  if (whole && (k === 0 || meaningful(tail).length < CUT_MIN_WORDS || any(tail))) return "";
  if (k > 0 && any(tail)) return "";
  return tail;
}

const soundKey = (word: string) => soundOf(word).toLowerCase();

/** S13zd: `word` is (or sounds like) a word of what the application says: the same word, the
 * same sounds, the start of one of its words (a word still being recognised: « oblig »), or
 * its sounds found in the stream of what was said (words cut elsewhere: « les fêtes » for
 * « l'effet »; one sound may differ from 5 sounds, two from 8). */
export function tutorWord(word: string, said: readonly string[]): boolean {
  const w = norm(word).replace(/ /g, "");
  const key = soundKey(word);
  if (!w || !key) return false;
  for (const s of said) {
    if (!s) continue;
    if (norm(s).split(" ").includes(w)) return true;
    const keys = soundsOf(s).map((k) => k.toLowerCase());
    if (keys.some((k) => k === key || (key.length >= 2 && k.startsWith(key)))) return true;
    if (key.length < 3) continue;
    const slack = key.length >= 8 ? 2 : key.length >= 5 ? 1 : 0;
    if (stretchDistance(key, keys.join("")) <= slack) return true;
  }
  return false;
}

/** S13zd: the words heard (the echo already removed, see `studentWords`) cut the tutor: one
 * word that counts and is not a word of what the application says or just said (`said`). */
export function cutsTutor(fresh: string, said: readonly string[] = []): boolean {
  const words = meaningful(fresh);
  if (!words.some((w) => !tutorWord(w, said))) return false;
  // the tutor's words cut elsewhere by the recognition (« les fêtes » for « l'effet »): the
  // sounds of all that was heard, close to one stretch of what was said
  const all = words.map(soundKey).join("");
  if (all.length < 4) return true;
  return !said.some((s) => !!s && stretchDistance(all, soundsOf(s).join("").toLowerCase()) <= Math.floor(all.length / 4));
}

// --- browser glue --------------------------------------------------------------------------
// S13d: the continuous listening did not fire in Chrome. Causes found: (1) the lesson screen
// called `pause(false)` at every render (each frame of the karaoké while the tutor speaks), and
// each call reset the detector: the 300 ms of voice were never reached; (2) the AudioContext,
// created after the permission prompt, may stay « suspended » (Chrome's autoplay policy): the
// analyser then reads zeros. Now `pause` resets only when it changes, the context is resumed at
// once and at the next gesture, and the levels are readable (diagnostic panel, /dev/micro).

/** The thresholds (Redouane tunes them on /dev/micro; kept in the browser). */
export interface MicTuning {
  level: number; // RMS threshold while the tutor is silent
  factor: number; // × this while the tutor speaks
  minMs: number; // above the threshold this long
}
export const TUNING_KEY = "griboard.micro.seuils";
export const DEFAULT_TUNING: MicTuning = { level: VOICE_LEVEL, factor: TUTOR_LEVEL_FACTOR, minMs: VOICE_MIN_MS };

interface KeyStore {
  getItem(k: string): string | null;
  setItem(k: string, v: string): void;
}

const inRange = (v: unknown, lo: number, hi: number): v is number => typeof v === "number" && Number.isFinite(v) && v >= lo && v <= hi;

/** The tuning kept in the browser, else the defaults (a bad value is ignored). */
/** S13i: a tuning saved on /dev/micro (a manual override), else null (calibrated). */
export function savedTuning(store: KeyStore | null = typeof localStorage === "undefined" ? null : localStorage): MicTuning | null {
  try {
    return store?.getItem(TUNING_KEY) ? readTuning(store) : null;
  } catch {
    return null;
  }
}

export function readTuning(store: KeyStore | null = typeof localStorage === "undefined" ? null : localStorage): MicTuning {
  try {
    const raw = JSON.parse(store?.getItem(TUNING_KEY) ?? "{}") as Partial<MicTuning>;
    return {
      level: inRange(raw.level, 0.001, 0.5) ? raw.level : DEFAULT_TUNING.level,
      factor: inRange(raw.factor, 1, 10) ? raw.factor : DEFAULT_TUNING.factor,
      minMs: inRange(raw.minMs, 50, 2000) ? raw.minMs : DEFAULT_TUNING.minMs,
    };
  } catch {
    return { ...DEFAULT_TUNING };
  }
}

/** S13i: back to the automatic calibration (no manual override kept). */
export function clearTuning(store: Pick<Storage, "removeItem"> = localStorage): void {
  store.removeItem(TUNING_KEY);
}

export function saveTuning(t: MicTuning, store: KeyStore = localStorage): void {
  store.setItem(TUNING_KEY, JSON.stringify(t));
}

/** One reading of the microphone (diagnostic panel). */
export interface MicReading {
  rms: number;
  threshold: number;
  context: string; // the AudioContext state: « running », « suspended »…
  tutorSpeaking: boolean;
  paused: boolean;
  voice: boolean; // a voice was detected at this reading
}

export interface VoiceWatch {
  stop: () => void;
  setTutorSpeaking: (on: boolean) => void;
  pause: (on: boolean) => void; // while the recognition listens, no detection
  stream: MediaStream | null; // the microphone already open (S13d: one microphone)
}

export const MIC_CONSTRAINTS = {
  audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
} as const;

/** What the voice watch uses from the browser (tests give fakes). */
export interface WatchEnv {
  getUserMedia: (c: typeof MIC_CONSTRAINTS) => Promise<MediaStream>;
  newContext: () => AudioContext;
  every: (fn: () => void, ms: number) => () => void; // a timer, and its cancel
  now: () => number;
  onGesture: (fn: () => void) => () => void; // the next pointer / key: resume the context
}

function browserEnv(): WatchEnv {
  const Ctx = window.AudioContext ?? (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
  return {
    getUserMedia: (c) => navigator.mediaDevices.getUserMedia(c),
    newContext: () => timed("contexte audio du micro", () => new Ctx()), // S13ze: named when it blocks the page
    every: (fn, ms) => {
      const id = window.setInterval(fn, ms);
      return () => window.clearInterval(id);
    },
    now: () => performance.now(),
    onGesture: (fn) => {
      const opts = { capture: true } as const;
      window.addEventListener("pointerdown", fn, opts);
      window.addEventListener("keydown", fn, opts);
      return () => {
        window.removeEventListener("pointerdown", fn, opts);
        window.removeEventListener("keydown", fn, opts);
      };
    },
  };
}

export interface WatchOptions {
  tuning?: MicTuning;
  onLevel?: (r: MicReading) => void; // each reading (50 ms)
  env?: WatchEnv;
  speaking?: () => boolean; // S13i: any sound of the application plays (Gribou, relances…)
  dev?: boolean; // S13x: a tuning saved on /dev/micro applies (never in a lesson without ?dev=1)
  onLost?: () => void; // S13p: the microphone stream ended or went mute: the caller opens it again
}

/** Continuous listening: a voice detected locally calls `onVoice` (nothing is sent). Rejects
 * when the microphone is refused. */
export async function startVoiceWatch(onVoice: () => void, opts: WatchOptions = {}): Promise<VoiceWatch> {
  const env = opts.env ?? browserEnv();
  // S13i: none: calibrated on the room. S13x: a tuning saved on /dev/micro is for development
  // only (`dev`): in a lesson it replaced the calibration with a threshold 30 × the noise
  const manual = opts.tuning ?? (opts.dev ? savedTuning() : null);
  const tuning = manual ?? DEFAULT_TUNING;
  const room = new RoomLevel();
  const stream = await env.getUserMedia(MIC_CONSTRAINTS);
  const ctx = env.newContext();
  const resume = () => {
    if (ctx.state === "suspended") void ctx.resume().catch(() => undefined);
  };
  resume();
  const noGesture = env.onGesture(resume);
  const analyser = ctx.createAnalyser();
  analyser.fftSize = 1024;
  ctx.createMediaStreamSource(stream).connect(analyser);
  const buf = new Float32Array(analyser.fftSize);
  // S13p: a stream that stops (device unplugged, another tab took it, muted by the system) is
  // opened again by the caller, without the student cutting and turning the microphone back on
  let lost = false;
  const lose = () => {
    if (lost) return;
    lost = true;
    opts.onLost?.();
  };
  (stream.getAudioTracks?.() ?? []).forEach((tr) => {
    tr.addEventListener?.("ended", lose);
    tr.addEventListener?.("mute", () => setTimeout(() => tr.muted && lose(), 1500));
  });
  const detector = new VoiceDetector(tuning.level, tuning.minMs, tuning.factor);
  let tutor = false;
  let paused = false;
  const stopTimer = env.every(() => {
    if (ctx.state === "suspended") resume();
    if (ctx.state === "closed") return lose();
    analyser.getFloatTimeDomainData(buf);
    const level = rms(buf);
    const loud = tutor || !!opts.speaking?.(); // S13i: Gribou's voice raises the threshold too
    if (!paused && !manual) room.feed(level, loud);
    const threshold = manual ? tuning.level * (loud ? tuning.factor : 1) : room.threshold(loud, tuning);
    const voice = !paused && detector.feed(level, env.now(), loud, threshold);
    opts.onLevel?.({ rms: level, threshold, context: ctx.state, tutorSpeaking: loud, paused, voice });
    if (voice) onVoice();
  }, 50);
  return {
    stream,
    stop: () => {
      lost = true; // stopped on purpose: never reported as lost
      stopTimer();
      noGesture();
      stream.getTracks().forEach((tr) => tr.stop());
      void ctx.close().catch(() => undefined);
    },
    setTutorSpeaking: (on) => {
      tutor = on;
    },
    pause: (on) => {
      if (on === paused) return; // S13d: called at every render; only a change resets
      paused = on;
      detector.reset();
    },
  };
}
