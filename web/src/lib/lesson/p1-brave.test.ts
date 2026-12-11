// P1 (Brave): Brave offers `webkitSpeechRecognition` but its service always answers « network ».
// The microphone of the bar (or of a raised hand) then records and sends the recording to the
// API (POST /generation/fil/{id}/transcrire, Voxtral when STT_PROVIDER=mistral): the student's
// sentence arrives, and a failure is always said (never a silent microphone). The continuous
// listening (`noFallback`, S13y) reports the error instead of recording 60 s.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { listen, MIC_FAILED, type ListenOptions, type Recognition } from "./speech";

/** Brave: the recognition exists, starts, then fails at once with « network ». */
class BraveRecognition implements Recognition {
  static made = 0;
  lang = "";
  continuous = false;
  interimResults = false;
  onresult: Recognition["onresult"] = null;
  onerror: Recognition["onerror"] = null;
  onend: Recognition["onend"] = null;
  constructor() {
    BraveRecognition.made += 1;
  }
  start() {
    queueMicrotask(() => {
      this.onerror?.({ error: "network" });
      this.onend?.();
    });
  }
  stop() {}
  abort() {}
}

class Recorder {
  static last: Recorder;
  state = "inactive";
  mimeType = "audio/webm;codecs=opus";
  ondataavailable: ((e: { data: Blob }) => void) | null = null;
  onstop: (() => void) | null = null;
  constructor() {
    Recorder.last = this;
  }
  start() {
    this.state = "recording";
  }
  stop() {
    this.state = "inactive";
    this.ondataavailable?.({ data: new Blob(["voix"], { type: "audio/webm" }) });
    this.onstop?.();
  }
}

const stream = { getTracks: () => [{ stop: vi.fn() }] };
const brave = (recorder = true) => ({
  webkitSpeechRecognition: BraveRecognition,
  ...(recorder ? { MediaRecorder: Recorder, navigator: { mediaDevices: { getUserMedia: async () => stream } } } : {}),
});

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

describe("P1: Brave, the recognition fails with « network »", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("the recording takes over and the transcription (Voxtral) gives the sentence", async () => {
    const sent: Blob[] = [];
    const { log, opts } = options(async (audio) => {
      sent.push(audio);
      return " pourquoi le cône ";
    });
    const l = listen(opts, brave());
    expect(l.kind).toBe("speech");
    await flush();
    expect(Recorder.last.state).toBe("recording"); // recording, never a dead microphone
    l.stop();
    await flush();
    expect(sent).toHaveLength(1);
    expect(sent[0].type).toBe("audio/webm");
    expect(log).toEqual(["text:", "text:…", "done:pourquoi le cône"]);
  });

  it("each new listening takes over again (the student is never left without an answer)", async () => {
    for (let i = 0; i < 2; i++) {
      const { log, opts } = options(async () => "oui");
      const l = listen(opts, brave());
      await flush();
      l.stop();
      await flush();
      expect(log.at(-1)).toBe("done:oui");
    }
  });

  it("a transcription that fails, or no recorder: the error is said", async () => {
    const failing = options(async () => Promise.reject(new Error("503")));
    const l = listen(failing.opts, brave());
    await flush();
    l.stop();
    await flush();
    expect(failing.log.at(-1)).toBe(`error:${MIC_FAILED}`);
    const none = options(async () => "x");
    listen(none.opts, brave(false));
    await flush();
    expect(none.log).toEqual([`error:${MIC_FAILED}`]);
  });

  it("the continuous listening reports the error instead of a 60 s recording (S13y)", async () => {
    const { log, opts } = options(async () => "x", { noFallback: true });
    listen(opts, brave());
    await flush();
    expect(log).toEqual([`error:${MIC_FAILED}`]);
  });
});
