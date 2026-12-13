// S11c: the voice of a lesson « au fil ». Each step written by the API has its beats said in
// background; GET /api/generation/fil/{id}/voix/{step} gives, per beat, the audio, its duration
// and the word timings put back on the `say` (null: a beat without sound, it keeps its
// estimated duration). Pure helpers (tested by Vitest):
// - `withVoice`: while a beat's audio plays, the sound leads the time: the beat lasts the
//   audio + a short pause, its drawings share that time (`splitBeat`), the karaoke uses the
//   real word timings;
// - `voicedSteps`: how many steps may play (a step whose voice is not there yet waits, like a
//   step not written yet);
// - `audioCommand`: what the <audio> element must do at a given moment of the player.
import { ACTIVE, MUTE_MAX, WRITE_CPS, splitBeat, withWriting, writeFloor, writes, type Action, type Segment } from "@/lib/board/timing";

import { estimateWordTimings, type WordTiming } from "./words";

export interface BeatVoice {
  url: string;
  duration: number; // seconds of audio at 1x
  words: WordTiming[] | null; // null: estimated over the audio duration
  // SN1 (groups): the beat is a part of a longer file: it starts `start` s into it, and `gap` s
  // of silence of the voice already follow it (taken off the pause of the player)
  start?: number;
  gap?: number;
}

/** The voice of one step, as answered by the API, with the texts it was said for. */
export interface StepVoice {
  sig: string; // the texts of the step when its voice was asked (a step written again: asked again)
  beats: (BeatVoice | null)[];
  solution: (BeatVoice | null)[];
  announce?: BeatVoice | null; // S11f: « Étape suivante : … » before the step (transitions.ts)
}

export type VoiceMap = ReadonlyMap<string, StepVoice | "none">;

export const VOICE_PAUSE = 0.6; // seconds after a said beat (VOIX_PAUSE_S of the API; S11f: 0.3 → 0.6)
/** S11f: seconds after the last beat of a step (VOIX_PAUSE_ETAPE_S of the API). */
export const STEP_PAUSE = 1.2;
/** S11e: after the last beat of a solution said, the lesson goes on about 0.8 s later. */
export const SOLUTION_TAIL = 0.5;

/** SN1: the pause after a beat follows what was just said (seconds, set by the API). */
export interface Pauses {
  linked: number; // between two linked ideas
  definition: number; // after a definition or a framed result
  before: number; // before a result, a title or a question
  rhythm?: Rhythm; // SN3: the tutor's own pace
}

/** SN3: the pace of a tutor (api config/tuteurs.toml, `rythme`): factors around 1, applied by
 * the player only (the audio and its cache never change). */
export interface Rhythm {
  pauses: number; // pauses after a beat (the result stays within the pauses of SN1)
  writing: number; // speed of the hand
  silences: number; // end of a step, silence between a writing and its sentence
  variation: number; // 0..0.3: the pauses vary from a beat to the next
}
export const RHYTHM: Rhythm = { pauses: 1, writing: 1, silences: 1, variation: 0 };
export const RHYTHM_MIN = 0.8;
export const RHYTHM_MAX = 1.25;
const WAVE = [-1, 0.5, 0, 1, -0.5]; // variation of the pauses, beat after beat (no randomness)

/** The rhythm sent by the API, each factor kept in its bounds (an invalid one: 1). */
export function readRhythm(raw: unknown): Rhythm {
  const r = (raw && typeof raw === "object" ? raw : {}) as Record<string, unknown>;
  const f = (v: unknown) => (typeof v === "number" && Number.isFinite(v) ? Math.min(RHYTHM_MAX, Math.max(RHYTHM_MIN, v)) : 1);
  const variation = typeof r.variation === "number" && Number.isFinite(r.variation) ? Math.min(0.3, Math.max(0, r.variation)) : 0;
  return { pauses: f(r.pauses), writing: f(r.writing), silences: f(r.silences), variation };
}

/** The pause after beat `i` at the tutor's pace: never out of the pauses of SN1 (the shortest
 * and the longest of `linked`, `definition`, `before` and the plain one). */
export function tutorPause(base: number, i: number, plain: number, pauses: Pauses): number {
  const r = pauses.rhythm;
  if (!r) return base;
  const all = [plain, pauses.linked, pauses.definition, pauses.before];
  const scaled = base * r.pauses * (1 + r.variation * WAVE[i % WAVE.length]);
  return Math.min(Math.max(...all), Math.max(Math.min(...all), scaled));
}

/** SN3: voice and writing of a said beat, together or one after the other. */
export type Stagger = "together" | "write-first" | "speak-first";
export const STAGGER_WRITE_MAX = 1.2; // longest writing (s) done in silence, before or after the voice
export const STAGGER_SHORT_S = 2.5; // a sentence this short is said first, then written
export const STAGGER_LONG_S = 4; // a sentence this long comments what was just written
export const STAGGER_GAP = 0.2; // silence between the writing and the voice

/** How a beat is played, from the length of its sentence (`said`, s of voice) and of what it
 * writes (`writing`, s for the hand): a short text with a long sentence is written first, in
 * silence, then commented; a short sentence is said first, then written in silence; else the
 * hand writes while the tutor speaks. Only beats that write and do nothing else (never a
 * title: it opens its step with the sentence). */
export function staggerOf(said: number, writing: number, acts: Action[]): Stagger {
  if (!acts.length || !acts.every((x) => writes(x) && x.do !== "section") || writing <= 0 || writing > STAGGER_WRITE_MAX) return "together";
  if (said <= STAGGER_SHORT_S) return "speak-first";
  return said >= STAGGER_LONG_S ? "write-first" : "together";
}
export const PAUSES: Pauses = { linked: 0.3, definition: 0.5, before: 0.7 };
export type PauseKind = "linked" | "definition" | "before" | "plain";

const LINK = /^(donc|et|or|mais|car|puis|ainsi|alors|ensuite|autrement dit|c'est-à-dire|c’est-à-dire|d'où|d’où|ce qui|soit|du coup|en effet|par exemple|parce que)[\s,]/i;
const DEFINES = /\b(on appelle|s'appelle|s’appelle|est appelée?s?|par définition|on définit|on note|c'est ce qu'on appelle|c’est ce qu’on appelle)\b/i;
const does = (seg: Segment | undefined, ...kinds: string[]) => !!seg?.acts.some((a) => kinds.includes((a.act as Action).do));

/** What the pause after `seg` is for, from what the player already knows: the next beat frames
 * a result, opens a section or is the « À toi » ("before"); this beat frames something or
 * states a definition ("definition"); the next sentence goes on with the same idea
 * ("linked"); "plain" otherwise (the pause of before SN1). Never a field of the scenario. */
export function pauseKind(seg: Segment, next: Segment | undefined): PauseKind {
  if (!next || next.stepId !== seg.stepId) return "plain";
  if (next.kind === "ask" || does(next, "box", "section")) return "before";
  if (does(seg, "box") || DEFINES.test(seg.say)) return "definition";
  if (next.kind !== seg.kind) return "plain";
  return LINK.test(next.say.trimStart()) || /[:,;…]\s*$/.test(seg.say) ? "linked" : "plain";
}

type StepLike = { id: string; beats: { say: string }[]; question?: { solution: { say: string }[] } | null };

/** The texts of a step (beats then solution): a step written again has another signature. */
export function stepSig(step: StepLike): string {
  const says = [...step.beats.map((b) => b.say), "|", ...(step.question?.solution ?? []).map((b) => b.say)];
  return JSON.stringify(says);
}

/** R34 (essai du 13/12, point 5): how long a step waits for its voice before it plays
 * without it (its subtitles shown): a voice that never comes (a synthesis stuck at the provider)
 * held the board until « la suite n'est pas arrivée à temps ». The voice coming later is still
 * taken while the step has not started. */
export const STEP_VOICE_WAIT_MS = 15_000;

/** R34: the voice of `step` when its own is late: the beats of `old` (the voice of the same step
 * made of fewer beats, F1) whose text is unchanged keep their sound, the others have none;
 * "none" when nothing can be kept. */
export function lateVoice(step: StepLike, sig: string, old: StepVoice | "none" | undefined): StepVoice | "none" {
  if (!old || old === "none") return "none";
  let said: unknown;
  try {
    said = JSON.parse(old.sig);
  } catch {
    return "none";
  }
  if (!Array.isArray(said)) return "none";
  const end = said.indexOf("|");
  const texts = (end < 0 ? said : said.slice(0, end)) as unknown[];
  const beats = step.beats.map((b, i) => (texts[i] === b.say ? (old.beats[i] ?? null) : null));
  if (!beats.some(Boolean)) return "none";
  return { sig, beats, solution: (step.question?.solution ?? []).map(() => null) };
}

/** R34: `p`, or "late" once `ms` have passed (`p` goes on). */
export function orLate<T>(p: Promise<T>, ms: number): Promise<T | "late"> {
  return new Promise((resolve, reject) => {
    const id = setTimeout(() => resolve("late"), ms);
    p.then((v) => {
      clearTimeout(id);
      resolve(v);
    }, (e) => {
      clearTimeout(id);
      reject(e);
    });
  });
}

/** The answer of GET …/voix/{step} as a StepVoice ("none": the step was not said). */
export function readStepVoice(body: unknown, sig: string): StepVoice | "none" {
  const b = (body ?? {}) as { type?: string; beats?: unknown; solution?: unknown; announce?: unknown };
  if (b.type !== "voice") return "none";
  const read = (list: unknown): (BeatVoice | null)[] =>
    Array.isArray(list)
      ? list.map((x) => {
          const v = x as Partial<BeatVoice> | null;
          if (!v || typeof v.url !== "string" || typeof v.duration !== "number" || !(v.duration > 0)) return null;
          const words = Array.isArray(v.words) ? (v.words as WordTiming[]) : null;
          const out: BeatVoice = { url: v.url, duration: v.duration, words };
          if (typeof v.start === "number" && v.start >= 0) out.start = v.start;
          if (typeof v.gap === "number" && v.gap > 0) out.gap = v.gap;
          return out;
        })
      : [];
  const out: StepVoice = { sig, beats: read(b.beats), solution: read(b.solution) };
  if (b.announce) out.announce = read([b.announce])[0];
  return out;
}

/** The segments with the voice of their step: duration = audio + pause, drawings spread over it,
 * real word timings. A beat without voice (or whose text changed) is left as it was. */
export function withVoice(lesson: Segment[], voices: VoiceMap | undefined, pause = VOICE_PAUSE, stepPause = STEP_PAUSE, pauses: Pauses = PAUSES): Segment[] {
  if (!voices || !voices.size) return lesson;
  return lesson.map((seg, i) => {
    const v = voices.get(seg.stepId);
    if (!v || v === "none" || (seg.kind !== "beat" && seg.kind !== "solution")) return seg;
    const beat = (seg.kind === "beat" ? v.beats : v.solution)[seg.index];
    if (!beat) return seg;
    const lastOfSolution = seg.kind === "solution" && !(lesson[i + 1]?.kind === "solution" && lesson[i + 1].stepId === seg.stepId);
    // S11f: the last beat of a step (no question after it) ends on a longer pause
    const lastOfStep = seg.kind === "beat" && lesson[i + 1]?.stepId !== seg.stepId;
    const acts0 = seg.acts.map((a) => a.act as Action);
    // S11f: a beat whose writing needs more than its voice lasts longer (the tutor is silent)
    // SN1: the pause follows the meaning; a beat of a group already ends on `gap` s of silence
    const kind = pauseKind(seg, lesson[i + 1]);
    const rhythm = pauses.rhythm ?? RHYTHM;
    const after = Math.max(0, tutorPause(kind === "plain" ? pause : pauses[kind], i, pause, pauses) - (beat.gap ?? 0));
    const endPause = lastOfStep ? stepPause * rhythm.silences : 0;
    // SN3: the hand of the tutor writes at its own speed, in a larger or smaller part of the beat
    const share = Math.min(0.95, Math.max(0.6, ACTIVE / rhythm.writing));
    const hand = writeFloor(acts0, WRITE_CPS * rhythm.writing) * ACTIVE; // s the hand needs
    const floor = hand / share;
    // SN3: voice and writing one after the other (never a beat of a group: one file goes on)
    const mode = beat.start === undefined ? staggerOf(beat.duration, hand, acts0) : "together";
    const gap = Math.min(STAGGER_GAP * rhythm.silences, MUTE_MAX - hand); // silent writing ≤ 1.5 s
    let lead = 0; // s of silent writing before the voice
    let said: number;
    let acts: Segment["acts"];
    if (mode === "write-first") {
      lead = hand + gap;
      said = lead + beat.duration + after;
      acts = splitBeat(acts0, hand, undefined, 1);
    } else if (mode === "speak-first") {
      const t0 = beat.duration + gap;
      said = Math.max(beat.duration + after, t0 + hand + 0.1);
      acts = splitBeat(acts0, hand, undefined, 1).map((a) => ({ ...a, t0: a.t0 + t0, t1: a.t1 + t0 }));
    } else {
      said = withWriting(beat.duration + after, floor); // S13n: ≤ 1.5 s silent
      acts = splitBeat(acts0, said + (lastOfSolution ? SOLUTION_TAIL : 0), undefined, share); // the pause stays silent
    }
    const dur = said + (lastOfSolution ? SOLUTION_TAIL : 0) + endPause;
    const words0 = beat.words && beat.words.length ? beat.words : estimateWordTimings(seg.say, beat.duration / 0.9);
    const words = lead ? words0.map((w) => ({ ...w, start: w.start + lead, end: w.end + lead })) : words0;
    const audio: NonNullable<Segment["audio"]> = { url: beat.url, duration: beat.duration };
    if (lead) audio.at = lead;
    if (beat.start !== undefined) audio.from = beat.start;
    return { ...seg, dur, acts, words, audio };
  });
}

/** How many of `steps` may play: the first ones whose voice is there (or not asked). */
export function voicedSteps(steps: StepLike[], voices: VoiceMap, sigs: ReadonlyMap<string, string>): number {
  let n = 0;
  for (const step of steps) {
    const v = voices.get(step.id);
    const sig = sigs.get(step.id) ?? stepSig(step);
    if (v === undefined || (v !== "none" && v.sig !== sig)) break;
    n++;
  }
  return n;
}

export type AudioCommand =
  | { do: "stop" } // pause the audio (no sound now)
  | { do: "play"; url: string; at: number }; // play `url` from `at` seconds (at 1x)

/** What the audio must do: the beat's audio from the player's time, while it plays and its
 * speech is not over; nothing otherwise. */
export function audioCommand(seg: Pick<Segment, "audio"> | undefined, t: number, playing: boolean): AudioCommand {
  const a = seg?.audio;
  if (!playing || !a || t >= a.duration - 0.02) return { do: "stop" };
  return { do: "play", url: a.url, at: Math.max(0, t) + (a.from ?? 0) };
}

/** The audio drifted from the player's time (a seek, a jump back, a slow device). */
export const DRIFT_S = 0.25;
export function drifted(audioTime: number, t: number): boolean {
  return Math.abs(audioTime - t) > DRIFT_S;
}
