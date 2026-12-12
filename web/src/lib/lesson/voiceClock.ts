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
import { floor } from "./floor";

/** What the clock uses of an <audio> element (a fake one in the tests). */
export interface AudioEl {
  src: string;
  currentTime: number;
  readonly paused: boolean;
  readonly ended: boolean;
  readonly readyState: number;
  playbackRate: number;
  preload: string;
  volume?: number; // S13: lowered while the student speaks, faded out on a cut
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
  from?: number; // SN1: s into the file the beat starts at (a group of sentences in one file)
}

export const VOICE_WAIT_MS = 2000; // longest wait for an audio before the beat goes on silent
export const FROM_START_S = 0.3;
export const FLOOR_WAIT_MS = 20000; // R32: longest wait for the floor before a beat goes on silent // a pass starting before this time starts the audio at 0

type Phase = "wait" | "play" | "done" | "silent";

export class VoiceClock {
  private els: AudioEl[];
  private cur = 0;
  private pass = "";
  private phase: Phase = "done";
  private waitFrom = 0;
  private firstWait = 0; // R32: when the beat began to wait (the floor waited for at most FLOOR_WAIT_MS)
  private seekTo: number | null = null;
  private heard = false;
  private speed = 1;
  private on = false;
  private offs: (() => void)[] = [];
  /** The browser refused the sound (no gesture of the student yet), or lets it play again:
   * the lesson goes on without the voice and asks for a touch. */
  private onBlocked: ((blocked: boolean) => void) | null = null;
  watchBlocked(fn: (blocked: boolean) => void): () => void {
    this.onBlocked = fn;
    return () => {
      if (this.onBlocked === fn) this.onBlocked = null;
    };
  }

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
        this.onBlocked?.(false);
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
      // R32 (R2 G2): while another voice holds the floor (a reaction, a relance, the student),
      // the 2 s are not counted: the beat waits for the floor, then is said (never silent
      // because another voice spoke first); at most FLOOR_WAIT_MS in all
      if (!this.heard && this.on && floor.busy(this.holder) && now - this.firstWait < FLOOR_WAIT_MS) {
        this.waitFrom = now;
        return t;
      }
      if (this.heard) this.phase = "play";
      else if (now - this.waitFrom >= VOICE_WAIT_MS) {
        // R32: said in the console (the next trial names the cause of a step without voice)
        if (floor.busy(this.holder)) console.warn("[griboard] voix d'une phrase de l'étape sautée : une autre voix garde la parole");
        this.phase = "silent";
        a.pause();
        this.dropFloor();
      } else {
        if (a.paused && this.on) this.start();
        return t;
      }
    }
    if (this.phase === "play") {
      const from = beat.from ?? 0;
      // SN1: a beat of a group ends where the next one starts in the file, not with the file
      const over = a.ended || (beat.from !== undefined && a.currentTime - from >= beat.duration);
      if (over) {
        this.phase = "done";
        if (!a.ended && !a.paused) a.pause();
        this.dropFloor();
        return Math.max(t, beat.duration);
      }
      if (a.paused && this.on) this.start(); // back from a pause: goes on where it was
      return Math.max(t, Math.min(a.currentTime - from, beat.duration));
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
    if (!on) this.dropFloor();
  }

  /** S13: the volume of the tutor's voice (1: full; HALF_VOLUME while the student speaks). */
  setVolume(volume: number): void {
    clearInterval(this.fading);
    this.volume = volume;
    for (const a of this.els) a.volume = volume;
  }

  /** S13: the voice fades out in `ms` (a sentence cut), then pauses; the volume comes back
   * with `setVolume`. */
  fadeOut(ms: number): void {
    clearInterval(this.fading);
    const a = this.audio;
    const from = a.volume ?? this.volume;
    const t0 = Date.now();
    this.fading = setInterval(() => {
      const k = Math.min(1, (Date.now() - t0) / Math.max(1, ms));
      a.volume = from * (1 - k);
      if (k >= 1) {
        clearInterval(this.fading);
        a.pause();
        this.dropFloor();
      }
    }, 16);
  }

  setSpeed(speed: number): void {
    // the browser throws outside its range (Chrome: 0.0625 to 16); the tests play faster
    this.speed = Math.min(16, Math.max(0.0625, speed));
    speed = this.speed;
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
    this.dropFloor();
  }

  private volume = 1;
  private fading: ReturnType<typeof setInterval> | undefined;

  private quiet(): void {
    this.pass = "";
    this.phase = "done";
    if (!this.audio.paused) this.audio.pause();
    this.dropFloor();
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
    const at = (t < FROM_START_S ? 0 : t) + (beat.from ?? 0);
    if (a.readyState >= 1) a.currentTime = at;
    else if (at > 0) this.seekTo = at; // put in place once its metadata came
    a.playbackRate = this.speed;
    a.volume = this.volume;
    this.phase = "wait";
    this.waitFrom = now;
    this.firstWait = now;
    if (this.on) this.start();
  }

  // S13r: the step's voice holds the floor while it plays; another voice (a relance, Gribou,
  // an answer) pauses it, and it never starts while another one speaks (it waits, then goes on)
  private holder = { stop: () => this.yieldFloor() };
  private release: (() => void) | null = null;
  private yieldFloor(): void {
    this.release = null;
    clearInterval(this.fading);
    for (const a of this.els) if (!a.paused) a.pause();
  }
  private dropFloor(): void {
    this.release?.();
    this.release = null;
  }

  private start(): void {
    if (floor.busy(this.holder)) return;
    this.release ??= floor.claim(this.holder);
    const pass = this.pass;
    this.audio.play().catch((e: unknown) => {
      // refused (no gesture yet: NotAllowedError) or failed: a silent beat, with its estimated
      // duration; the lesson never waits for a voice that cannot play
      if ((e as { name?: string } | null)?.name === "NotAllowedError") this.onBlocked?.(true);
      if (this.pass !== pass || this.phase !== "wait") return;
      this.phase = "silent";
      this.dropFloor();
    });
  }
}
