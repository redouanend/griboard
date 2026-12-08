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
import { splitBeat, withWriting, writeFloor, type Action, type Segment } from "@/lib/board/timing";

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
}
export const PAUSES: Pauses = { linked: 0.3, definition: 0.5, before: 0.7 };
export type PauseKind = keyof Pauses | "plain";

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
    const after = Math.max(0, (kind === "plain" ? pause : pauses[kind]) - (beat.gap ?? 0));
    const said = withWriting(beat.duration + after, writeFloor(acts0)); // S13n: ≤ 1.5 s silent
    const dur = said + (lastOfSolution ? SOLUTION_TAIL : 0) + (lastOfStep ? stepPause : 0);
    const acts = splitBeat(acts0, dur - (lastOfStep ? stepPause : 0)); // the pause stays silent
    const words = beat.words && beat.words.length ? beat.words : estimateWordTimings(seg.say, beat.duration / 0.9);
    const audio: NonNullable<Segment["audio"]> = { url: beat.url, duration: beat.duration };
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
