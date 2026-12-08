// Discreet felt-pen noise while the board draws: synthesized with Web Audio (filtered noise,
// no audio file, no network), low volume. The context is created on a user gesture (browsers
// refuse sound before one).
import type { BoardState } from "@/lib/board/state";

/** S11g2: the loudest felt noise (the slider at its end; it was the only volume before S11g2). */
export const FELT_MAX = 0.035;
/** S11g2: default level of the slider, 0..1 (a quarter of the old volume: « insupportable »). */
export const FELT_DEFAULT_LEVEL = 0.25;
/** S11g2: while the tutor speaks the noise is lowered again (about half). */
export const FELT_UNDER_VOICE = 0.5;
export const FELT_VOLUME = FELT_MAX * FELT_DEFAULT_LEVEL;

/** Gain of the noise: `level` (slider 0..1, 0 = off), lowered while the tutor speaks. */
export function feltGain(level: number, drawing: boolean, speaking: boolean): number {
  if (!drawing || !(level > 0)) return 0;
  return FELT_MAX * Math.min(1, level) * (speaking ? FELT_UNDER_VOICE : 1);
}

/** Is the pen drawing at this instant (a text being written or a stroke being traced)? */
export function penActive(state: BoardState): boolean {
  return state.els.some((e) => e.draw > 0 && e.draw < 1 && !e.fade && !e.isAsk && e.erase === 0);
}

/** SN2: colour of the ink being written at this instant (null: nothing written, or the
 * default ink): a change of colour is a change of pen (the cap noise). */
export function penColor(state: BoardState): string | null {
  const e = state.els.find((x) => x.draw > 0 && x.draw < 1 && !x.fade && !x.isAsk && x.erase === 0);
  return e ? ((e.el as { color?: string | null }).color ?? "default") : null;
}

/** S13p: how hard the pen rubs at this instant, 0..1 (the noise follows the stroke, not a
 * global duration): in a text, a small rub per letter, silence on the spaces and when the
 * pen lifts between two letters, softer on a dot or a comma; a slight variation from letter
 * to letter; any other stroke (a line, a curve, a figure) rubs evenly, lifting at its end. */
export function penStroke(state: BoardState): number {
  const on = state.els.filter((e) => e.draw > 0 && e.draw < 1 && !e.fade && !e.isAsk && e.erase === 0);
  if (!on.length) return 0;
  return Math.max(...on.map((e) => strokeAt((e.el as { type?: string; text?: unknown }).type === "text" ? String((e.el as { text?: unknown }).text ?? "") : null, e.draw)));
}

/** The rub at `p` (0..1) of a text being written (`text`), or of another stroke (null). */
export function strokeAt(text: string | null, p: number): number {
  if (text === null || !text.length) return p > 0.97 ? 0.3 : 1;
  const at = p * text.length;
  const i = Math.min(text.length - 1, Math.floor(at));
  const frac = at - i;
  const c = text[i];
  if (/\s/.test(c)) return 0; // between two words: the pen is lifted
  if (frac > 0.82) return 0.15; // lifted between two letters
  const jitter = 0.85 + 0.3 * (((i * 2654435761) >>> 0) % 1000) / 1000; // the same each time
  const base = /[.,;:'’·]/.test(c) ? 0.35 : /[$\{}^_]/.test(c) ? 0.5 : 1;
  return Math.min(1, base * jitter * (0.55 + 0.45 * Math.sin(Math.PI * Math.min(1, frac / 0.82))));
}

type AudioCtor = typeof AudioContext;

export class FeltSound {
  private ctx: AudioContext | null = null;
  private gain: GainNode | null = null;
  private wobble: OscillatorNode | null = null;
  private depth: GainNode | null = null;
  private target = 0;

  /** Create the audio graph (call from a click or a key press). */
  unlock(): void {
    if (this.ctx) {
      if (this.ctx.state === "suspended") void this.ctx.resume();
      return;
    }
    const w = globalThis as unknown as { AudioContext?: AudioCtor; webkitAudioContext?: AudioCtor };
    const Ctor = w.AudioContext ?? w.webkitAudioContext;
    if (!Ctor) return;
    const ctx = new Ctor();
    // two seconds of white noise, looped
    const buf = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate);
    const data = buf.getChannelData(0);
    let seed = 12345;
    for (let i = 0; i < data.length; i++) {
      seed = (seed * 1103515245 + 12345) & 0x7fffffff;
      data[i] = (seed / 0x7fffffff) * 2 - 1;
    }
    const src = ctx.createBufferSource();
    src.buffer = buf;
    src.loop = true;
    // a felt tip on a board: soft, mid-high rustle
    const band = ctx.createBiquadFilter();
    band.type = "bandpass";
    band.frequency.value = 2600;
    band.Q.value = 0.7;
    const low = ctx.createBiquadFilter();
    low.type = "lowpass";
    low.frequency.value = 5200;
    const gain = ctx.createGain();
    gain.gain.value = 0;
    // slow wobble of the volume (strokes are not perfectly even)
    const wobble = ctx.createOscillator();
    wobble.frequency.value = 5.5;
    const depth = ctx.createGain();
    depth.gain.value = 0;
    wobble.connect(depth);
    src.connect(band).connect(low).connect(gain).connect(ctx.destination);
    src.start();
    wobble.start();
    this.ctx = ctx;
    this.gain = gain;
    this.wobble = wobble;
    // the wobble modulates the gain only while drawing (see set)
    this.depth = depth;
  }

  /** Move the noise to `gain` (see feltGain): 30 ms ramp to start or stop (no click), a slower
   * one (0.25 s) when only the level changes (the voice starts or ends: it comes back gently). */
  set(gain: number, follow = false): void {
    if (!this.ctx || !this.gain || gain === this.target) return;
    const was = this.target;
    this.target = gain;
    const now = this.ctx.currentTime;
    const g = this.gain.gain;
    g.cancelScheduledValues(now);
    // S13p: `follow`, the stroke itself changes (a letter, a space): a short ramp that keeps up
    g.setTargetAtTime(gain, now, follow ? 0.015 : was > 0 && gain > 0 ? 0.25 : 0.03);
    if (this.depth) {
      this.depth.gain.setTargetAtTime(gain * 0.3, now, 0.03);
      if (gain > 0 && was === 0) this.depth.connect(g);
      else if (gain === 0 && was > 0) this.depth.disconnect();
    }
  }

  /** SN2: the small click of a cap when the pen changes colour: two very short bursts of the
   * same noise, at the level of the felt noise (`gain`, see feltGain: 0 = cut with it). */
  cap(gain: number): void {
    const ctx = this.ctx;
    if (!ctx || ctx.state !== "running" || !(gain > 0)) return;
    const now = ctx.currentTime;
    for (const [at, f] of [[0, 2600], [0.07, 1900]] as const) {
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = "triangle";
      osc.frequency.value = f;
      g.gain.setValueAtTime(0, now + at);
      g.gain.linearRampToValueAtTime(Math.min(0.08, gain * 2), now + at + 0.004);
      g.gain.exponentialRampToValueAtTime(0.0001, now + at + 0.035);
      osc.connect(g).connect(ctx.destination);
      osc.start(now + at);
      osc.stop(now + at + 0.05);
    }
  }

  /** S13e: the student left the lesson (another tab or page): silent and suspended (no noise
   * that would go on forever while the clock of the board is stopped); `unlock` resumes it. */
  stop(): void {
    this.set(0);
    if (this.ctx?.state === "running") void this.ctx.suspend();
  }

  close(): void {
    this.set(0);
    void this.ctx?.close();
    this.ctx = null;
    this.gain = null;
    this.wobble = null;
    this.depth = null;
  }
}
