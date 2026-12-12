// STT2: Chrome's own recognition, the final text taken on our silence (speech.ts).
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { OralTimes, postOralTimes, postOralTrace } from "./oral";
import { ORDER_OPEN_MS } from "./orders";
import { EARLY_GRACE_MS, EARLY_NEUTRAL_MS, EARLY_SILENCE_MS, earlyEnd, listen, orderLike, WORDS_LAG_MS, type ListenOptions, type Recognition } from "./speech";

class SlowRecognition implements Recognition {
  static last: SlowRecognition;
  lang = "";
  continuous = false;
  interimResults = false;
  onresult: Recognition["onresult"] = null;
  onerror: Recognition["onerror"] = null;
  onend: Recognition["onend"] = null;
  stops = 0;
  aborts = 0;
  constructor() {
    SlowRecognition.last = this;
  }
  start() {}
  stop() {
    this.stops++; // Chrome: its final result, then `end`, some time later
  }
  abort() {
    this.aborts++;
    this.onend?.();
  }
  hear(text: string, isFinal: boolean) {
    this.onresult?.({ resultIndex: 0, results: [{ isFinal, 0: { transcript: text } }] });
  }
}

// the microphone track: its level, set by the test
let loud = false;
class FakeContext {
  sampleRate = 48000;
  resume = async () => undefined;
  close = async () => undefined;
  createAnalyser() {
    return {
      fftSize: 0,
      getFloatTimeDomainData: (buf: Float32Array) => buf.fill(loud ? 0.2 : 0.001),
    };
  }
  createMediaStreamSource() {
    return { connect: () => undefined };
  }
}
class FakeStream {
  constructor(public tracks: unknown[]) {}
}

const chrome = () => ({ SpeechRecognition: SlowRecognition, AudioContext: FakeContext, MediaStream: FakeStream }) as never;

function options(extra: Partial<ListenOptions> = {}) {
  const log: string[] = [];
  const opts: ListenOptions = {
    onText: (t, provisional) => void log.push(`${provisional ? "prov" : "text"}:${t}`),
    onDone: (t, auto, how) => void log.push(`done:${t}:${auto ? "auto" : "click"}:${how}`),
    onError: (m) => void log.push(`error:${m}`),
    transcribe: async () => "",
    track: { kind: "audio" },
    ...extra,
  };
  return { log, opts };
}

/** The student speaks (the words come with the voice), then is silent. */
function speak(rec: SlowRecognition, words: string, final = false) {
  loud = true;
  vi.advanceTimersByTime(300);
  rec.hear(words, final);
  vi.advanceTimersByTime(100);
  loud = false;
}
const done = (log: string[]) => log.filter((x) => x.startsWith("done"));

describe("STT2: the final text on our silence (Chrome)", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    loud = false;
  });
  afterEach(() => vi.useRealTimers());

  it("provisional words + 0.6 s of silence: taken as final, without waiting for Chrome", () => {
    const { log, opts } = options();
    listen(opts, chrome());
    const rec = SlowRecognition.last;
    speak(rec, "c'est quoi la dérivée de x carré");
    vi.advanceTimersByTime(EARLY_SILENCE_MS - 100);
    expect(done(log)).toEqual([]);
    vi.advanceTimersByTime(100);
    expect(rec.stops).toBe(1); // Chrome asked for its final result at once
    expect(done(log)).toEqual([]); // the grace: the final result may still come
    vi.advanceTimersByTime(EARLY_GRACE_MS);
    expect(done(log)).toEqual(["done:c'est quoi la dérivée de x carré:auto:anticipe"]);
    // the final result after the send: ignored
    rec.hear("c'est quoi la dérivée de x carré ?", true);
    rec.onend?.();
    expect(done(log)).toHaveLength(1);
  });

  it("the final result within the grace replaces the provisional words before the send", () => {
    const { log, opts } = options();
    listen(opts, chrome());
    const rec = SlowRecognition.last;
    speak(rec, "pourquoi on multiplie par");
    speak(rec, "pourquoi on multiplie par deux");
    vi.advanceTimersByTime(EARLY_SILENCE_MS);
    expect(rec.stops).toBe(1);
    vi.advanceTimersByTime(EARLY_GRACE_MS - 50);
    rec.hear("pourquoi on multiplie par deux x", true);
    expect(done(log)).toEqual(["done:pourquoi on multiplie par deux x:auto:remplace"]);
    rec.onend?.();
    expect(done(log)).toHaveLength(1);
  });

  it("a sentence that visibly goes on (« … et ») is not cut at 0.6 s", () => {
    const { log, opts } = options({ endMs: () => 2000 });
    listen(opts, chrome());
    const rec = SlowRecognition.last;
    speak(rec, "je dérive la fonction et");
    vi.advanceTimersByTime(1500);
    expect(rec.stops).toBe(0);
    expect(done(log)).toEqual([]);
    // he goes on: nothing was sent
    speak(rec, "je dérive la fonction et je trouve deux x");
    vi.advanceTimersByTime(EARLY_NEUTRAL_MS + EARLY_GRACE_MS);
    expect(done(log)).toEqual(["done:je dérive la fonction et je trouve deux x:auto:anticipe"]);
  });

  it("nothing says either way: 1 s, a pause of 0.75 s is not an end; « j'ai pas compris » opens a sentence", () => {
    const { log, opts } = options();
    listen(opts, chrome());
    const rec = SlowRecognition.last;
    speak(rec, "la hauteur monte");
    vi.advanceTimersByTime(750);
    expect(rec.stops).toBe(0);
    speak(rec, "la hauteur monte moins vite");
    vi.advanceTimersByTime(EARLY_NEUTRAL_MS + EARLY_GRACE_MS);
    expect(done(log)).toEqual(["done:la hauteur monte moins vite:auto:anticipe"]);
    expect(earlyEnd("j'ai pas compris", EARLY_NEUTRAL_MS, 2000)).toBeNull(); // S13x: an opener
    expect(earlyEnd("j'ai pas compris", 2000, 2000)).toBe("take");
  });

  it("words that come late after the voice: the silence counts from them (less the recognition's lag)", () => {
    const { log, opts } = options();
    listen(opts, chrome());
    const rec = SlowRecognition.last;
    loud = true;
    vi.advanceTimersByTime(200);
    loud = false;
    vi.advanceTimersByTime(2000); // the track silent long before the words
    rec.hear("la hauteur monte", false);
    vi.advanceTimersByTime(800);
    expect(rec.stops).toBe(0);
    vi.advanceTimersByTime(EARLY_NEUTRAL_MS - WORDS_LAG_MS - 800 + 50);
    expect(rec.stops).toBe(1);
    vi.advanceTimersByTime(EARLY_GRACE_MS);
    expect(done(log)).toEqual(["done:la hauteur monte:auto:anticipe"]);
  });

  it("an open sentence still ends on our silence, after its own wait", () => {
    const { log, opts } = options({ endMs: () => 2000, silenceMs: 99_999 });
    listen(opts, chrome());
    speak(SlowRecognition.last, "c'est parce que");
    vi.advanceTimersByTime(2000 + EARLY_GRACE_MS);
    expect(done(log)).toEqual(["done:c'est parce que:auto:anticipe"]);
  });

  it("R19: a direct order goes on the stable text (Chrome's final), never on provisional words", () => {
    const { log, opts } = options();
    listen(opts, chrome());
    const rec = SlowRecognition.last;
    speak(rec, "retourne à l'étape");
    vi.advanceTimersByTime(EARLY_SILENCE_MS + EARLY_GRACE_MS + 500);
    expect(rec.stops).toBe(0); // R33: an order not finished waits for its end (2 s of silence)
    vi.advanceTimersByTime(ORDER_OPEN_MS);
    expect(rec.stops).toBe(1); // then the final result asked for at once
    expect(done(log)).toEqual([]); // never « retourne à l'étape » alone
    rec.hear("retourne à l'étape deux", true);
    expect(done(log)).toEqual(["done:retourne à l'étape deux:auto:definitif"]);
  });

  it("final words already (no provisional part): sent at once on the silence", () => {
    const { log, opts } = options();
    listen(opts, chrome());
    speak(SlowRecognition.last, "douze", true);
    vi.advanceTimersByTime(EARLY_SILENCE_MS);
    expect(done(log)).toEqual(["done:douze:auto:anticipe"]);
  });

  it("no voice heard on the track, or words still changing: nothing taken early", () => {
    const { log, opts } = options({ silenceMs: 99_999, endMs: () => 99_999 });
    listen(opts, chrome());
    const rec = SlowRecognition.last;
    rec.hear("bonjour", false); // words, but no voice on our track (another capture)
    vi.advanceTimersByTime(3000);
    expect(done(log)).toEqual([]);
    // a voice, then quiet on the track while the words keep coming (a soft voice)
    loud = true;
    vi.advanceTimersByTime(100);
    loud = false;
    for (let i = 0; i < 10; i++) {
      rec.hear(`bonjour ${"a ".repeat(i + 1)}`.trim(), false);
      vi.advanceTimersByTime(200);
    }
    expect(done(log)).toEqual([]);
  });

  it("without our track (or without auto send): as before, the recognition's end", () => {
    const { log, opts } = options({ track: undefined });
    listen(opts, chrome());
    const rec = SlowRecognition.last;
    speak(rec, "la hauteur");
    vi.advanceTimersByTime(1000);
    expect(rec.stops).toBe(0);
    vi.advanceTimersByTime(1000);
    expect(rec.stops).toBe(1); // the old silence timer (1.5 s after the last result)
    rec.hear("la hauteur", true);
    rec.onend?.();
    expect(done(log)).toEqual(["done:la hauteur:auto:definitif"]);
  });

  it("the bar closing during the grace sends nothing", () => {
    const { log, opts } = options();
    const l = listen(opts, chrome());
    speak(SlowRecognition.last, "trois");
    vi.advanceTimersByTime(EARLY_SILENCE_MS);
    l.cancel();
    vi.advanceTimersByTime(EARLY_GRACE_MS);
    expect(done(log)).toEqual([]);
  });

  it("the rules, pure", () => {
    expect(orderLike("pause")).toBe(true);
    expect(orderLike("retourne à l'étape")).toBe(true);
    expect(orderLike("passe à l'étape")).toBe(true);
    expect(orderLike("efface le")).toBe(true);
    expect(orderLike("la dérivée de x carré")).toBe(false);
    expect(earlyEnd("", 5000, 2000)).toBeNull();
    expect(earlyEnd("douze", EARLY_SILENCE_MS - 50, 2000)).toBeNull();
    expect(earlyEnd("douze", EARLY_SILENCE_MS, 2000)).toBe("take");
    expect(earlyEnd("la hauteur monte", EARLY_SILENCE_MS, 2000)).toBeNull(); // neutral: 1 s
    expect(earlyEnd("la hauteur monte", EARLY_SILENCE_MS, 2000, true)).toBe("take"); // final already
    expect(earlyEnd("la hauteur monte", EARLY_NEUTRAL_MS, 2000)).toBe("take");
    expect(earlyEnd("deux x et", EARLY_SILENCE_MS, 2000)).toBeNull();
    expect(earlyEnd("deux x et", 2000, 2000)).toBe("take");
    expect(earlyEnd("stop", EARLY_SILENCE_MS, 2000)).toBe("order");
  });
});

describe("STT2: how the final text was decided, sent with the times (/cout)", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("`fin_texte` goes with the times, never with the trace's times", () => {
    let now = 1000;
    const times = new OralTimes(() => now);
    times.begin(400, "anticipe");
    now = 1500;
    times.mark("decision");
    const r = times.finish()!;
    expect(r).toMatchObject({ texte_final: 600, decision: 1100, fin_texte: "anticipe" });
    const bodies: Record<string, unknown>[] = [];
    const f = (async (_url: string, init: { body: string }) => {
      bodies.push(JSON.parse(init.body));
      return new Response(null, { status: 204 });
    }) as unknown as typeof fetch;
    postOralTimes("s", r, f);
    postOralTrace("s", r, null, 0, f);
    vi.advanceTimersByTime(1);
    expect(bodies[0]).toMatchObject({ fin_texte: "anticipe", texte_final: 600 });
    expect(bodies[1].temps).toEqual({ texte_final: 600, decision: 1100 });
    times.begin(0);
    expect(times.finish()).not.toHaveProperty("fin_texte");
  });
});
