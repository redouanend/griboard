import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { listen, MIC_DENIED, MIC_FAILED, micKind, type ListenOptions, type Recognition } from "./speech";

class FakeRecognition implements Recognition {
  static last: FakeRecognition;
  lang = "";
  continuous = false;
  interimResults = false;
  onresult: Recognition["onresult"] = null;
  onerror: Recognition["onerror"] = null;
  onend: Recognition["onend"] = null;
  started = false;
  constructor() {
    FakeRecognition.last = this;
  }
  start() {
    this.started = true;
  }
  stop() {
    this.onend?.();
  }
  abort() {
    this.onend?.();
  }
  hear(text: string, isFinal: boolean, index = 0) {
    const results = [] as { isFinal: boolean; 0: { transcript: string } }[];
    results[index] = { isFinal, 0: { transcript: text } };
    this.onresult?.({ resultIndex: index, results });
  }
}

function options(extra: Partial<ListenOptions> = {}) {
  const log: string[] = [];
  const opts: ListenOptions = {
    onText: (t) => void log.push(`text:${t}`),
    onDone: (t, auto) => void log.push(`done:${t}:${auto ? "auto" : "click"}`),
    onError: (m) => void log.push(`error:${m}`),
    transcribe: async (blob) => {
      log.push(`sent:${blob.type}:${blob.size}`);
      return " la hauteur monte ";
    },
    ...extra,
  };
  return { log, opts };
}

class FakeRecorder {
  state = "inactive";
  mimeType = "audio/webm;codecs=opus";
  ondataavailable: ((e: { data: Blob }) => void) | null = null;
  onstop: (() => void) | null = null;
  start() {
    this.state = "recording";
  }
  stop() {
    this.state = "inactive";
    this.ondataavailable?.({ data: new Blob(["abc"], { type: "audio/webm" }) });
    this.onstop?.();
  }
}

const recorderWindow = (getUserMedia: () => Promise<unknown>) => ({
  MediaRecorder: FakeRecorder,
  navigator: { mediaDevices: { getUserMedia } },
});
const stream = { getTracks: () => [{ stop: vi.fn() }] };

describe("S12: the microphone", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("what the browser offers", () => {
    expect(micKind({ webkitSpeechRecognition: FakeRecognition })).toBe("speech");
    expect(micKind(recorderWindow(async () => stream))).toBe("recorder");
    expect(micKind({})).toBe("none");
  });

  it("Web Speech: French, intermediate text shown, sent after 1.5 s of silence", () => {
    const { log, opts } = options();
    const l = listen(opts, { SpeechRecognition: FakeRecognition });
    const rec = FakeRecognition.last;
    expect(l.kind).toBe("speech");
    expect(rec).toMatchObject({ lang: "fr-FR", interimResults: true, started: true });
    rec.hear("la hauteur", false);
    rec.hear("la hauteur monte", true);
    expect(log).toEqual(["text:la hauteur", "text:la hauteur monte"]);
    vi.advanceTimersByTime(1499);
    expect(log.some((x) => x.startsWith("done"))).toBe(false);
    vi.advanceTimersByTime(1);
    expect(log.at(-1)).toBe("done:la hauteur monte:auto");
  });

  it("Web Speech without auto send: the student clicks to stop; the bar closing sends nothing", () => {
    const { log, opts } = options({ autoSend: false });
    const l = listen(opts, { SpeechRecognition: FakeRecognition });
    FakeRecognition.last.hear("deux", true);
    vi.advanceTimersByTime(5000);
    expect(log.some((x) => x.startsWith("done"))).toBe(false);
    l.stop();
    expect(log.at(-1)).toBe("done:deux:click");
    const other = options();
    listen(other.opts, { SpeechRecognition: FakeRecognition }).cancel();
    expect(other.log).toEqual([]);
  });

  it("permission refused: a clear message (the text bar stays)", () => {
    const { log, opts } = options();
    listen(opts, { SpeechRecognition: FakeRecognition });
    FakeRecognition.last.onerror?.({ error: "not-allowed" });
    expect(log).toEqual([`error:${MIC_DENIED}`]);
  });

  it("fallback (Firefox): a recording sent to the API, its text back", async () => {
    const { log, opts } = options();
    const l = listen(opts, recorderWindow(async () => stream));
    expect(l.kind).toBe("recorder");
    await vi.runAllTicks();
    await Promise.resolve();
    l.stop();
    await Promise.resolve();
    await Promise.resolve();
    expect(log).toEqual(["text:…", "sent:audio/webm:3", "done:la hauteur monte:click"]);
  });

  it("fallback: 60 s at most, then sent", async () => {
    const { log, opts } = options();
    listen(opts, recorderWindow(async () => stream));
    await Promise.resolve();
    await Promise.resolve();
    vi.advanceTimersByTime(60_000);
    await Promise.resolve();
    await Promise.resolve();
    expect(log.at(-1)).toBe("done:la hauteur monte:click");
  });

  it("fallback: permission refused, or nothing at all", async () => {
    const { log, opts } = options();
    listen(opts, recorderWindow(() => Promise.reject(Object.assign(new Error("no"), { name: "NotAllowedError" }))));
    await Promise.resolve();
    await Promise.resolve();
    expect(log).toEqual([`error:${MIC_DENIED}`]);
    const none = options();
    expect(listen(none.opts, {}).kind).toBe("none");
    expect(none.log).toEqual([`error:${MIC_FAILED}`]);
  });

  it("the browser's recognition fails (network): the recording takes over", async () => {
    const { log, opts } = options();
    const l = listen(opts, { SpeechRecognition: FakeRecognition, ...recorderWindow(async () => stream) });
    FakeRecognition.last.onerror?.({ error: "network" });
    await Promise.resolve();
    await Promise.resolve();
    l.stop();
    await Promise.resolve();
    await Promise.resolve();
    expect(log).toEqual(["text:", "text:…", "sent:audio/webm:3", "done:la hauteur monte:click"]);
  });
});
