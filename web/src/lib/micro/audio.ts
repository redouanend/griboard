// MIC1: what the microphone needs from the browser's audio on iPhone.
// - The recording's format: WebKit records only AAC in MP4 (`audio/mp4`), never webm / ogg.
//   Elsewhere nothing changes (the browser's own default: webm in Chrome, ogg in Firefox).
// - The AudioContext: WebKit keeps one made outside a gesture « suspended » (the analyser then
//   reads zeros: no voice, no silence ever heard). On iOS the microphone's context is made and
//   resumed in the touch that opens the microphone, and used by that one listening.
// MIC2 (trial of 19/12, 20 h 58: no tutor's voice at all on iPhone after MIC1): on iOS an open
// microphone puts the audio session in « play-and-record » (the voice processing ducks the
// playback, or sends it to the earpiece), and a context kept alive keeps the session there. So
// on iOS the microphone is open only while the student speaks: `openMicSession` (in the touch)
// asks « play-and-record » and makes the context; its close (after `track.stop()`) closes the
// context and asks « playback » (loudspeaker, full volume) — `navigator.audioSession`, Safari
// 16.4 and later. Elsewhere nothing changes.
import { isIOS } from "./ios";

export interface RecorderCtorLike {
  isTypeSupported?: (type: string) => boolean;
}

/** The type to ask the recorder for: undefined = the browser's default (a browser that records
 * webm or ogg); `audio/mp4` on a browser that records only that (iPhone). */
export function recorderType(Ctor: RecorderCtorLike | undefined | null): string | undefined {
  const can = Ctor?.isTypeSupported;
  if (typeof can !== "function") return undefined;
  const ok = (t: string) => {
    try {
      return !!can.call(Ctor, t);
    } catch {
      return false;
    }
  };
  if (["audio/webm", "audio/webm;codecs=opus", "audio/ogg", "audio/ogg;codecs=opus"].some(ok)) return undefined;
  return ["audio/mp4", "audio/mp4;codecs=mp4a.40.2", "audio/aac"].find(ok);
}

/** The type of the recording sent to the API (its base, no codecs). */
export function blobType(recorderMime: string | undefined, chunkType: string | undefined, asked: string | undefined): string {
  const base = (recorderMime || chunkType || asked || "audio/webm").split(";")[0]!.trim().toLowerCase();
  return base === "video/mp4" ? "audio/mp4" : base; // WebKit may say video/mp4 for audio only
}

/** The file name of a recording (the API reads the type, the name only helps a human). */
export function recordingFile(type: string): string {
  const base = type.split(";")[0]!.trim().toLowerCase();
  const ext = base === "audio/mp4" ? "m4a" : base === "audio/mpeg" ? "mp3" : (base.split("/")[1] ?? "webm");
  return `reponse.${ext}`;
}

// --- the AudioContext ------------------------------------------------------------------------

type Ctx = new () => AudioContext;
export interface AudioWindow {
  AudioContext?: Ctx;
  webkitAudioContext?: Ctx;
  addEventListener?: (type: string, fn: () => void, opts?: AddEventListenerOptions) => void;
}

let shared: AudioContext | null = null;
let armedOn: AudioWindow | null = null;

const ctorOf = (w: AudioWindow): Ctx | undefined => w.AudioContext ?? w.webkitAudioContext;

/** Resumes a suspended context (allowed in a gesture; elsewhere it may stay pending). */
export function wake(ctx: AudioContext | null | undefined): void {
  if (ctx && ctx.state === "suspended") void ctx.resume?.()?.catch?.(() => undefined);
}

/** The microphone's context on iOS, made at once if none. */
export function sharedContext(w: AudioWindow = globalThis as unknown as AudioWindow): AudioContext | null {
  if (shared && shared.state !== "closed") return shared;
  const C = ctorOf(w);
  if (!C) return null;
  try {
    shared = new C();
  } catch {
    shared = null;
  }
  return shared;
}

/** MIC2: closes the microphone's context (iOS): no context left alive once the microphone is
 * closed (it kept the audio session in a category that lowered the tutor's voice). */
export function closeShared(): void {
  const ctx = shared;
  shared = null;
  if (ctx && ctx.state !== "closed") void ctx.close?.()?.catch?.(() => undefined);
}

// --- the audio session (iOS, Safari 16.4 and later) -------------------------------------------

export type SessionType = "auto" | "playback" | "play-and-record" | "ambient" | "transient" | "transient-solo";
export interface SessionNav {
  audioSession?: { type: string };
}
const navOf = (): SessionNav | undefined => (typeof navigator === "undefined" ? undefined : (navigator as unknown as SessionNav));

/** MIC2: sets `navigator.audioSession.type` when the browser has it (else nothing). */
export function setSessionType(type: SessionType, n: SessionNav | undefined = navOf()): void {
  try {
    const s = n?.audioSession;
    if (s && s.type !== type) s.type = type;
  } catch {
    // an older WebKit: the session stays as the browser decides
  }
}

/** MIC2 (iOS): the microphone opens, in the student's touch: « play-and-record », and the
 * context the listening will use, made and resumed now (a gesture). Returns its close: once the
 * tracks are stopped, the context is closed and the session goes back to « playback » (the
 * tutor's voice on the loudspeaker, full volume). Elsewhere: nothing, and a close that does
 * nothing. */
export function openMicSession(w: AudioWindow = globalThis as unknown as AudioWindow, ios = isIOS(), n: SessionNav | undefined = navOf()): () => void {
  if (!ios) return () => undefined;
  setSessionType("play-and-record", n);
  wake(sharedContext(w));
  let closed = false;
  return () => {
    if (closed) return;
    closed = true;
    closeShared();
    setSessionType("playback", n);
  };
}

/** iOS: the lesson's audio session is « playback » (the voice on the loudspeaker, never
 * ambient), and a touch resumes the microphone's context while one is open (never makes one:
 * MIC2). Once per window. */
export function armAudio(w: AudioWindow = globalThis as unknown as AudioWindow, ios = isIOS(), n: SessionNav | undefined = navOf()): void {
  if (!ios) return;
  setSessionType("playback", n);
  if (armedOn === w || !w.addEventListener) return;
  armedOn = w;
  const on = () => wake(shared && shared.state !== "closed" ? shared : null);
  for (const type of ["touchend", "pointerdown", "click", "keydown"]) w.addEventListener(type, on, { capture: true, passive: true });
}

export interface MicContext {
  ctx: AudioContext;
  /** Releases it: closed (MIC2: on iOS too). */
  done: () => void;
}

/** The context of one listening: on iOS the microphone's one (made in the touch that opened the
 * microphone, `openMicSession`; resumed now), closed when the listening ends (MIC2); else a new
 * one as before. */
export function micContext(w: AudioWindow, make: () => AudioContext, ios = isIOS()): MicContext | null {
  if (ios) {
    const ctx = sharedContext(w);
    if (ctx) {
      wake(ctx);
      return { ctx, done: closeShared };
    }
  }
  const ctx = make();
  wake(ctx);
  return { ctx, done: () => void ctx.close?.()?.catch?.(() => undefined) };
}

/** Tests: forgets the shared context and the armed window. */
export function resetAudio(): void {
  shared = null;
  armedOn = null;
}
