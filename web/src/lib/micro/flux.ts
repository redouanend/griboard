// STT1: speech recognition in a stream (Soniox, Voxtral Realtime), on every browser.
//
// The lesson registers a source (`useStreamMicro`): the API says which provider (or
// « navigateur »: nothing changes) and gives a temporary token. `listen()` (speech.ts) then
// uses `withStream`: our own voice detection on the microphone track; **nothing is sent in the
// silence**: the stream opens when a voice is heard (with the last 0.4 s kept, so the first
// syllable is not lost) and closes once the text is final. The end of the speech is the
// provider's (endpoint) when it gives one, else our detection (the same waits as before,
// `endMs`); the provisional words are shown as with the browser's recognition. Each utterance
// is reported to the API (seconds sent: the cost of /cout and /admin; end of speech → final
// text). A stream that fails falls back to the browser's recognition (or the recording).
import { useEffect } from "react";

import { protocolOf, type Protocol, type Ticket } from "./fournisseurs";
import { RATE, Resampler, rms, toPcm16 } from "./pcm";
import { apiWake, setWake, speechStarted } from "./reveil";
import { armAudio, micContext, openMicSession } from "./audio";
import { isIOS } from "./ios";
import { apiMicTrace, micTrace, setMicTraceSink } from "./trace";

export interface StreamReport {
  fournisseur: string;
  secondes: number;
  final_ms: number | null;
  premier_ms: number | null;
  par_fournisseur: boolean;
  secours: boolean;
}

export interface StreamSource {
  ticket: () => Promise<Ticket | null>; // null: the browser's recognition
  report: (r: StreamReport) => void;
}

let source: StreamSource | null = null;
let provider: string | null = null; // known once a ticket came
let failures = 0;
export const STREAM_FAILURES_MAX = 2; // then the browser's recognition for this lesson

/** The source of the lesson (null: none). */
export function setStreamSource(s: StreamSource | null, known: string | null = null) {
  source = s;
  provider = known;
  failures = 0;
}

/** A stream provider is on for this lesson (and has not failed too often). */
export const streamOn = () => !!source && !!provider && provider !== "navigateur" && failures < STREAM_FAILURES_MAX;
export const streamProvider = () => provider;

/** The source of a lesson from the API: the ticket cached until shortly before it expires. */
export function apiSource(sessionId: string, fetcher: typeof fetch = (...a) => fetch(...a)): StreamSource {
  let cached: { until: number; ticket: Promise<Ticket | null> } | null = null;
  const base = `/api/generation/fil/${sessionId}/flux`;
  return {
    ticket: () => {
      const asked = Date.now();
      if (cached && asked < cached.until) return cached.ticket;
      const ticket = fetcher(`${base}/jeton`, { method: "POST" })
        .then((r) => (r.ok ? r.json() : null))
        .then((t: { fournisseur?: string; url?: string; expire_s?: number } | null) => {
          if (t?.fournisseur) provider = t.fournisseur;
          return t && t.url ? (t as Ticket) : null;
        });
      const mine = { until: asked + 45_000, ticket }; // tokens live 60 s
      cached = mine;
      ticket.then(
        (t) => {
          if (cached !== mine) return;
          if (!t) cached = null;
          else mine.until = asked + 1000 * Math.max(5, (t.expire_s ?? 60) - 15);
        },
        () => {
          if (cached === mine) cached = null;
        },
      );
      return ticket;
    },
    report: (r) => void fetcher(`${base}/fin`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(r) }).catch(() => undefined),
  };
}

/** The lesson's hook: asks the API once which recognition to use. */
export function useStreamMicro(sessionId: string | null | undefined) {
  useEffect(() => {
    if (!sessionId) return;
    setWake(apiWake(sessionId)); // R2 (I1): the voice woken when the student starts speaking
    setMicTraceSink(apiMicTrace(sessionId)); // MIC1: the microphone's stages, to the API
    armAudio(); // MIC1 (iOS): the touches of the lesson make the microphone's audio context run
    const s = apiSource(sessionId);
    let live = true;
    s.ticket().then(
      (t) => live && setStreamSource(t ? s : null, t ? t.fournisseur : "navigateur"),
      () => undefined,
    );
    return () => {
      live = false;
      setStreamSource(null);
      setWake(null);
      setMicTraceSink(null);
    };
  }, [sessionId]);
}

// --- one utterance -----------------------------------------------------------------------

export const PREROLL_MS = 400; // kept before the voice: the first syllable
export const IDLE_MS = 8000; // nothing said (as the browser's « no-speech »)
export const FINAL_WAIT_MS = 900; // the final text after we asked for it
export const OPEN_LIMIT_MS = 1500; // an endpoint while the sentence visibly goes on: wait more
const FRAME = 2048;

export interface StreamOptions {
  onText: (text: string, provisional?: boolean) => void;
  onDone: (text: string, auto: boolean) => void;
  onError: (message: string) => void;
  /** No stream: the browser's recognition or the recording (speech.ts). */
  fallback: () => { stop: () => void; cancel: () => void } | null;
  autoSend?: boolean;
  silenceMs?: number;
  endMs?: (heard: string, final: boolean) => number;
  maxMs?: number;
  level?: number;
  track?: unknown;
  noFallback?: boolean;
}

interface StreamWindow {
  AudioContext?: new () => AudioContext;
  WebSocket?: new (url: string, protocols?: string[]) => WebSocket;
  MediaStream?: new (tracks: unknown[]) => MediaStream;
  navigator?: { mediaDevices?: { getUserMedia?: (c: MediaStreamConstraints) => Promise<MediaStream> } };
}

export interface StreamListening {
  kind: "speech";
  stop: () => void;
  cancel: () => void;
}

type Phase = "idle" | "connecting" | "streaming" | "ending" | "done";

export function withStream(opts: StreamOptions, messages: { failed: string; denied: string }, w: StreamWindow = globalThis as unknown as StreamWindow): StreamListening {
  const src = source!;
  const ticketP = src.ticket(); // asked at once: ready when the voice comes
  let phase: Phase = "idle";
  let ws: WebSocket | null = null;
  let proto: Protocol | null = null;
  let ticket: Ticket | null = null;
  let ctx: AudioContext | null = null;
  let ctxDone: () => void = () => undefined;
  let stream: MediaStream | null = null;
  let ownStream = false;
  let node: ScriptProcessorNode | null = null;
  let resampler: Resampler | null = null;
  const preroll: Int16Array[] = [];
  let prerollSamples = 0;
  const queue: Int16Array[] = [];
  let sent = 0; // samples sent
  let text = "";
  let provisional = false;
  let voiceAt = 0;
  let lastLoud = 0;
  let firstWords: number | null = null;
  let byProvider = false;
  let auto = true;
  let fellBack: { stop: () => void; cancel: () => void } | null = null;
  let finalTimer: ReturnType<typeof setTimeout> | undefined;
  const started = performance.now();
  const longest = setTimeout(() => endNow(false), opts.maxMs ?? 60_000);
  const level = opts.level ?? 0.02;
  const idleMs = opts.noFallback ? (opts.maxMs ?? 60_000) : IDLE_MS;

  let closeSession: () => void = () => undefined;
  const release = () => {
    clearTimeout(longest);
    clearTimeout(finalTimer);
    if (node) node.onaudioprocess = null;
    node?.disconnect();
    if (ownStream) stream?.getTracks().forEach((t) => t.stop());
    ctxDone();
    ctx = null;
    closeSession(); // MIC2 (iOS): after the tracks, back to « playback »
  };
  const closeSocket = () => {
    if (!ws) return;
    try {
      if (ws.readyState === 1) for (const m of proto?.close() ?? []) ws.send(m);
    } catch {
      /* closing anyway */
    }
    const s = ws;
    ws = null;
    setTimeout(() => s.close(), 50);
  };
  const report = (secours: boolean) => {
    if (!ticket || (!sent && !secours)) return;
    src.report({
      fournisseur: ticket.fournisseur,
      secondes: Math.round((sent / RATE) * 100) / 100,
      final_ms: secours || !lastLoud ? null : Math.max(0, Math.round(performance.now() - lastLoud)),
      premier_ms: firstWords === null ? null : Math.round(firstWords - voiceAt),
      par_fournisseur: byProvider,
      secours,
    });
  };
  const finish = (send: boolean) => {
    if (phase === "done") return;
    phase = "done";
    if (sent) failures = 0; // a stream that worked
    report(false);
    release();
    closeSocket();
    if (send) opts.onDone(text, auto);
  };
  const fail = () => {
    if (phase === "done") return;
    const hadText = !!text.trim();
    failures += 1;
    report(true);
    phase = "done";
    release();
    closeSocket();
    if (hadText) return opts.onDone(text, auto); // what was heard is kept
    if (opts.noFallback) return opts.onError(messages.failed);
    fellBack = opts.fallback();
    if (!fellBack) opts.onError(messages.failed);
  };
  /** The end: decided by us (silence, the student's click) or by the provider. */
  function endNow(provider: boolean) {
    if (phase === "done" || phase === "ending") return;
    if (phase === "idle") return finish(true); // nothing was said
    byProvider = provider;
    if (provider && ticket?.fournisseur === "soniox") return finish(true); // `<end>`: final
    phase = "ending";
    try {
      if (ws?.readyState === 1) for (const m of proto!.finalize()) ws.send(m);
    } catch {
      return finish(true);
    }
    finalTimer = setTimeout(() => finish(true), FINAL_WAIT_MS);
  }

  const open = () => {
    phase = "connecting";
    voiceAt = performance.now();
    speechStarted(); // the voice detected: the tutor's voice is woken now
    ticketP.then(
      (t) => {
        if (phase === "done") return;
        const Ws = w.WebSocket;
        proto = t ? protocolOf(t) : null;
        if (!t || !proto || !Ws) {
          micTrace("erreur", { voie: "flux", erreur: !t ? "sans_jeton" : "sans_socket" });
          return fail();
        }
        ticket = t;
        let socket: WebSocket;
        try {
          socket = new Ws(t.url, t.protocoles);
        } catch {
          return fail();
        }
        ws = socket;
        socket.binaryType = "arraybuffer";
        socket.onopen = () => {
          if (phase === "done") return;
          socket.send(proto!.start(t));
          for (const pcm of queue.splice(0)) {
            socket.send(proto!.audio(pcm));
            sent += pcm.length;
          }
          if (phase === "connecting") phase = "streaming";
          else if (phase === "ending") for (const m of proto!.finalize()) socket.send(m);
        };
        socket.onmessage = (e) => {
          if (phase === "done" || typeof e.data !== "string") return;
          const heard = proto!.read(e.data);
          if (!heard) return;
          if (heard.error) return fail();
          if (heard.text !== text || heard.provisional !== provisional) {
            text = heard.text;
            provisional = heard.provisional;
            if (text && firstWords === null) firstWords = performance.now();
            if (text) opts.onText(text, provisional);
          }
          if (phase === "ending" && heard.final) return finish(true);
          if (heard.end && opts.autoSend !== false) {
            // an endpoint while the sentence visibly goes on (« … et ») : our detection waits
            const wait = opts.endMs?.(text, true);
            if (wait === undefined || wait <= OPEN_LIMIT_MS) endNow(true);
          }
        };
        socket.onerror = () => {
          micTrace("erreur", { voie: "flux", erreur: "socket" });
          fail();
        };
        socket.onclose = () => {
          if (phase === "ending") finish(true);
          else if (phase !== "done") fail();
        };
      },
      () => fail(),
    );
  };

  const onFrame = (input: Float32Array) => {
    if (phase === "done" || !resampler) return;
    const now = performance.now();
    const pcm = toPcm16(resampler.push(input));
    const loud = rms(input) >= level;
    if (loud) lastLoud = now;
    if (phase === "idle") {
      preroll.push(pcm);
      prerollSamples += pcm.length;
      while (preroll.length > 1 && prerollSamples - preroll[0].length >= (RATE * PREROLL_MS) / 1000) prerollSamples -= preroll.shift()!.length;
      if (loud) {
        queue.push(...preroll.splice(0));
        prerollSamples = 0;
        open();
      } else if (now - started >= idleMs) finish(true);
      return;
    }
    if (phase === "ending") {
      // the end is decided: nothing more is sent (after `input_audio.end` it would be an error)
      if (!(ws && ws.readyState === 1)) queue.push(pcm);
      return;
    }
    if (phase === "connecting") queue.push(pcm);
    else if (ws?.readyState === 1) {
      ws.send(proto!.audio(pcm));
      sent += pcm.length;
    }
    if (opts.autoSend === false) return;
    const wait = opts.endMs?.(text, !!text && !provisional) ?? opts.silenceMs ?? 1500;
    if (!loud && now - lastLoud >= wait) endNow(false);
  };

  // the microphone: our own track (echo cancellation) or a capture of its own
  const begin = (s: MediaStream) => {
    if (phase === "done") {
      if (ownStream) s.getTracks().forEach((t) => t.stop());
      return;
    }
    stream = s;
    const Ctx = w.AudioContext;
    if (!Ctx) return fail();
    try {
      // MIC1: on iOS the page's shared context (resumed at the student's gestures)
      const got = micContext(w as never, () => new Ctx(), isIOS(w.navigator as never));
      if (!got) return fail();
      ctx = got.ctx;
      ctxDone = got.done;
      micTrace("contexte", { voie: "flux", contexte: ctx.state });
      resampler = new Resampler(ctx.sampleRate);
      const input = ctx.createMediaStreamSource(s);
      node = ctx.createScriptProcessor(FRAME, 1, 1);
      node.onaudioprocess = (e) => onFrame(e.inputBuffer.getChannelData(0));
      input.connect(node);
      node.connect(ctx.destination); // silent (the output buffer stays empty): needed to run
    } catch {
      fail();
    }
  };
  const track = opts.track as MediaStreamTrack | undefined;
  if (track && w.MediaStream) begin(new w.MediaStream([track]));
  else {
    const gum = w.navigator?.mediaDevices?.getUserMedia;
    if (!gum) fail();
    else {
      ownStream = true;
      closeSession = openMicSession(w as never, isIOS(w.navigator as never), w.navigator as never); // MIC2: in the touch
      gum
        .call(w.navigator!.mediaDevices, { audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } })
        .then(begin, (err: { name?: string }) => {
          micTrace("refuse", { voie: "flux", erreur: err?.name ?? "inconnue" });
          phase = "done";
          release();
          opts.onError(err?.name === "NotAllowedError" || err?.name === "SecurityError" ? messages.denied : messages.failed);
        });
    }
  }

  return {
    kind: "speech",
    stop: () => {
      if (fellBack) return fellBack.stop();
      auto = false;
      endNow(false);
    },
    cancel: () => {
      fellBack?.cancel();
      if (phase === "done") return;
      phase = "done";
      if (ticket && sent) report(false);
      release();
      closeSocket();
    },
  };
}
