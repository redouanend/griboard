// S12, the microphone of the answer bar. First the browser's speech recognition (Web Speech
// API: Chrome, Edge, Safari; free, `fr-FR`, intermediate results shown while the student
// speaks; sent after MIC_SILENCE_MS of silence when the setting allows it). Else (Firefox, or
// the recognition refused for another reason than the permission), a short recording
// (MediaRecorder, MIC_MAX_MS at most) sent to the API (POST /generation/fil/{id}/transcrire),
// which calls the speech recognition provider. The audio is never kept.
import { timed } from "./freeze";
import { streamOn, withStream } from "../micro/flux";
import { speechStarted } from "../micro/reveil";

export const MIC_SILENCE_MS = 1500;
export const MIC_MAX_MS = 60_000;
export const MIC_DENIED = "Micro refusé : autorise-le dans ton navigateur, ou écris ta réponse.";
export const MIC_FAILED = "Le micro n'a pas marché : écris ta réponse.";

export type MicKind = "speech" | "recorder" | "none";

// the parts of the Web Speech API used here (not in every TypeScript DOM library)
interface RecognitionResult {
  isFinal: boolean;
  0: { transcript: string };
}
interface RecognitionEvent {
  resultIndex: number;
  results: ArrayLike<RecognitionResult>;
}
export interface Recognition {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((e: RecognitionEvent) => void) | null;
  onerror: ((e: { error: string }) => void) | null;
  onend: (() => void) | null;
  start(track?: unknown): void; // S13y: Chrome ≥ 135 takes a MediaStreamTrack
  stop(): void;
  abort(): void;
}
type RecognitionCtor = new () => Recognition;

interface MicWindow {
  AudioContext?: new () => AudioContext;
  SpeechRecognition?: RecognitionCtor;
  webkitSpeechRecognition?: RecognitionCtor;
  MediaRecorder?: unknown;
  navigator?: { mediaDevices?: { getUserMedia?: unknown } };
}

function recognitionOf(w: MicWindow): RecognitionCtor | null {
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

/** What this browser offers. */
export function micKind(w: MicWindow = globalThis as unknown as MicWindow): MicKind {
  if (recognitionOf(w)) return "speech";
  if (streamOn() && w.navigator?.mediaDevices?.getUserMedia) return "speech"; // STT1: a stream, every browser
  if (w.MediaRecorder && w.navigator?.mediaDevices?.getUserMedia) return "recorder";
  return "none";
}

export interface ListenOptions {
  onText: (text: string, provisional?: boolean) => void; // what was heard so far (shown in the bar); Q1: words still provisional
  onDone: (text: string, auto: boolean) => void; // the student stopped (`auto`: silence)
  onError: (message: string) => void;
  /** The fallback: a recording sent to the API, its text back. */
  transcribe: (audio: Blob) => Promise<string>;
  autoSend?: boolean; // sent after the silence (S13d: the recording too)
  silenceMs?: number;
  /** S13x: the silence that ends the speech, from the words so far; SN4: `final`: no result is
   * provisional any more (the recognition heard the end of an utterance). */
  endMs?: (heard: string, final: boolean) => number;
  maxMs?: number;
  level?: number; // S13d: RMS threshold of the recording's own silence detection
  /** S13y: our own microphone track (getUserMedia with echo cancellation): the recognition
   * listens to it rather than opening its own capture, which has no echo cancellation we
   * control (it transcribed the tutor's voice). Ignored by a browser that does not take it. */
  track?: unknown;
  /** S13y: the continuous listening never falls back to a 60 s recording sent to the API (a
   * « network » error left the listening dead for up to a minute): it reports the error. */
  noFallback?: boolean;
}

// S13y: this browser's recognition refused our track once: its own capture from then on
let trackRefused = false;
export const recognitionOnTrack = () => !trackRefused;
export const resetTrackRefused = () => {
  trackRefused = false;
};

/** S13d: the recording (Firefox) stops by itself after `silenceMs` without voice, once a voice
 * was heard (or after twice that if nothing is heard): the same microphone as the continuous
 * listening, triggered by the voice. Returns its cancel. */
export function watchSilence(
  stream: unknown,
  w: MicWindow,
  onSilence: () => void,
  silenceMs = MIC_SILENCE_MS,
  level = 0.02,
): () => void {
  const Ctx = w.AudioContext;
  if (!Ctx) return () => undefined;
  let ctx: AudioContext;
  try {
    ctx = timed("contexte audio de la reconnaissance", () => new Ctx()); // S13ze
    void ctx.resume?.().catch(() => undefined);
  } catch {
    return () => undefined;
  }
  const analyser = ctx.createAnalyser();
  analyser.fftSize = 1024;
  ctx.createMediaStreamSource(stream as MediaStream).connect(analyser);
  const buf = new Float32Array(analyser.fftSize);
  let heard = false;
  let quiet = 0;
  const id = setInterval(() => {
    analyser.getFloatTimeDomainData(buf);
    let sum = 0;
    for (let i = 0; i < buf.length; i++) sum += buf[i] * buf[i];
    const loud = Math.sqrt(sum / buf.length) >= level;
    if (loud) {
      heard = true;
      quiet = 0;
      return;
    }
    quiet += 50;
    if (quiet >= (heard ? silenceMs : 2 * silenceMs)) {
      clearInterval(id);
      onSilence();
    }
  }, 50);
  return () => {
    clearInterval(id);
    void ctx.close().catch(() => undefined);
  };
}

export interface Listening {
  kind: MicKind;
  stop: () => void; // the student clicks the microphone again: what was heard is kept
  cancel: () => void; // the bar closes: nothing is sent
}

const join = (parts: string[]) => parts.join(" ").replace(/\s+/g, " ").trim();

/** Starts listening; `w` is the window (tests give a fake one). */
export function listen(given: ListenOptions, w: MicWindow = globalThis as unknown as MicWindow): Listening {
  // STT1 (R2, I1): the first words heard wake the lesson's voice (reveil.ts)
  const opts: ListenOptions = {
    ...given,
    onText: (text, provisional) => {
      if (text.trim() && text !== "…") speechStarted();
      given.onText(text, provisional);
    },
  };
  // STT1: the lesson's provider in a stream (Soniox, Voxtral Realtime), whatever the browser;
  // the browser's recognition (or the recording) when it fails
  if (streamOn() && w.navigator?.mediaDevices?.getUserMedia) {
    const native = recognitionOf(w);
    const fallback = () =>
      native ? withRecognition(native, opts, w) : w.MediaRecorder ? withRecorder(opts, w) : null;
    return withStream({ ...opts, fallback }, { failed: MIC_FAILED, denied: MIC_DENIED }, w as never);
  }
  const kind = micKind(w);
  if (kind === "speech") return withRecognition(recognitionOf(w)!, opts, w);
  if (kind === "recorder") return withRecorder(opts, w);
  opts.onError(MIC_FAILED);
  return { kind, stop: () => undefined, cancel: () => undefined };
}

function withRecognition(Ctor: RecognitionCtor, opts: ListenOptions, w: MicWindow): Listening {
  const rec = new Ctor();
  rec.lang = "fr-FR";
  rec.continuous = true;
  rec.interimResults = true;
  const finals: string[] = [];
  let interim = "";
  let done = false;
  let auto = false;
  let fallback: Listening | null = null;
  const own = opts.track && !trackRefused ? opts.track : null;
  let got = false; // a result came
  let silence: ReturnType<typeof setTimeout> | undefined;
  const longest = setTimeout(() => rec.stop(), opts.maxMs ?? MIC_MAX_MS);
  const finish = (send: boolean) => {
    if (done) return;
    done = true;
    clearTimeout(silence);
    clearTimeout(longest);
    if (send) opts.onDone(join([...finals, interim]), auto);
  };
  rec.onresult = (e) => {
    if (done) return; // S13y: a result after the end is for nobody
    got = true;
    interim = "";
    for (let i = e.resultIndex; i < e.results.length; i++) {
      const r = e.results[i];
      if (r.isFinal) finals.push(r[0].transcript);
      else interim += r[0].transcript;
    }
    opts.onText(join([...finals, interim]), !!interim.trim());
    clearTimeout(silence);
    if (opts.autoSend !== false)
      silence = setTimeout(() => {
        auto = true;
        rec.stop();
      }, opts.endMs?.(join([...finals, interim]), !interim.trim() && finals.length > 0) ?? opts.silenceMs ?? MIC_SILENCE_MS);
  };
  rec.onerror = (e) => {
    if (e.error === "no-speech" || e.error === "aborted") return; // onend follows
    finish(false);
    if (e.error === "not-allowed" || e.error === "service-not-allowed") return opts.onError(MIC_DENIED);
    if (own && !got) trackRefused = true; // not with our track: the next one opens its own capture
    if (opts.noFallback) return opts.onError(MIC_FAILED);
    // the browser's recognition failed (network, language): the recording, if any
    if (micKind({ ...w, SpeechRecognition: undefined, webkitSpeechRecognition: undefined }) === "recorder") {
      opts.onText("");
      fallback = withRecorder(opts, w);
    } else opts.onError(MIC_FAILED);
  };
  rec.onend = () => finish(true);
  const failed = () => {
    finish(false);
    opts.onError(MIC_FAILED);
  };
  try {
    if (own) rec.start(own);
    else rec.start();
  } catch {
    if (!own) failed();
    else {
      trackRefused = true;
      try {
        rec.start();
      } catch {
        failed();
      }
    }
  }
  return {
    kind: "speech",
    stop: () => (fallback ? fallback.stop() : rec.stop()),
    cancel: () => {
      finish(false);
      fallback?.cancel();
      rec.abort();
    },
  };
}

interface Recorder {
  state: string;
  mimeType: string;
  ondataavailable: ((e: { data: Blob }) => void) | null;
  onstop: (() => void) | null;
  start(): void;
  stop(): void;
}
interface Track {
  stop(): void;
}
interface Stream {
  getTracks(): Track[];
}

function withRecorder(opts: ListenOptions, w: MicWindow): Listening {
  let rec: Recorder | null = null;
  let stream: Stream | null = null;
  let cancelled = false;
  let longest: ReturnType<typeof setTimeout> | undefined;
  let noSilence = () => undefined as void;
  let bySilence = false;
  const release = () => {
    clearTimeout(longest);
    noSilence();
    stream?.getTracks().forEach((t) => t.stop());
  };
  const getUserMedia = w.navigator!.mediaDevices!.getUserMedia as (c: { audio: boolean }) => Promise<Stream>;
  void getUserMedia
    .call(w.navigator!.mediaDevices, { audio: true })
    .then((s) => {
      stream = s;
      if (cancelled) return release();
      const Ctor = w.MediaRecorder as new (s: Stream) => Recorder;
      rec = new Ctor(s);
      const chunks: Blob[] = [];
      rec.ondataavailable = (e) => chunks.push(e.data);
      rec.onstop = () => {
        release();
        if (cancelled) return;
        const audio = new Blob(chunks, { type: (rec?.mimeType || "audio/webm").split(";")[0] });
        if (!audio.size) return opts.onDone("", bySilence);
        opts.onText("…");
        opts.transcribe(audio).then(
          (text) => opts.onDone(text.trim(), bySilence),
          () => opts.onError(MIC_FAILED),
        );
      };
      rec.start();
      if (opts.autoSend !== false)
        noSilence = watchSilence(s, w, () => {
          bySilence = true;
          if (rec?.state === "recording") rec.stop();
        }, opts.silenceMs ?? MIC_SILENCE_MS, opts.level);
      longest = setTimeout(() => rec?.state === "recording" && rec.stop(), opts.maxMs ?? MIC_MAX_MS);
    })
    .catch((err: { name?: string }) => {
      release();
      opts.onError(err?.name === "NotAllowedError" || err?.name === "SecurityError" ? MIC_DENIED : MIC_FAILED);
    });
  return {
    kind: "recorder",
    stop: () => {
      if (rec?.state === "recording") rec.stop();
    },
    cancel: () => {
      cancelled = true;
      if (rec?.state === "recording") rec.stop();
      release();
    },
  };
}
