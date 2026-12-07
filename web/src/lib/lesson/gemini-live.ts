// S13t: Gribou answers live through Gemini Live (`/live/ws` of the API, never Google directly).
// One exchange is opened only while the student speaks: the microphone is sent as PCM 16 bits
// 16 kHz, Gribou's voice comes back as PCM 16 bits 24 kHz and is played as it arrives. The
// delay « fin de parole → 1er son » and the cost of each exchange are measured.
// S13u: Gemini Live is dropped from the lesson; its tones only serve /dev/live (LIVE_ENABLED)
export type GribouTone = "copain" | "premier" | "prof";
export const GRIBOU_TONES: { id: GribouTone; label: string }[] = [
  { id: "copain", label: "Copain" },
  { id: "premier", label: "Premier de la classe" },
  { id: "prof", label: "Prof" },
];

export const IN_RATE = 16_000;
export const OUT_RATE = 24_000;
// $ per minute of audio, gemini-4-live (official Google page read on 06/12/2026)
export const PRICE_IN_MIN = 0.005;
export const PRICE_OUT_MIN = 0.018;

export interface BoardItem { id?: string; texte: string }

export interface LiveContext {
  ton: GribouTone;
  sujet: string;
  tuteur: string;
  tableau: BoardItem[];
}

export interface LiveDone {
  audio_entree_s: number;
  audio_sortie_s: number;
  cout: number;
  jetons?: Record<string, number>;
}

export interface LiveHandlers {
  onReady?: () => void;
  onHeard?: (text: string) => void; // the student, transcribed by Gemini
  onSaid?: (text: string) => void; // Gribou, transcribed
  onFirstSound?: (ms: number) => void; // end of speech → first sound of Gribou
  onSpeaking?: (speaking: boolean) => void;
  onDone?: (done: LiveDone) => void;
  onError?: (message: string) => void;
}

/** Float samples at `rate` → PCM 16 bits little-endian at 16 kHz (linear interpolation). */
export function toPcm16k(input: Float32Array, rate: number): ArrayBuffer {
  const ratio = rate / IN_RATE;
  const n = Math.floor(input.length / ratio);
  const out = new DataView(new ArrayBuffer(n * 2));
  for (let i = 0; i < n; i++) {
    const pos = i * ratio;
    const j = Math.floor(pos);
    const next = input[Math.min(j + 1, input.length - 1)];
    const v = input[j] + (next - input[j]) * (pos - j);
    const c = Math.max(-1, Math.min(1, v));
    out.setInt16(i * 2, c < 0 ? c * 0x8000 : c * 0x7fff, true);
  }
  return out.buffer;
}

/** PCM 16 bits little-endian → floats in [-1, 1]. */
export function fromPcm16(data: ArrayBuffer): Float32Array {
  const view = new DataView(data);
  const out = new Float32Array(Math.floor(data.byteLength / 2));
  for (let i = 0; i < out.length; i++) out[i] = view.getInt16(i * 2, true) / 0x8000;
  return out;
}

/** $ of an exchange from its durations (when the API gave no token count). */
export function exchangeCost(inSeconds: number, outSeconds: number): number {
  return (inSeconds / 60) * PRICE_IN_MIN + (outSeconds / 60) * PRICE_OUT_MIN;
}

/** The WebSocket address: NEXT_PUBLIC_LIVE_WS_URL, else /api/live/ws on this host. */
export function liveUrl(loc?: Pick<Location, "protocol" | "host">): string {
  const env = process.env.NEXT_PUBLIC_LIVE_WS_URL;
  if (env) return env;
  loc ??= typeof location === "undefined" ? { protocol: "http:", host: "localhost:3000" } : location;
  return `${loc.protocol === "https:" ? "wss:" : "ws:"}//${loc.host}/api/live/ws`;
}

/** Plays PCM chunks back to back. */
class Player {
  private next = 0;
  private sources = new Set<AudioBufferSourceNode>();
  constructor(private ctx: AudioContext, private onIdle: () => void) {}

  play(chunk: ArrayBuffer): void {
    const samples = fromPcm16(chunk);
    if (!samples.length) return;
    const buffer = this.ctx.createBuffer(1, samples.length, OUT_RATE);
    buffer.copyToChannel(samples as Float32Array<ArrayBuffer>, 0);
    const src = this.ctx.createBufferSource();
    src.buffer = buffer;
    src.connect(this.ctx.destination);
    const at = Math.max(this.ctx.currentTime + 0.02, this.next);
    src.start(at);
    this.next = at + buffer.duration;
    this.sources.add(src);
    src.onended = () => {
      this.sources.delete(src);
      if (!this.sources.size) this.onIdle();
    };
  }

  get playing(): boolean { return this.sources.size > 0; }

  stop(): void {
    for (const s of this.sources) s.stop();
    this.sources.clear();
  }
}

export interface LiveExchangeHandle {
  end: () => void; // the student stopped speaking
  cancel: () => void;
}

/**
 * Opens one exchange: the WebSocket and the microphone at once (the audio said before the
 * socket is open is kept and sent). `end()` at the end of speech; Gribou then answers.
 */
export async function openLiveExchange(context: LiveContext, h: LiveHandlers, stream?: MediaStream): Promise<LiveExchangeHandle> {
  const mic = stream ?? (await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } }));
  // created once the microphone is there, its handlers set at once (an open event is never missed)
  const ws = new WebSocket(liveUrl());
  ws.binaryType = "arraybuffer";
  const pending: ArrayBuffer[] = [];
  const send = (data: ArrayBuffer | string) => {
    if (ws.readyState === WebSocket.OPEN) ws.send(data);
    else if (typeof data !== "string") pending.push(data);
  };
  const ctx = new AudioContext();
  void ctx.resume();
  const source = ctx.createMediaStreamSource(mic);
  const proc = ctx.createScriptProcessor(4096, 1, 1);
  let capturing = true;
  proc.onaudioprocess = (e) => {
    if (capturing) send(toPcm16k(e.inputBuffer.getChannelData(0), ctx.sampleRate));
  };
  source.connect(proc);
  proc.connect(ctx.destination);
  const outCtx = new AudioContext({ sampleRate: OUT_RATE });
  let endedAt = 0;
  let firstSound = false;
  let done = false;
  const player = new Player(outCtx, () => { if (done) h.onSpeaking?.(false); });

  const stopMic = () => {
    capturing = false;
    proc.disconnect();
    source.disconnect();
    if (!stream) mic.getTracks().forEach((t) => t.stop());
    void ctx.close();
  };
  const finish = () => {
    if (!endedAt) endedAt = performance.now();
    stopMic();
    if (ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ type: "end" }));
  };

  ws.onopen = () => {
    ws.send(JSON.stringify({ type: "start", ...context }));
    for (const chunk of pending.splice(0)) ws.send(chunk);
    if (endedAt) ws.send(JSON.stringify({ type: "end" }));
  };
  ws.onmessage = (e) => {
    if (typeof e.data !== "string") {
      if (!firstSound) {
        firstSound = true;
        h.onFirstSound?.(Math.round(performance.now() - (endedAt || performance.now())));
        h.onSpeaking?.(true);
      }
      player.play(e.data as ArrayBuffer);
      return;
    }
    const msg = JSON.parse(e.data) as { type: string; texte?: string; message?: string } & LiveDone;
    if (msg.type === "ready") h.onReady?.();
    else if (msg.type === "heard") h.onHeard?.(msg.texte ?? "");
    else if (msg.type === "said") h.onSaid?.(msg.texte ?? "");
    else if (msg.type === "error") h.onError?.(msg.message ?? "erreur");
    else if (msg.type === "done") {
      done = true;
      h.onDone?.(msg);
      if (!player.playing) h.onSpeaking?.(false);
    }
  };
  ws.onerror = () => h.onError?.("connexion impossible à /live/ws");
  return {
    end: finish,
    cancel: () => {
      stopMic();
      player.stop();
      if (ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ type: "cancel" }));
      ws.close();
      void outCtx.close();
      h.onSpeaking?.(false);
    },
  };
}

/**
 * Estimated $ of a lesson with `minutes` of live exchanges (half the student, half Gribou),
 * plus the instructions sent at each exchange (text tokens, 0.75 $/M).
 */
export function lessonLiveEstimate(minutes: number, exchanges: number, instructionTokens = 1500): number {
  const half = (minutes * 60) / 2;
  return exchangeCost(half, half) + (exchanges * instructionTokens * 0.75) / 1e6;
}

/**
 * In a lesson: the words the browser already recognised are sent as one text turn (nothing
 * is lost of the start of the sentence, no audio listened is billed); Gribou answers aloud.
 */
export function openLiveText(context: LiveContext, text: string, h: LiveHandlers, makeSocket: (url: string) => WebSocket = (u) => new WebSocket(u)): LiveExchangeHandle {
  const ws = makeSocket(liveUrl());
  ws.binaryType = "arraybuffer";
  const sentAt = performance.now();
  const outCtx = new AudioContext({ sampleRate: OUT_RATE });
  let firstSound = false;
  let done = false;
  let closed = false;
  const close = () => {
    if (closed) return;
    closed = true;
    ws.close();
    void outCtx.close();
    h.onSpeaking?.(false);
  };
  const player = new Player(outCtx, () => { if (done) close(); });
  ws.onopen = () => {
    ws.send(JSON.stringify({ type: "start", ...context }));
    ws.send(JSON.stringify({ type: "texte", texte: text }));
  };
  ws.onmessage = (e) => {
    if (typeof e.data !== "string") {
      if (!firstSound) {
        firstSound = true;
        h.onFirstSound?.(Math.round(performance.now() - sentAt));
        h.onSpeaking?.(true);
      }
      player.play(e.data as ArrayBuffer);
      return;
    }
    const msg = JSON.parse(e.data) as { type: string; texte?: string; message?: string } & LiveDone;
    if (msg.type === "said") h.onSaid?.(msg.texte ?? "");
    else if (msg.type === "error") h.onError?.(msg.message ?? "erreur");
    else if (msg.type === "done") {
      done = true;
      h.onDone?.(msg);
      if (!player.playing) close();
    }
  };
  ws.onerror = () => h.onError?.("connexion impossible à /live/ws");
  return {
    end: () => undefined,
    cancel: () => {
      player.stop();
      close();
    },
  };
}
