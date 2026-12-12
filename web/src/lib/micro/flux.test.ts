import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { listen, micKind } from "../lesson/speech";
import { apiSource, IDLE_MS, setStreamSource, streamOn, withStream, type StreamOptions, type StreamReport } from "./flux";
import { mistralFlux, soniox, type Ticket } from "./fournisseurs";
import { RATE, Resampler, rms, toPcm16 } from "./pcm";
import { setWake } from "./reveil";

const SONIOX: Ticket = {
  fournisseur: "soniox",
  url: "wss://stt-rt.soniox.com/transcribe-websocket",
  protocoles: ["soniox-api-key", "snx_temp_1"],
  debut: { model: "stt-rt-v6", audio_format: "pcm_s16le", sample_rate: 16000 },
  expire_s: 60,
};
const MISTRAL: Ticket = {
  fournisseur: "mistral-flux",
  url: "wss://api.mistral.ai/v1/audio/transcriptions/realtime?model=m",
  protocoles: ["realtime", "rt_1"],
  debut: { type: "session.update", session: { language: "fr" } },
  expire_s: 60,
};

class FakeWs {
  static all: FakeWs[] = [];
  readyState = 0;
  binaryType = "";
  sent: (string | ArrayBuffer)[] = [];
  closed = false;
  onopen: (() => void) | null = null;
  onmessage: ((e: { data: unknown }) => void) | null = null;
  onerror: (() => void) | null = null;
  onclose: (() => void) | null = null;
  constructor(
    public url: string,
    public protocols?: string[],
  ) {
    FakeWs.all.push(this);
  }
  send(m: string | ArrayBuffer) {
    this.sent.push(m);
  }
  close() {
    this.closed = true;
  }
  open() {
    this.readyState = 1;
    this.onopen?.();
  }
  answer(msg: unknown) {
    this.onmessage?.({ data: JSON.stringify(msg) });
  }
  get audio() {
    return this.sent.filter((m) => m instanceof ArrayBuffer || (typeof m === "string" && m.includes("input_audio.append")));
  }
}

let node: { onaudioprocess: ((e: unknown) => void) | null; connect: () => void; disconnect: () => void };
class FakeCtx {
  sampleRate = 48_000;
  destination = {};
  createMediaStreamSource() {
    return { connect: () => undefined };
  }
  createScriptProcessor() {
    node = { onaudioprocess: null, connect: () => undefined, disconnect: () => undefined };
    return node;
  }
  resume() {
    return Promise.resolve();
  }
  close() {
    return Promise.resolve();
  }
}
class FakeStream {
  constructor(public tracks: unknown[]) {}
  getTracks() {
    return [];
  }
}

const FRAME_MS = (2048 / 48_000) * 1000;
function frame(loud: boolean) {
  const f = new Float32Array(2048);
  if (loud) for (let i = 0; i < f.length; i++) f[i] = 0.3 * Math.sin(i / 5);
  vi.advanceTimersByTime(FRAME_MS);
  node.onaudioprocess?.({ inputBuffer: { getChannelData: () => f } });
}
const frames = (n: number, loud: boolean) => Array.from({ length: n }, () => frame(loud));

const win = { AudioContext: FakeCtx, WebSocket: FakeWs, MediaStream: FakeStream } as never;
const MESSAGES = { failed: "échec", denied: "refusé" };

function setup(ticket: Ticket | null, extra: Partial<StreamOptions> = {}) {
  const log: string[] = [];
  const reports: StreamReport[] = [];
  setStreamSource({ ticket: () => Promise.resolve(ticket), report: (r) => void reports.push(r) }, ticket?.fournisseur ?? "navigateur");
  const opts: StreamOptions = {
    onText: (t, p) => void log.push(`text:${t}${p ? "…" : ""}`),
    onDone: (t, auto) => void log.push(`done:${t}:${auto ? "auto" : "click"}`),
    onError: (m) => void log.push(`error:${m}`),
    fallback: () => {
      log.push("fallback");
      return { stop: () => undefined, cancel: () => undefined };
    },
    track: {},
    ...extra,
  };
  const heard = withStream(opts, MESSAGES, win);
  return { log, reports, heard };
}

beforeEach(() => {
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout", "setInterval", "clearInterval", "Date", "performance"] });
  FakeWs.all = [];
});
afterEach(() => {
  setStreamSource(null);
  setWake(null);
  vi.useRealTimers();
});

describe("pcm", () => {
  it("resamples 48 kHz to 16 kHz across chunks and converts to 16 bits", () => {
    const r = new Resampler(48_000);
    const out = [r.push(new Float32Array(2048).fill(0.5)), r.push(new Float32Array(2048).fill(0.5))];
    const n = out[0].length + out[1].length;
    expect(Math.abs(n - (4096 * RATE) / 48_000)).toBeLessThanOrEqual(1);
    expect(out[1].every((v) => Math.abs(v - 0.5) < 1e-6)).toBe(true);
    expect(Array.from(toPcm16(Float32Array.from([1, -1, 0, 2])))).toEqual([32767, -32768, 0, 32767]);
    expect(rms(new Float32Array(10).fill(0.1))).toBeCloseTo(0.1);
  });
});

describe("providers", () => {
  it("Soniox: final and provisional tokens, <end> and <fin> markers", () => {
    const p = soniox();
    expect(p.read(JSON.stringify({ tokens: [{ text: "Pour", is_final: true }, { text: "quoi", is_final: false }] }))).toMatchObject({ text: "Pourquoi", provisional: true, end: false });
    expect(p.read(JSON.stringify({ tokens: [{ text: "quoi ?", is_final: true }, { text: "<end>", is_final: true }] }))).toMatchObject({ text: "Pourquoi ?", provisional: false, end: true, final: true });
    expect(p.read(JSON.stringify({ error_code: 401, error_message: "x" }))?.error).toBe("soniox 401");
    expect(p.finalize()).toEqual(['{"type":"finalize"}']);
    expect(new Uint8Array(p.audio(Int16Array.from([1, -1])) as ArrayBuffer)).toEqual(Uint8Array.from([1, 0, 255, 255]));
  });
  it("Voxtral: deltas, turn.end, transcription.done", () => {
    const p = mistralFlux();
    expect(p.read(JSON.stringify({ type: "transcription.text.delta", text: "c'est " }))).toMatchObject({ text: "c'est", provisional: true });
    expect(p.read(JSON.stringify({ type: "transcription.text.delta", text: "la dérivée" }))?.text).toBe("c'est la dérivée");
    expect(p.read(JSON.stringify({ type: "turn.end", time_s: 1 }))).toMatchObject({ end: true, final: false });
    expect(p.read(JSON.stringify({ type: "transcription.done", text: "C'est la dérivée." }))).toMatchObject({ text: "C'est la dérivée.", final: true });
    const append = JSON.parse(p.audio(Int16Array.from([1, -1])) as string);
    expect(append).toEqual({ type: "input_audio.append", audio: btoa(String.fromCharCode(1, 0, 255, 255)) });
  });
});

describe("withStream", () => {
  it("sends nothing in the silence: no stream opened, « nothing said » after the idle time", async () => {
    const { log, reports } = setup(SONIOX);
    await Promise.resolve();
    frames(Math.ceil(IDLE_MS / FRAME_MS) + 1, false);
    expect(FakeWs.all).toHaveLength(0);
    expect(log).toEqual(["done::auto"]);
    expect(reports).toHaveLength(0);
  });

  it("Soniox: opens on the voice (with the 0.4 s before), shows the words, ends at <end>", async () => {
    const { log, reports } = setup(SONIOX, { endMs: () => 500 });
    let woken = 0;
    setWake(() => void (woken += 1));
    await Promise.resolve();
    frames(20, false);
    expect(woken).toBe(0);
    frame(true);
    expect(woken).toBe(1); // R2 (I1): the voice detected wakes the tutor's voice
    await Promise.resolve();
    await Promise.resolve();
    const ws = FakeWs.all[0];
    expect(ws.url).toBe(SONIOX.url);
    expect(ws.protocols).toEqual(["soniox-api-key", "snx_temp_1"]);
    frames(5, true);
    ws.open();
    expect(ws.sent[0]).toBe(JSON.stringify(SONIOX.debut));
    // the voice frames, and the 0.4 s before them (≈ 10 frames), sent at once
    const before = ws.audio.reduce((n, m) => n + (m as ArrayBuffer).byteLength, 0) / 2 / RATE;
    expect(before).toBeGreaterThan(0.5);
    expect(before).toBeLessThan(0.75);
    ws.answer({ tokens: [{ text: "Pourquoi", is_final: false }] });
    frames(3, true);
    ws.answer({ tokens: [{ text: "Pourquoi le cône ?", is_final: true }] });
    frames(3, false);
    ws.answer({ tokens: [{ text: "<end>", is_final: true }] });
    expect(log).toEqual(["text:Pourquoi…", "text:Pourquoi le cône ?", "done:Pourquoi le cône ?:auto"]);
    expect(reports).toHaveLength(1);
    expect(reports[0]).toMatchObject({ fournisseur: "soniox", par_fournisseur: true, secours: false });
    expect(reports[0].secondes).toBeGreaterThan(0.8);
    expect(reports[0].final_ms).toBeLessThanOrEqual(3 * FRAME_MS + 1);
    vi.advanceTimersByTime(100);
    expect(ws.sent.at(-1)).toBe(""); // the stream closed
    expect(ws.closed).toBe(true);
  });

  it("an endpoint while the sentence visibly goes on waits for our own detection", async () => {
    const { log } = setup(SONIOX, { endMs: (heard) => (heard.endsWith("et") ? 2500 : 500) });
    await Promise.resolve();
    frame(true);
    await Promise.resolve();
    await Promise.resolve();
    const ws = FakeWs.all[0];
    ws.open();
    ws.answer({ tokens: [{ text: "le cône et", is_final: true }, { text: "<end>", is_final: true }] });
    expect(log).toEqual(["text:le cône et"]);
    frames(3, true);
    ws.answer({ tokens: [{ text: " la hauteur", is_final: true }] });
    frames(14, false); // ≈ 0.6 s of silence: our detection (500 ms) asks for the final text
    expect(ws.sent.at(-1)).toBe('{"type":"finalize"}');
    ws.answer({ tokens: [{ text: "<fin>", is_final: true }] });
    expect(log.at(-1)).toBe("done:le cône et la hauteur:auto");
  });

  it("Voxtral: our detection ends, input_audio.end, then the final text", async () => {
    const { log, reports } = setup(MISTRAL, { endMs: () => 500 });
    await Promise.resolve();
    frame(true);
    await Promise.resolve();
    await Promise.resolve();
    const ws = FakeWs.all[0];
    ws.open();
    expect(JSON.parse(ws.sent[0] as string).type).toBe("session.update");
    ws.answer({ type: "transcription.text.delta", text: "retourne à l'étape une" });
    frames(14, false);
    expect(ws.sent.at(-1)).toBe('{"type":"input_audio.end"}');
    ws.answer({ type: "transcription.done", text: "Retourne à l'étape une." });
    expect(log.at(-1)).toBe("done:Retourne à l'étape une.:auto");
    expect(reports[0]).toMatchObject({ fournisseur: "mistral-flux", par_fournisseur: false });
  });

  it("the student's click ends at once (not automatic)", async () => {
    const { log, heard } = setup(MISTRAL);
    await Promise.resolve();
    frame(true);
    await Promise.resolve();
    await Promise.resolve();
    FakeWs.all[0].open();
    FakeWs.all[0].answer({ type: "transcription.text.delta", text: "oui" });
    heard.stop();
    FakeWs.all[0].answer({ type: "transcription.done", text: "Oui." });
    expect(log.at(-1)).toBe("done:Oui.:click");
  });

  it("a stream that fails falls back to the browser's recognition, then stops being used", async () => {
    const { log, reports } = setup(SONIOX);
    await Promise.resolve();
    frame(true);
    await Promise.resolve();
    await Promise.resolve();
    FakeWs.all[0].onerror?.();
    expect(log).toEqual(["fallback"]);
    expect(reports[0]).toMatchObject({ secours: true, secondes: 0 });
    expect(streamOn()).toBe(true); // one failure
    const again = withStream({ onText: () => undefined, onDone: () => undefined, onError: (m) => void log.push(`error:${m}`), fallback: () => null, track: {}, noFallback: true }, MESSAGES, win);
    await Promise.resolve();
    frame(true);
    await Promise.resolve();
    await Promise.resolve();
    FakeWs.all[1].onclose?.();
    expect(log.at(-1)).toBe("error:échec");
    expect(streamOn()).toBe(false); // two: the browser's recognition from now on
    again.cancel();
  });

  it("no ticket (the API says « navigateur »): the fallback", async () => {
    const { log } = setup(null);
    expect(streamOn()).toBe(false);
    await Promise.resolve();
    frame(true);
    await Promise.resolve();
    await Promise.resolve();
    expect(log).toEqual(["fallback"]);
  });
});

describe("speech.ts with a stream", () => {
  it("listen() and micKind() use the stream on a browser without recognition (Firefox)", async () => {
    const firefox = { ...(win as object), MediaRecorder: class {}, navigator: { mediaDevices: { getUserMedia: () => Promise.resolve(new FakeStream([])) } } } as never;
    expect(micKind(firefox)).toBe("recorder");
    setStreamSource({ ticket: () => Promise.resolve(SONIOX), report: () => undefined }, "soniox");
    expect(micKind(firefox)).toBe("speech");
    const heard = listen({ onText: () => undefined, onDone: () => undefined, onError: () => undefined, transcribe: () => Promise.resolve("") }, firefox);
    expect(heard.kind).toBe("speech");
    await Promise.resolve();
    await Promise.resolve();
    frame(true);
    await Promise.resolve();
    await Promise.resolve();
    expect(FakeWs.all).toHaveLength(1);
    heard.cancel();
  });

  it("apiSource: one ticket per minute, « navigateur » kept as the provider", async () => {
    const asked: string[] = [];
    const fetcher = ((url: string) => {
      asked.push(url);
      return Promise.resolve({ ok: true, json: () => Promise.resolve(SONIOX) });
    }) as unknown as typeof fetch;
    const s = apiSource("abc", fetcher);
    expect(await s.ticket()).toEqual(SONIOX);
    await s.ticket();
    expect(asked).toEqual(["/api/generation/fil/abc/flux/jeton"]);
    vi.advanceTimersByTime(50_000);
    await s.ticket();
    expect(asked).toHaveLength(2);
    const browser = apiSource("x", (() => Promise.resolve({ ok: true, json: () => Promise.resolve({ fournisseur: "navigateur" }) })) as unknown as typeof fetch);
    expect(await browser.ticket()).toBeNull();
  });
});
