import { describe, expect, it } from "vitest";
import { isEcho, longestRun, speechEndMs, SPEECH_END_LONG_MS } from "./interrupt";
import { SpokenLog, studentFilter } from "./spoken";

const TUTOR = "Le filtre fait trois sur trois : il glisse sur l'image, et le cône s'élargit vers le haut.";

describe("S13y: an echo is a run of words in the tutor's order, never a common word alone", () => {
  it("longestRun: consecutive words found as consecutive words", () => {
    expect(longestRun(["a", "b", "c", "x"], ["z", "a", "b", "c", "d"])).toBe(3);
    expect(longestRun(["a", "x", "b"], ["a", "b"])).toBe(1);
    expect(longestRun([], ["a"])).toBe(0);
  });

  it("a question that reuses one or two words of the tutor is the student's", () => {
    for (const q of ["Attends, pourquoi le cône ?", "pourquoi le cône", "c'est quoi le filtre", "le cône il sert à quoi", "attends le filtre et le cône c'est pareil"]) {
      expect(isEcho(q, TUTOR), q).toBe(false);
    }
  });

  it("three consecutive words of the tutor, or a short transcript that is only its words, are an echo", () => {
    expect(isEcho("le filtre fait trois sur trois", TUTOR)).toBe(true);
    expect(isEcho("il glisse sur l'image", TUTOR)).toBe(true);
    expect(isEcho("le cône", TUTOR)).toBe(true);
    expect(isEcho("filtre", TUTOR)).toBe(true);
  });

  it("the sentence of the trial is heard whole, with its pause after « compris »", () => {
    const log = new SpokenLog(() => 0);
    log.start(TUTOR);
    const mine = studentFilter(log);
    expect(speechEndMs("j'ai pas compris")).toBe(SPEECH_END_LONG_MS); // the pause does not end it
    const whole = "j'ai pas compris pourquoi le filtre fait trois sur trois et pas cinq sur cinq";
    expect(mine("j'ai pas compris")).toBe("j'ai pas compris");
    expect(mine(whole)).toBe(whole);
  });
});

describe("S13y: one echo filter for every path of the microphone", () => {
  it("the correction heard back is never the student's answer; what he says after it is", () => {
    const log = new SpokenLog(() => 0);
    const correction = "Presque. Regarde bien le rayon : il est divisé par deux, pas la hauteur.";
    log.start(correction);
    const echoes: string[] = [];
    const mine = studentFilter(log, () => "", (w) => echoes.push(w));
    expect(mine("presque regarde bien")).toBe("");
    expect(mine("presque regarde bien le rayon il est divisé par deux")).toBe("");
    expect(echoes.length).toBeGreaterThan(0);
    expect(mine("presque regarde bien le rayon il est divisé par deux douze centimètres")).toBe("douze centimètres");
  });

  it("a new recognition starts from nothing", () => {
    const log = new SpokenLog(() => 0);
    log.start("On regarde le cône.");
    const mine = studentFilter(log);
    expect(mine("on regarde le cône")).toBe("");
    expect(mine("douze")).toBe("douze"); // the transcript started again
  });
});

import { beforeEach } from "vitest";
import { EarlyAnswer, EARLY_MAX_DROPS } from "./early";
import { listen, recognitionOnTrack, resetTrackRefused, type Recognition } from "./speech";

class FakeRec implements Recognition {
  static last: FakeRec | null = null;
  static throwOnTrack = false;
  lang = "";
  continuous = false;
  interimResults = false;
  onresult: Recognition["onresult"] = null;
  onerror: Recognition["onerror"] = null;
  onend: Recognition["onend"] = null;
  startedWith: unknown[] = [];
  start(track?: unknown): void {
    if (track && FakeRec.throwOnTrack) throw new Error("no track here");
    this.startedWith.push(track ?? null);
    FakeRec.last = this;
  }
  stop(): void {
    this.onend?.();
  }
  abort(): void {
    this.onend?.();
  }
}

describe("S13y: the recognition listens to our own microphone track", () => {
  const TRACK = { kind: "audio", readyState: "live" };
  const win = (recorder = false) => ({
    SpeechRecognition: FakeRec,
    ...(recorder ? { MediaRecorder: class {}, navigator: { mediaDevices: { getUserMedia: () => new Promise(() => undefined) } } } : {}),
  });
  const opts = (over: Partial<Parameters<typeof listen>[0]> = {}) => ({
    onText: () => undefined, onDone: () => undefined, onError: () => undefined, transcribe: () => Promise.resolve(""), ...over,
  });
  beforeEach(() => {
    resetTrackRefused();
    FakeRec.throwOnTrack = false;
  });

  it("our track (echo cancellation) is given to start()", () => {
    listen(opts({ track: TRACK }), win() as never);
    expect(FakeRec.last!.startedWith).toEqual([TRACK]);
  });

  it("a browser that refuses the track: its own capture, at once and from then on", () => {
    FakeRec.throwOnTrack = true;
    const errors: string[] = [];
    listen(opts({ track: TRACK, onError: (m) => errors.push(m) }), win() as never);
    expect(FakeRec.last!.startedWith).toEqual([null]);
    expect(errors).toEqual([]);
    expect(recognitionOnTrack()).toBe(false);
    FakeRec.throwOnTrack = false;
    listen(opts({ track: TRACK }), win() as never);
    expect(FakeRec.last!.startedWith).toEqual([null]);
  });

  it("an error before any result with our track: the next recognition opens its own capture", () => {
    const errors: string[] = [];
    listen(opts({ track: TRACK, noFallback: true, onError: (m) => errors.push(m) }), win() as never);
    FakeRec.last!.onerror?.({ error: "audio-capture" });
    expect(errors.length).toBe(1);
    expect(recognitionOnTrack()).toBe(false);
  });

  it("the continuous listening never falls back to a recording: the error is reported (and retried)", () => {
    const errors: string[] = [];
    const got = listen(opts({ noFallback: true, onError: (m) => errors.push(m) }), win(true) as never);
    FakeRec.last!.onerror?.({ error: "network" });
    expect(errors.length).toBe(1); // was: a 60 s recording started, the listening looked dead
    expect(got.kind).toBe("speech");
  });

  it("a result after the end is for nobody", () => {
    const texts: string[] = [];
    listen(opts({ onText: (t) => texts.push(t) }), win() as never);
    const rec = FakeRec.last!;
    rec.stop();
    rec.onresult?.({ resultIndex: 0, results: [{ isFinal: false, 0: { transcript: "trop tard" } }] });
    expect(texts).toEqual([]);
  });
});

describe("S13y: answers prepared then thrown away", () => {
  it("at most EARLY_MAX_DROPS for one question, each told to the API; it starts again at the next question", () => {
    const pending: (() => void)[] = [];
    const timers = { set: (f: () => void) => pending.push(f), clear: () => undefined };
    const thrown: string[] = [];
    const early = new EarlyAnswer((text) => text, timers, 0, (v) => thrown.push(v));
    const settle = () => pending.splice(0).forEach((f) => f());
    let said = "pourquoi";
    for (let i = 0; i < EARLY_MAX_DROPS + 2; i++) {
      early.heard(said);
      settle();
      said += ` mot${i}`;
    }
    expect(early.calls).toBe(EARLY_MAX_DROPS); // no more is prepared
    expect(thrown.length).toBe(EARLY_MAX_DROPS);
    expect(early.take(said)).toBeNull();
    early.heard("une autre question");
    settle();
    expect(early.calls).toBe(EARLY_MAX_DROPS + 1);
    expect(early.take("une autre question")).toBe("une autre question");
  });
});
