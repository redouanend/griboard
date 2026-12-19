// S12, the microphone of the answer bar. First the browser's speech recognition (Web Speech
// API: Chrome, Edge, Safari; free, `fr-FR`, intermediate results shown while the student
// speaks; sent after MIC_SILENCE_MS of silence when the setting allows it). Else (Firefox, or
// the recognition refused for another reason than the permission), a short recording
// (MediaRecorder, MIC_MAX_MS at most) sent to the API (POST /generation/fil/{id}/transcrire),
// which calls the speech recognition provider. The audio is never kept.
import { speechEnd } from "./endpoint";
import { timed } from "./freeze";
import { SPEECH_END_LONG_MS, VOICE_LEVEL } from "./interrupt";
import { matchOrder, ORDER_OPEN_MS, orderOpen } from "./orders";
import { streamOn, withStream } from "../micro/flux";
import { speechStarted } from "../micro/reveil";
import { blobType, micContext, recorderType } from "../micro/audio";
import { isIOS, type NavLike } from "../micro/ios";
import { micTrace, type MicWay } from "../micro/trace";

export const MIC_SILENCE_MS = 1500;
export const MIC_MAX_MS = 60_000;
export const MIC_DENIED = "Micro refusé : autorise-le dans ton navigateur, ou écris ta réponse.";
export const MIC_FAILED = "Le micro n'a pas marché : écris ta réponse.";
/** MIC1: no way to listen on this browser (never a « Je t'écoute… » with nothing after). */
export const MIC_UNAVAILABLE = "Le micro ne marche pas ici : écris ta question.";
/** MIC1 (iPhone): the recording came back empty. */
export const MIC_NOTHING = "Je n'ai rien entendu : réessaie, ou écris ta question.";

export type MicKind = "speech" | "recorder" | "none";

// STT2 (DECISIONS 12/12 7 h 20): Chrome's own recognition gives its final text 1.4 to 2.8 s after
// the end of the speech. Our voice detection on the microphone track hears the silence: after
// EARLY_SILENCE_MS of it, the provisional words are taken as the final text (the recognition is
// stopped, which asks it for its final result at once); a final result that comes within
// EARLY_GRACE_MS replaces them, a later one is ignored. The `endMs` rule is kept (`speechEnd`,
// measured on the same silence): a sentence clearly over (a whole question, an answer, a
// number) or already final for the recognition: 0.6 s; nothing says either way
// (« la hauteur monte »: a pause in the middle of a sentence is often longer than 0.6 s): 1 s; a
// sentence that visibly goes on (« … et »): its own wait. A direct order (R19) always goes on
// the stable text (the final result, asked for at once).
export const EARLY_SILENCE_MS = 600;
export const EARLY_NEUTRAL_MS = 1000;
export const EARLY_GRACE_MS = 200;
/** The recognition's words come after the voice (≈ 0.3 s in Chrome): a change of the words means
 * a voice until this long before it. The silence counts from the later of the last loud reading
 * and that (a soft voice under our threshold still changes the words). */
export const WORDS_LAG_MS = 150;
const LEVEL_TICK_MS = 50;
/** How the text sent was decided: `definitif` the recognition's end (or a click), `anticipe`
 * the provisional words taken on our silence, `remplace` the final result in the grace. */
export type DoneHow = "definitif" | "anticipe" | "remplace";

// a direct order cut by the recognition (« retourne à l'étape », « passe à l'étape »): with
// one of these words it is an order, so it waits for the stable text too
const ORDER_TAILS = ["2", "suivante", "precedente", "tableau"];
/** R19: words that are, or are about to be, a direct order. R33: an order to move in the
 * lesson not finished yet (« retourne à ») too: never sent on the provisional words. */
export function orderLike(text: string): boolean {
  if (!text.trim()) return false;
  return !!matchOrder(text) || orderOpen(text) || ORDER_TAILS.some((tail) => !!matchOrder(`${text} ${tail}`));
}

/** STT2: the silence (ms, heard by our detection) after which these words are the final text.
 * `stable`: the recognition made them final already; `waitOpen`: the wait of a sentence that
 * visibly goes on (the lesson's `endMs`). R33: an order not finished: ORDER_OPEN_MS at least. */
export function earlyWait(text: string, stable: boolean, waitOpen: number): number {
  if (orderOpen(text)) return Math.max(waitOpen, ORDER_OPEN_MS);
  const why = speechEnd(text.trim(), { final: true }).why;
  if (why === "ouverte") return Math.max(waitOpen, EARLY_SILENCE_MS);
  return why === "finie" || stable ? EARLY_SILENCE_MS : EARLY_NEUTRAL_MS;
}

/** STT2: the provisional words can be taken as final now (`quietMs` of silence heard after a
 * voice); « order »: a direct order, its final result is asked for; else null. */
export function earlyEnd(text: string, quietMs: number, waitOpen: number, stable = false): "take" | "order" | null {
  const raw = text.trim();
  if (!raw || quietMs < earlyWait(raw, stable, waitOpen)) return null;
  return orderLike(raw) ? "order" : "take";
}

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
  MediaStream?: new (tracks: unknown[]) => MediaStream;
  SpeechRecognition?: RecognitionCtor;
  webkitSpeechRecognition?: RecognitionCtor;
  MediaRecorder?: unknown;
  navigator?: { mediaDevices?: { getUserMedia?: unknown } } & NavLike;
}

/** MIC1: an iPhone or an iPad (every browser there is WebKit). */
const onIOS = (w: MicWindow) => isIOS(w.navigator);

/** The browser's recognition; MIC1: never on iOS (it needs Siri's dictation and fights with our
 * capture for the microphone: « J'écoute », then nothing): the recording goes to the API. */
function recognitionOf(w: MicWindow): RecognitionCtor | null {
  if (onIOS(w)) return null;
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
  onDone: (text: string, auto: boolean, how?: DoneHow) => void; // the student stopped (`auto`: silence); STT2: `how`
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
  let done: () => void;
  try {
    // S13ze; MIC1: on iOS the page's shared context (resumed at the student's gestures)
    const got = micContext(w as never, () => timed("contexte audio de la reconnaissance", () => new Ctx()), onIOS(w));
    if (!got) return () => undefined;
    ({ ctx, done } = got);
  } catch {
    return () => undefined;
  }
  micTrace("contexte", { contexte: ctx.state });
  const analyser = ctx.createAnalyser();
  analyser.fftSize = 1024;
  ctx.createMediaStreamSource(stream as MediaStream).connect(analyser);
  const buf = new Float32Array(analyser.fftSize);
  let heard = false;
  let quiet = 0;
  let wasSuspended = false;
  const id = setInterval(() => {
    // MIC1: a suspended context reads zeros: no silence is counted (the student's click, or the
    // longest recording, ends it), never a recording cut on a silence that was not heard
    if (ctx.state === "suspended") {
      if (!wasSuspended) micTrace("contexte", { contexte: "suspended" });
      wasSuspended = true;
      ctx.resume?.()?.catch?.(() => undefined);
      return;
    }
    analyser.getFloatTimeDomainData(buf);
    let sum = 0;
    for (let i = 0; i < buf.length; i++) sum += buf[i] * buf[i];
    const loud = Math.sqrt(sum / buf.length) >= level;
    if (loud) {
      if (!heard) micTrace("voix");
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
    done();
  };
}

/** STT2: our own voice detection on the microphone track, for the browser's recognition: one
 * reading every LEVEL_TICK_MS (loud or not). Returns its cancel (nothing when it cannot run). */
export function watchLevel(track: unknown, w: MicWindow, onTick: (loud: boolean) => void, level = VOICE_LEVEL): () => void {
  const Ctx = w.AudioContext;
  const Stream = w.MediaStream;
  if (!Ctx || !Stream || !track) return () => undefined;
  let ctx: AudioContext;
  let id: ReturnType<typeof setInterval>;
  try {
    ctx = timed("contexte audio de la fin de parole", () => new Ctx());
    void ctx.resume?.().catch(() => undefined);
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 1024;
    ctx.createMediaStreamSource(new Stream([track])).connect(analyser);
    const buf = new Float32Array(analyser.fftSize);
    id = setInterval(() => {
      analyser.getFloatTimeDomainData(buf);
      let sum = 0;
      for (let i = 0; i < buf.length; i++) sum += buf[i] * buf[i];
      onTick(Math.sqrt(sum / buf.length) >= level);
    }, LEVEL_TICK_MS);
  } catch {
    return () => undefined;
  }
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
    micTrace("voie", { voie: "flux" });
    const native = recognitionOf(w);
    const fallback = () =>
      native ? withRecognition(native, opts, w) : w.MediaRecorder ? withRecorder(opts, w) : null;
    return withStream({ ...opts, fallback }, { failed: MIC_FAILED, denied: MIC_DENIED }, w as never);
  }
  const kind = micKind(w);
  micTrace("voie", { voie: ({ speech: "reconnaissance", recorder: "enregistrement", none: "aucune" } as Record<MicKind, MicWay>)[kind] });
  if (kind === "speech") return withRecognition(recognitionOf(w)!, opts, w);
  if (kind === "recorder") return withRecorder(opts, w);
  opts.onError(onIOS(w) ? MIC_UNAVAILABLE : MIC_FAILED);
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
  // STT2: the end heard by our voice detection
  let taken: string | null = null; // the provisional words taken as final
  let wantStable = false; // a direct order: the final result is awaited (rec.stop())
  let grace: ReturnType<typeof setTimeout> | undefined;
  let voiced = false;
  let quietMs = 0;
  let wordsAt = 0; // when the words heard last changed
  let lastWords = "";
  const longest = setTimeout(() => rec.stop(), opts.maxMs ?? MIC_MAX_MS);
  let stopLevel: () => void = () => undefined;
  const finish = (send: boolean) => {
    if (done) return;
    done = true;
    clearTimeout(silence);
    clearTimeout(longest);
    clearTimeout(grace);
    stopLevel();
    if (!send) return;
    const text = join([...finals, interim]);
    opts.onDone(text, auto, taken === null ? "definitif" : text === taken ? "anticipe" : "remplace");
  };
  if (opts.autoSend !== false && opts.track)
    stopLevel = watchLevel(opts.track, w, (loud) => {
      if (done || taken !== null || wantStable) return;
      if (loud) {
        voiced = true;
        quietMs = 0;
        return;
      }
      quietMs += LEVEL_TICK_MS;
      const text = join([...finals, interim]);
      if (!voiced || !text) return;
      const since = Math.min(quietMs, Date.now() - wordsAt + WORDS_LAG_MS);
      const ends = earlyEnd(text, since, opts.endMs?.(text, false) ?? SPEECH_END_LONG_MS, !interim.trim());
      if (!ends) return;
      auto = true;
      clearTimeout(silence);
      if (ends === "order" && interim.trim()) {
        wantStable = true; // R19: the final result, asked for now
        return rec.stop();
      }
      taken = text;
      if (!interim.trim()) {
        finish(true); // already final: nothing to wait for
        return rec.stop();
      }
      rec.stop();
      grace = setTimeout(() => {
        finish(true);
        rec.abort();
      }, EARLY_GRACE_MS);
    }, opts.level ?? VOICE_LEVEL);
  rec.onresult = (e) => {
    if (done) return; // S13y: a result after the end is for nobody (STT2: a late final, ignored)
    got = true;
    interim = "";
    for (let i = e.resultIndex; i < e.results.length; i++) {
      const r = e.results[i];
      if (r.isFinal) finals.push(r[0].transcript);
      else interim += r[0].transcript;
    }
    const heard = join([...finals, interim]);
    if (heard !== lastWords) {
      lastWords = heard;
      wordsAt = Date.now();
    }
    opts.onText(heard, !!interim.trim());
    if (taken !== null || wantStable) {
      // STT2: the final result within the grace replaces the provisional words
      if (!interim.trim()) finish(true);
      return;
    }
    clearTimeout(silence);
    if (opts.autoSend !== false)
      silence = setTimeout(() => {
        auto = true;
        if (orderLike(heard)) wantStable = true; // R33: its final result, once (no second stop)
        rec.stop();
      }, Math.max(opts.endMs?.(heard, !interim.trim() && finals.length > 0) ?? opts.silenceMs ?? MIC_SILENCE_MS, orderOpen(heard) ? ORDER_OPEN_MS : 0)); // R33
  };
  rec.onerror = (e) => {
    micTrace("erreur", { voie: "reconnaissance", erreur: e.error });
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
  rec.onend = () => {
    if (!done) micTrace("fin", { voie: "reconnaissance", erreur: got ? undefined : "sans_resultat" });
    finish(true);
  };
  const failed = () => {
    finish(false);
    opts.onError(MIC_FAILED);
  };
  micTrace("debut", { voie: "reconnaissance" });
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
  onerror?: ((e: { error?: { name?: string } }) => void) | null;
  start(): void;
  stop(): void;
}
interface Track {
  stop(): void;
  readyState?: string;
}
interface Stream {
  getTracks(): Track[];
}
type RecorderCtor = (new (s: Stream, o?: { mimeType?: string }) => Recorder) & { isTypeSupported?: (t: string) => boolean };

function withRecorder(opts: ListenOptions, w: MicWindow): Listening {
  let rec: Recorder | null = null;
  let stream: Stream | null = null;
  let borrowed = false; // MIC1: the voice watch's track (iOS): never stopped here
  let cancelled = false;
  let longest: ReturnType<typeof setTimeout> | undefined;
  let noSilence = () => undefined as void;
  let bySilence = false;
  const ios = onIOS(w);
  const t0 = Date.now();
  const since = () => Date.now() - t0;
  const release = () => {
    clearTimeout(longest);
    noSilence();
    if (!borrowed) stream?.getTracks().forEach((t) => t.stop());
  };
  const failed = (err: { name?: string } | undefined) => {
    release();
    const denied = err?.name === "NotAllowedError" || err?.name === "SecurityError";
    micTrace(denied ? "refuse" : "erreur", { voie: "enregistrement", erreur: err?.name ?? "inconnue", ms: since() });
    opts.onError(denied ? MIC_DENIED : MIC_FAILED);
  };
  const begin = (s: Stream) => {
    stream = s;
    if (cancelled) return release();
    const Ctor = w.MediaRecorder as RecorderCtor;
    const asked = recorderType(Ctor); // MIC1: `audio/mp4` on iPhone, else the default
    rec = asked ? new Ctor(s, { mimeType: asked }) : new Ctor(s);
    const chunks: Blob[] = [];
    rec.ondataavailable = (e) => {
      if (e.data && e.data.size !== 0) chunks.push(e.data);
    };
    rec.onerror = (e) => {
      micTrace("erreur", { voie: "enregistrement", erreur: e?.error?.name ?? "recorder", ms: since() });
      if (rec?.state === "recording") rec.stop();
    };
    rec.onstop = () => {
      release();
      if (cancelled) return;
      const type = blobType(rec?.mimeType, chunks[0]?.type, asked);
      const audio = new Blob(chunks, { type });
      micTrace("arret", { voie: "enregistrement", format: type, ms: since() });
      if (!audio.size) {
        micTrace("vide", { voie: "enregistrement", erreur: "sans_audio" });
        return ios ? opts.onError(MIC_NOTHING) : opts.onDone("", bySilence);
      }
      opts.onText("…");
      micTrace("envoye", { voie: "enregistrement", format: type });
      opts.transcribe(audio).then(
        (text) => {
          micTrace(text.trim() ? "texte" : "vide", { voie: "enregistrement", ms: since() });
          // MIC1: on iPhone an empty text is said (never « Je t'écoute… » with nothing after)
          if (!text.trim() && ios) return opts.onError(MIC_NOTHING);
          opts.onDone(text.trim(), bySilence);
        },
        () => {
          micTrace("erreur", { voie: "enregistrement", erreur: "transcription" });
          opts.onError(MIC_FAILED);
        },
      );
    };
    rec.start();
    micTrace("enregistre", { voie: "enregistrement", format: rec.mimeType || asked || "", ms: since() });
    if (opts.autoSend !== false)
      noSilence = watchSilence(s, w, () => {
        bySilence = true;
        if (rec?.state === "recording") rec.stop();
      }, opts.silenceMs ?? MIC_SILENCE_MS, opts.level);
    longest = setTimeout(() => rec?.state === "recording" && rec.stop(), opts.maxMs ?? MIC_MAX_MS);
  };
  // MIC1: on iOS a second capture mutes the first one (the voice watch, then reopened, which
  // cut this one): the recording uses the voice watch's live track when there is one
  const track = opts.track as Track | undefined;
  if (ios && track && track.readyState === "live" && w.MediaStream) {
    borrowed = true;
    try {
      begin(new w.MediaStream([track]) as unknown as Stream);
    } catch (err) {
      failed(err as { name?: string });
    }
  } else {
    const getUserMedia = w.navigator!.mediaDevices!.getUserMedia as (c: { audio: boolean }) => Promise<Stream>;
    micTrace("demande", { voie: "enregistrement" });
    void getUserMedia
      .call(w.navigator!.mediaDevices, { audio: true })
      .then((s) => {
        micTrace("autorise", { voie: "enregistrement", ms: since() });
        begin(s);
      })
      .catch((err: { name?: string }) => failed(err));
  }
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
