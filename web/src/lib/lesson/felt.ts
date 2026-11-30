// Discreet felt-pen noise while the board draws: synthesized with Web Audio (filtered noise,
// no audio file, no network), low volume. The context is created on a user gesture (browsers
// refuse sound before one).
import type { BoardState } from "@/lib/board/state";

export const FELT_VOLUME = 0.035;

/** Is the pen drawing at this instant (a text being written or a stroke being traced)? */
export function penActive(state: BoardState): boolean {
  return state.els.some((e) => e.draw > 0 && e.draw < 1 && !e.fade && !e.isAsk && e.erase === 0);
}

type AudioCtor = typeof AudioContext;

export class FeltSound {
  private ctx: AudioContext | null = null;
  private gain: GainNode | null = null;
  private wobble: OscillatorNode | null = null;
  private depth: GainNode | null = null;
  private on = false;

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
    depth.gain.value = FELT_VOLUME * 0.3;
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

  /** Fade the noise in or out (30 ms ramp, no click). */
  set(drawing: boolean): void {
    if (!this.ctx || !this.gain || drawing === this.on) return;
    this.on = drawing;
    const now = this.ctx.currentTime;
    const g = this.gain.gain;
    g.cancelScheduledValues(now);
    g.setTargetAtTime(drawing ? FELT_VOLUME : 0, now, 0.03);
    if (this.depth) {
      if (drawing) this.depth.connect(g);
      else this.depth.disconnect();
    }
  }

  close(): void {
    this.set(false);
    void this.ctx?.close();
    this.ctx = null;
    this.gain = null;
    this.wobble = null;
    this.depth = null;
  }
}
