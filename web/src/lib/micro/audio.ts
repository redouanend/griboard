// MIC1: what the microphone needs from the browser's audio on iPhone.
// - The recording's format: WebKit records only AAC in MP4 (`audio/mp4`), never webm / ogg.
//   Elsewhere nothing changes (the browser's own default: webm in Chrome, ogg in Firefox).
// - The AudioContext: WebKit keeps one made outside a gesture « suspended » (the analyser then
//   reads zeros: no voice, no silence ever heard). On iOS one context is shared by the page,
//   made and resumed at the student's gestures (any touch, armed when a lesson starts), and
//   never closed; elsewhere each listening makes its own, as before.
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

/** The page's shared context (iOS), made at once if none. */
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

/** iOS: every touch or key makes and resumes the shared context (so the one the microphone
 * uses runs, even when the listening starts on a voice, outside a gesture). Once per window. */
export function armAudio(w: AudioWindow = globalThis as unknown as AudioWindow, ios = isIOS()): void {
  if (!ios || armedOn === w || !w.addEventListener) return;
  armedOn = w;
  const on = () => wake(sharedContext(w));
  for (const type of ["touchend", "pointerdown", "click", "keydown"]) w.addEventListener(type, on, { capture: true, passive: true });
}

export interface MicContext {
  ctx: AudioContext;
  /** Releases it: closed when it was its own, kept (iOS, shared) else. */
  done: () => void;
}

/** The context of one listening: the shared one on iOS (resumed now: in the click that opens
 * the microphone, that is a gesture), else a new one as before. */
export function micContext(w: AudioWindow, make: () => AudioContext, ios = isIOS()): MicContext | null {
  if (ios) {
    const ctx = sharedContext(w);
    if (ctx) {
      wake(ctx);
      return { ctx, done: () => undefined };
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
