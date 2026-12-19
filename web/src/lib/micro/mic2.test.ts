// MIC2: no tutor's voice on iPhone after MIC1 (trial of 19/12, 20 h 58, sound on, not silent).
// On iOS the microphone is open only while the student speaks: no continuous listening, every
// track stopped at the end of a recording, the audio session « play-and-record » only meanwhile
// and « playback » (loudspeaker, full volume) before and after; the context closed with it.
// Computers and Android: nothing changes.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { listen, type ListenOptions } from "../lesson/speech";
import { armAudio, openMicSession, resetAudio, setSessionType } from "./audio";
import { continuousListening } from "./ios";

const IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Mobile/15E148 Safari/604.1";
const ANDROID = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36";
const WINDOWS = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36";

class Ctx {
  static all: Ctx[] = [];
  state: "suspended" | "running" | "closed" = "suspended";
  constructor() {
    Ctx.all.push(this);
  }
  resume() {
    this.state = "running";
    return Promise.resolve();
  }
  close() {
    this.state = "closed";
    return Promise.resolve();
  }
  createAnalyser() {
    return { fftSize: 1024, getFloatTimeDomainData: (b: Float32Array) => b.fill(0) };
  }
  createMediaStreamSource() {
    return { connect: () => undefined };
  }
}

class Recorder {
  static isTypeSupported = (t: string) => t.startsWith("audio/mp4");
  state = "inactive";
  mimeType = "audio/mp4";
  ondataavailable: ((e: { data: Blob }) => void) | null = null;
  onstop: (() => void) | null = null;
  constructor(public stream: unknown) {}
  start() {
    this.state = "recording";
  }
  stop() {
    this.state = "inactive";
    this.ondataavailable?.({ data: new Blob(["voix"], { type: "audio/mp4" }) });
    this.onstop?.();
  }
}

const flush = async () => {
  for (let i = 0; i < 6; i++) await Promise.resolve();
};

function phone(userAgent: string) {
  const tracks = [{ stop: vi.fn(), readyState: "live" }, { stop: vi.fn(), readyState: "live" }];
  const session = { type: "auto", history: [] as string[] };
  const audioSession = {
    get type() {
      return session.type;
    },
    set type(t: string) {
      session.type = t;
      session.history.push(t);
    },
  };
  const gum = vi.fn(async () => {
    session.history.push(`micro:${session.type}`); // the session when the capture opens
    return { getTracks: () => tracks };
  });
  const w = {
    AudioContext: Ctx,
    MediaRecorder: Recorder,
    navigator: { userAgent, audioSession, mediaDevices: { getUserMedia: gum } },
  };
  return { w, tracks, session, gum };
}

function options(extra: Partial<ListenOptions> = {}) {
  const log: string[] = [];
  const opts: ListenOptions = {
    onText: (t) => void log.push(`text:${t}`),
    onDone: (t) => void log.push(`done:${t}`),
    onError: (m) => void log.push(`error:${m}`),
    transcribe: async () => "la hauteur monte",
    autoSend: false,
    ...extra,
  };
  return { log, opts };
}

describe("MIC2: the continuous listening", () => {
  it("never on iOS; on computers and Android as before", () => {
    expect(continuousListening({ userAgent: IPHONE })).toBe(false);
    expect(continuousListening({ userAgent: "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Version/18.2 Safari/605.1.15", maxTouchPoints: 5 })).toBe(false); // iPad
    expect(continuousListening({ userAgent: ANDROID })).toBe(true);
    expect(continuousListening({ userAgent: WINDOWS })).toBe(true);
  });
});

describe("MIC2: a recording on iOS", () => {
  beforeEach(() => {
    resetAudio();
    Ctx.all = [];
  });
  afterEach(() => resetAudio());

  it("play-and-record only while it records, every track stopped, the context closed, then playback", async () => {
    const { w, tracks, session, gum } = phone(IPHONE);
    const { log, opts } = options({ track: { stop: vi.fn(), readyState: "live" } });
    const l = listen(opts, w as never);
    expect(session.type).toBe("play-and-record"); // set in the touch, before the capture
    expect(gum).toHaveBeenCalledTimes(1);
    expect(Ctx.all).toHaveLength(1); // made in the touch too
    await flush();
    expect(session.history).toContain("micro:play-and-record");
    l.stop();
    await flush();
    for (const t of tracks) expect(t.stop).toHaveBeenCalled(); // no track left open
    expect(Ctx.all[0].state).toBe("closed");
    expect(session.type).toBe("playback"); // the tutor's voice: loudspeaker, full volume
    expect(log.at(-1)).toBe("done:la hauteur monte");
  });

  it("cancelled, refused or empty: the session goes back to playback too", async () => {
    // cancelled
    let p = phone(IPHONE);
    let l = listen(options().opts, p.w as never);
    await flush();
    l.cancel();
    await flush();
    expect(p.tracks[0].stop).toHaveBeenCalled();
    expect(p.session.type).toBe("playback");
    // refused
    p = phone(IPHONE);
    p.w.navigator.mediaDevices.getUserMedia = vi.fn(async () => {
      throw Object.assign(new Error("no"), { name: "NotAllowedError" });
    });
    listen(options().opts, p.w as never);
    await flush();
    expect(p.session.type).toBe("playback");
    // an empty text
    p = phone(IPHONE);
    l = listen(options({ transcribe: async () => " " }).opts, p.w as never);
    await flush();
    l.stop();
    await flush();
    expect(p.session.type).toBe("playback");
    expect(Ctx.all.every((c) => c.state === "closed")).toBe(true);
  });

  it("two recordings in a row: a new context each time, playback between them", async () => {
    const { w, session } = phone(IPHONE);
    for (let i = 0; i < 2; i++) {
      const l = listen(options().opts, w as never);
      expect(session.type).toBe("play-and-record");
      await flush();
      l.stop();
      await flush();
      expect(session.type).toBe("playback");
    }
    expect(Ctx.all).toHaveLength(2);
    expect(Ctx.all.every((c) => c.state === "closed")).toBe(true);
  });
});

describe("MIC2: computers and Android", () => {
  beforeEach(() => resetAudio());

  it("the session is never touched", async () => {
    const { w, session, tracks } = phone(WINDOWS);
    const l = listen(options().opts, w as never);
    await flush();
    l.stop();
    await flush();
    expect(session.history.filter((h) => !h.startsWith("micro:"))).toEqual([]);
    expect(tracks[0].stop).toHaveBeenCalled(); // as before: its own capture, stopped
    const close = openMicSession({ AudioContext: Ctx as never }, false, w.navigator as never);
    close();
    expect(session.type).toBe("auto");
    armAudio({ addEventListener: () => undefined }, false, w.navigator as never);
    expect(session.type).toBe("auto");
  });
});

describe("MIC2: the lesson's audio session", () => {
  beforeEach(() => resetAudio());

  it("iOS: playback when the lesson starts; a browser without audioSession: nothing breaks", () => {
    const nav = { audioSession: { type: "auto" } };
    armAudio({ addEventListener: () => undefined }, true, nav);
    expect(nav.audioSession.type).toBe("playback");
    expect(() => setSessionType("playback", {})).not.toThrow();
    expect(() => setSessionType("playback", undefined)).not.toThrow();
    const close = openMicSession({}, true, {});
    expect(() => close()).not.toThrow();
  });
});
