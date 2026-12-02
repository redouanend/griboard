// S11e: the sound leads the time of a said beat. The player asks `step()` at each frame for the
// new time of the beat being played; while the beat's speech lasts, that time is the audio's:
// - the beat's time does not move before its audio plays (event `playing`); an audio that does
//   not come within VOICE_WAIT_MS lets the beat go on without sound (its estimated duration,
//   never another voice);
// - then the time follows `currentTime`, held at the end of the speech until the audio ended
//   (a real audio a little longer than announced is never cut nor said again);
// - an audio that ended is never played again in the same pass through the beat: only a jump
//   of the student (previous beat, seek, « Passer ») starts a new pass (`pass` changes);
// - the audio is put in place (`currentTime`) only at the start of a pass, after its metadata
//   came: never because the file came late;
// - the audio of the next beat is loaded beforehand in a second element (`preload`).
// One voice at a time: a relance or the spoken start is said while the lesson waits.

/** What the clock uses of an <audio> element (a fake one in the tests). */
export interface AudioEl {
  src: string;
  currentTime: number;
  readonly paused: boolean;
  readonly ended: boolean;
  readonly readyState: number;
  playbackRate: number;
  preload: string;
  play(): Promise<void>;
  pause(): void;
  addEventListener(type: string, fn: () => void): void;
  removeEventListener(type: string, fn: () => void): void;
}

/** The said beat being played: `pass` changes when the beat starts again (a jump, another beat). */
export interface VoicedBeat {
  pass: string;
  url: string;
  duration: number; // seconds of speech at 1x
}

export const VOICE_WAIT_MS = 2000; // longest wait for an audio before the beat goes on silent
export const FROM_START_S = 0.3; // a pass starting before this time starts the audio at 0

type Phase = "wait" | "play" | "done" | "silent";

export class VoiceClock {
  private els: AudioEl[];
  private cur = 0;
  private pass = "";
  private phase: Phase = "done";
  private waitFrom = 0;
  private seekTo: number | null = null;
  private heard = false;
  private speed = 1;
  private on = false;
  private offs: (() => void)[] = [];

  constructor(make: () => AudioEl, private base = "") {
    this.els = [make(), make()];
    this.els.forEach((a, i) => {
      a.preload = "auto";
      (a as AudioEl & { preservesPitch?: boolean }).preservesPitch = true;
      const mine = (fn: () => void) => () => {
        if (i === this.cur) fn();
      };
      const listen = (type: string, fn: () => void) => {
        const h = mine(fn);
        a.addEventListener(type, h);
        this.offs.push(() => a.removeEventListener(type, h));
      };
      listen("playing", () => {
        this.heard = true;
      });
      listen("loadedmetadata", () => {
        if (this.seekTo !== null) a.currentTime = this.seekTo;
        this.seekTo = null;
      });
      listen("error", () => {
        if (this.phase === "wait" || this.phase === "play") this.phase = "silent";
      });
    });
  }

  private get audio(): AudioEl {
    return this.els[this.cur];
  }

  private abs(url: string): string {
    return this.base ? new URL(url, this.base).href : url;
  }

  /** The new time of the beat after `dt` seconds of lesson time (`now`: milliseconds). */
  step(beat: VoicedBeat | null, t: number, dt: number, now: number): number {
    if (!beat) {
      this.quiet();
      return t + dt;
    }
    if (beat.pass !== this.pass) this.begin(beat, t, now);
    const a = this.audio;
    if (this.phase === "wait") {
      if (this.heard) this.phase = "play";
      else if (now - this.waitFrom >= VOICE_WAIT_MS) {
        this.phase = "silent";
        a.pause();
      } else {
        if (a.paused && this.on) this.start();
        return t;
      }
    }
    if (this.phase === "play") {
      if (a.ended) {
        this.phase = "done";
        return Math.max(t, beat.duration);
      }
      if (a.paused && this.on) this.start(); // back from a pause: goes on where it was
      return Math.max(t, Math.min(a.currentTime, beat.duration));
    }
    return t + dt; // done (the pause after the speech) or silent
  }

  /** The beat being said is waiting for its audio (the waiting badge is shown). */
  get waiting(): boolean {
    return this.on && this.phase === "wait";
  }

  /** The lesson plays (or not): the sound pauses with it and goes on with it. */
  setOn(on: boolean): void {
    this.on = on;
    if (!on && !this.audio.paused) this.audio.pause();
  }

  setSpeed(speed: number): void {
    this.speed = speed;
    for (const a of this.els) a.playbackRate = speed;
  }

  /** Loads the audio of the next beat in the other element. */
  preload(url: string | null): void {
    if (!url) return;
    const src = this.abs(url);
    const other = this.els[1 - this.cur];
    if (other.src !== src && other.paused) other.src = src;
  }

  dispose(): void {
    this.offs.forEach((f) => f());
    for (const a of this.els) {
      a.pause();
      a.src = "";
    }
  }

  private quiet(): void {
    this.pass = "";
    this.phase = "done";
    if (!this.audio.paused) this.audio.pause();
  }

  private begin(beat: VoicedBeat, t: number, now: number): void {
    this.pass = beat.pass;
    this.heard = false;
    this.seekTo = null;
    if (!this.audio.paused) this.audio.pause();
    if (t >= beat.duration - 0.02) {
      this.phase = "done"; // in the pause after the speech: nothing to say
      return;
    }
    const src = this.abs(beat.url);
    if (this.audio.src !== src && this.els[1 - this.cur].src === src) this.cur = 1 - this.cur; // preloaded
    const a = this.audio;
    if (a.src !== src) a.src = src;
    const at = t < FROM_START_S ? 0 : t;
    if (a.readyState >= 1) a.currentTime = at;
    else if (at > 0) this.seekTo = at; // put in place once its metadata came
    a.playbackRate = this.speed;
    this.phase = "wait";
    this.waitFrom = now;
    if (this.on) this.start();
  }

  private start(): void {
    const pass = this.pass;
    this.audio.play().catch(() => {
      if (this.pass === pass && this.phase === "wait") this.phase = "silent"; // refused: silent beat
    });
  }
}
