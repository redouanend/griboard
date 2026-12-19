// MIC1: the microphone on iPhone (trial of 19/12: « J'écoute », then nothing, 0 s sent to the API).
// The format chosen (AAC in MP4 only), the audio context resumed (suspended outside a gesture on
// WebKit), the recording on the voice watch's track sent to the transcription, a clear message
// when nothing can work or nothing was heard, and the traces (never audio nor words).
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { listen, MIC_NOTHING, MIC_UNAVAILABLE, watchSilence, type ListenOptions } from "../lesson/speech";
import { armAudio, blobType, micContext, recorderType, recordingFile, resetAudio, sharedContext } from "./audio";
import { browserFamily, isIOS } from "./ios";
import { apiMicTrace, setMicTraceSink, TRACES_MAX, type MicTrace } from "./trace";

const IPHONE_SAFARI = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Mobile/15E148 Safari/604.1";
const IPHONE_CHROME = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/131.0.6778.73 Mobile/15E148 Safari/604.1";
const IPAD = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Safari/605.1.15";
const CHROME = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36";

describe("iOS detection", () => {
  it("every browser of an iPhone or an iPad, never a computer", () => {
    expect(isIOS({ userAgent: IPHONE_SAFARI })).toBe(true);
    expect(isIOS({ userAgent: IPHONE_CHROME })).toBe(true);
    expect(isIOS({ userAgent: IPAD, maxTouchPoints: 5 })).toBe(true);
    expect(isIOS({ userAgent: IPAD, maxTouchPoints: 0 })).toBe(false); // a Mac
    expect(isIOS({ userAgent: CHROME })).toBe(false);
    expect(browserFamily({ userAgent: IPHONE_CHROME })).toBe("ios-chrome");
    expect(browserFamily({ userAgent: IPHONE_SAFARI })).toBe("ios-safari");
    expect(browserFamily({ userAgent: CHROME })).toBe("autre");
  });
});

describe("the recording's format", () => {
  const only = (...ok: string[]) => ({ isTypeSupported: (t: string) => ok.includes(t) });
  it("the browser's default where webm or ogg records (nothing changes); mp4 on iPhone", () => {
    expect(recorderType(only("audio/webm", "audio/webm;codecs=opus", "audio/mp4"))).toBeUndefined(); // Chrome
    expect(recorderType(only("audio/ogg", "audio/ogg;codecs=opus", "audio/webm"))).toBeUndefined(); // Firefox
    expect(recorderType(only("audio/mp4"))).toBe("audio/mp4"); // WebKit
    expect(recorderType(only("audio/aac"))).toBe("audio/aac");
    expect(recorderType({})).toBeUndefined();
    expect(recorderType(undefined)).toBeUndefined();
  });
  it("the type and file name sent to the API", () => {
    expect(blobType("audio/mp4;codecs=mp4a.40.2", undefined, "audio/mp4")).toBe("audio/mp4");
    expect(blobType("", "video/mp4", undefined)).toBe("audio/mp4");
    expect(blobType("", "", "audio/mp4")).toBe("audio/mp4"); // no type said: the one asked
    expect(blobType("", "", undefined)).toBe("audio/webm"); // as before
    expect(recordingFile("audio/mp4")).toBe("reponse.m4a");
    expect(recordingFile("audio/webm;codecs=opus")).toBe("reponse.webm");
    expect(recordingFile("audio/ogg")).toBe("reponse.ogg");
  });
});

/** An AudioContext suspended until resumed (WebKit outside a gesture). */
class FakeContext {
  static made = 0;
  state: "suspended" | "running" | "closed" = "suspended";
  sampleRate = 48000;
  resumes = 0;
  closes = 0;
  level = 0;
  constructor() {
    FakeContext.made += 1;
  }
  resume() {
    this.resumes += 1;
    this.state = "running";
    return Promise.resolve();
  }
  close() {
    this.closes += 1;
    this.state = "closed";
    return Promise.resolve();
  }
  createAnalyser() {
    return {
      fftSize: 1024,
      getFloatTimeDomainData: (buf: Float32Array) => buf.fill(this.level),
    };
  }
  createMediaStreamSource() {
    return { connect: () => undefined };
  }
}

describe("the audio context (WebKit: suspended outside a gesture)", () => {
  beforeEach(() => {
    resetAudio();
    FakeContext.made = 0;
  });

  it("iOS: the microphone's context, resumed when the microphone opens; MIC2: closed at its end", () => {
    const w = { AudioContext: FakeContext as unknown as new () => AudioContext };
    const made = sharedContext(w); // in the touch (openMicSession)
    const a = micContext(w, () => new FakeContext() as unknown as AudioContext, true)!;
    expect(a.ctx).toBe(made);
    expect((a.ctx as unknown as FakeContext).resumes).toBe(1);
    expect(a.ctx.state).toBe("running");
    a.done();
    expect((a.ctx as unknown as FakeContext).closes).toBe(1); // MIC2: no context left alive
    const b = micContext(w, () => new FakeContext() as unknown as AudioContext, true)!;
    expect(b.ctx).not.toBe(a.ctx);
    expect(FakeContext.made).toBe(2);
  });

  it("elsewhere: a context of its own, resumed, closed at the end (as before)", () => {
    const own = new FakeContext();
    const got = micContext({}, () => own as unknown as AudioContext, false)!;
    expect(own.resumes).toBe(1);
    got.done();
    expect(own.closes).toBe(1);
  });

  it("iOS: a touch resumes the microphone's context while one is open; MIC2: never makes one", () => {
    const handlers: Record<string, () => void> = {};
    const w = { AudioContext: FakeContext as unknown as new () => AudioContext, addEventListener: (t: string, fn: () => void) => void (handlers[t] = fn) };
    armAudio(w, false);
    expect(Object.keys(handlers)).toEqual([]); // never on a computer
    armAudio(w, true);
    expect(Object.keys(handlers)).toContain("touchend");
    handlers.touchend();
    expect(FakeContext.made).toBe(0); // no context while the microphone is closed
    const ctx = sharedContext(w) as unknown as FakeContext;
    expect(ctx.state).toBe("suspended");
    handlers.touchend();
    expect(ctx.state).toBe("running");
  });

  it("a suspended context never ends a recording on a silence it could not hear", () => {
    vi.useFakeTimers();
    try {
      const ctx = new FakeContext();
      ctx.resume = () => {
        ctx.resumes += 1; // WebKit outside a gesture: stays suspended
        return Promise.resolve();
      };
      const onSilence = vi.fn();
      const C = function () {
        return ctx;
      } as unknown as new () => AudioContext;
      const stop = watchSilence({}, { AudioContext: C }, onSilence, 1500);
      vi.advanceTimersByTime(10_000);
      expect(onSilence).not.toHaveBeenCalled();
      ctx.state = "running"; // resumed by a touch: the silence counts now
      vi.advanceTimersByTime(3_100);
      expect(onSilence).toHaveBeenCalledTimes(1);
      stop();
    } finally {
      vi.useRealTimers();
    }
  });
});

// --- the listening on an iPhone ------------------------------------------------------------

class Recorder {
  static last: Recorder;
  static isTypeSupported = (t: string) => t.startsWith("audio/mp4");
  state = "inactive";
  mimeType: string;
  ondataavailable: ((e: { data: Blob }) => void) | null = null;
  onstop: (() => void) | null = null;
  constructor(
    public stream: unknown,
    public options?: { mimeType?: string },
  ) {
    this.mimeType = options?.mimeType ?? "";
    Recorder.last = this;
  }
  start() {
    this.state = "recording";
  }
  stop() {
    this.state = "inactive";
    this.ondataavailable?.({ data: new Blob(["voix"], { type: "audio/mp4" }) });
    this.onstop?.();
  }
}

class NeverRecognition {
  static made = 0;
  constructor() {
    NeverRecognition.made += 1;
  }
}

function iphone(extra: Record<string, unknown> = {}) {
  const ownTrack = { stop: vi.fn(), readyState: "live" };
  const gum = vi.fn(async () => ({ getTracks: () => [ownTrack] }));
  return {
    ownTrack,
    gum,
    w: {
      webkitSpeechRecognition: NeverRecognition,
      MediaRecorder: Recorder,
      MediaStream: class {
        constructor(public tracks: unknown[]) {}
        getTracks() {
          return this.tracks;
        }
      },
      navigator: { userAgent: IPHONE_CHROME, mediaDevices: { getUserMedia: gum } },
      ...extra,
    },
  };
}

function options(transcribe: ListenOptions["transcribe"], extra: Partial<ListenOptions> = {}) {
  const log: string[] = [];
  const opts: ListenOptions = {
    onText: (t) => void log.push(`text:${t}`),
    onDone: (t) => void log.push(`done:${t}`),
    onError: (m) => void log.push(`error:${m}`),
    transcribe,
    autoSend: false,
    ...extra,
  };
  return { log, opts };
}

const flush = async () => {
  for (let i = 0; i < 6; i++) await Promise.resolve();
};

describe("MIC1: listening on an iPhone", () => {
  const traces: MicTrace[] = [];
  beforeEach(() => {
    traces.length = 0;
    NeverRecognition.made = 0;
    setMicTraceSink((t) => void traces.push(t));
  });
  afterEach(() => setMicTraceSink(null));

  it("records in MP4 (MIC2: always its own capture, stopped), the transcription gives the sentence", async () => {
    const watchTrack = { stop: vi.fn(), readyState: "live" };
    const { w, gum, ownTrack } = iphone();
    const sent: Blob[] = [];
    const { log, opts } = options(
      async (audio) => {
        sent.push(audio);
        return " pourquoi le cône ";
      },
      { track: watchTrack },
    );
    const l = listen(opts, w as never);
    expect(l.kind).toBe("recorder");
    expect(NeverRecognition.made).toBe(0); // the browser's recognition is never used on iOS
    expect(gum).toHaveBeenCalledTimes(1); // asked in the click (a gesture)
    await flush();
    expect(Recorder.last.options).toEqual({ mimeType: "audio/mp4" });
    expect(Recorder.last.state).toBe("recording");
    l.stop();
    await flush();
    expect(sent[0].type).toBe("audio/mp4");
    expect(log).toEqual(["text:…", "done:pourquoi le cône"]);
    expect(watchTrack.stop).not.toHaveBeenCalled(); // a track given is never used on iOS
    expect(ownTrack.stop).toHaveBeenCalled();
    // the traces: the way, the format, sent, a text came back; never the words
    expect(traces.map((t) => t.etape)).toEqual(["voie", "demande", "autorise", "enregistre", "arret", "envoye", "texte"]);
    expect(traces[0]).toMatchObject({ voie: "enregistrement", ios: false });
    expect(traces[3].format).toBe("audio/mp4");
    expect(JSON.stringify(traces)).not.toMatch(/cône|pourquoi/);
  });

  it("without the voice watch's track: its own capture, stopped at the end", async () => {
    const { w, gum, ownTrack } = iphone();
    const { log, opts } = options(async () => "oui");
    const l = listen(opts, w as never);
    await flush();
    expect(gum).toHaveBeenCalledTimes(1);
    l.stop();
    await flush();
    expect(log.at(-1)).toBe("done:oui");
    expect(ownTrack.stop).toHaveBeenCalled();
    expect(traces.map((t) => t.etape).slice(0, 3)).toEqual(["voie", "demande", "autorise"]);
  });

  it("an empty text is said (never « Je t'écoute… » with nothing after)", async () => {
    const { w } = iphone();
    const { log, opts } = options(async () => "  ", { track: { stop: vi.fn(), readyState: "live" } });
    const l = listen(opts, w as never);
    await flush();
    l.stop();
    await flush();
    expect(log.at(-1)).toBe(`error:${MIC_NOTHING}`);
    expect(traces.at(-1)?.etape).toBe("vide");
  });

  it("no recorder on this iPhone: a clear message at once", () => {
    const { w } = iphone({ MediaRecorder: undefined });
    const { log, opts } = options(async () => "x");
    const l = listen(opts, w as never);
    expect(l.kind).toBe("none");
    expect(log).toEqual([`error:${MIC_UNAVAILABLE}`]);
  });

  it("the permission refused: said, and traced", async () => {
    const { w } = iphone();
    w.navigator.mediaDevices.getUserMedia = vi.fn(async () => {
      throw Object.assign(new Error("no"), { name: "NotAllowedError" });
    });
    const { log, opts } = options(async () => "x");
    listen(opts, w as never);
    await flush();
    expect(log.at(-1)).toMatch(/^error:Micro refusé/);
    expect(traces.at(-1)).toMatchObject({ etape: "refuse", erreur: "NotAllowedError" });
  });
});

describe("the traces sent to the API", () => {
  it("posted to the lesson's route, at most TRACES_MAX", () => {
    const fetcher = vi.fn(async () => new Response(null, { status: 204 }));
    const sink = apiMicTrace("abc", fetcher as unknown as typeof fetch);
    for (let i = 0; i < TRACES_MAX + 5; i++) sink({ etape: "voix", ios: true, navigateur: "ios-safari" });
    expect(fetcher).toHaveBeenCalledTimes(TRACES_MAX);
    const [url, init] = fetcher.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe("/api/generation/fil/abc/micro/trace");
    expect(JSON.parse(String(init.body))).toEqual({ etape: "voix", ios: true, navigateur: "ios-safari" });
  });
});
