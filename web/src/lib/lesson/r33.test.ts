// R33 (trial of 12/12 17 h 45): orders cut by the recognition wait for their end; the lesson
// never pauses unless the student asks it.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { afterHand, planVerdict } from "./answer-flow";
import { GribouPicker, moodOf, readGribou, withGribou } from "./gribou";
import { GRIBOU_FALLBACK } from "./reaction";
import { speechEnd } from "./endpoint";
import { completeOrder, matchOrder, ORDER_OPEN_MS, orderOpen } from "./orders";
import { holdOnlyAsked, pauseAsked, pauseCardShown } from "./pause";
import { earlyEnd, EARLY_GRACE_MS, EARLY_SILENCE_MS, listen, orderLike, type ListenOptions, type Recognition } from "./speech";

class SlowRecognition implements Recognition {
  static last: SlowRecognition;
  lang = "";
  continuous = false;
  interimResults = false;
  onresult: Recognition["onresult"] = null;
  onerror: Recognition["onerror"] = null;
  onend: Recognition["onend"] = null;
  stops = 0;
  constructor() {
    SlowRecognition.last = this;
  }
  start() {}
  stop() {
    this.stops++;
  }
  abort() {
    this.onend?.();
  }
  hear(text: string, isFinal: boolean) {
    this.onresult?.({ resultIndex: 0, results: [{ isFinal, 0: { transcript: text } }] });
  }
}
let loud = false;
class FakeContext {
  resume = async () => undefined;
  close = async () => undefined;
  createAnalyser() {
    return { fftSize: 0, getFloatTimeDomainData: (buf: Float32Array) => buf.fill(loud ? 0.2 : 0.001) };
  }
  createMediaStreamSource() {
    return { connect: () => undefined };
  }
}
class FakeStream {
  constructor(public tracks: unknown[]) {}
}
const chrome = () => ({ SpeechRecognition: SlowRecognition, AudioContext: FakeContext, MediaStream: FakeStream }) as never;
function options() {
  const log: string[] = [];
  const opts: ListenOptions = {
    onText: () => undefined,
    onDone: (t) => void log.push(t),
    onError: (m) => void log.push(`error:${m}`),
    transcribe: async () => "",
    track: { kind: "audio" },
    // as the lesson: speechEnd decides the wait
    endMs: (heard, final) => speechEnd(heard, { final }).ms,
  };
  return { log, opts };
}
function speak(rec: SlowRecognition, words: string, final = false) {
  loud = true;
  vi.advanceTimersByTime(300);
  rec.hear(words, final);
  vi.advanceTimersByTime(100);
  loud = false;
}

describe("R33: an order to move not finished", () => {
  it("is recognised, a whole order or a described one is not", () => {
    for (const t of ["retourne à", "Retourne à l'étape", "reviens", "reviens à l'étape numéro", "passe à", "va à", "on retourne à la", "retourne là où", "Revenir à l'étape"])
      expect(orderOpen(t), t).toBe(true);
    for (const t of [
      "retourne à l'étape un", "retourne à l'étape 3", "recommence", "passe à la suite", "reviens à la précédente",
      "retourne là où tu parlais de la pente", "reviens à l'exemple avec x²", "la dérivée de x", "", "pause",
    ])
      expect(orderOpen(t), t).toBe(false);
    expect(orderLike("retourne à")).toBe(true);
    expect(orderLike("reviens")).toBe(true);
  });

  it("waits ORDER_OPEN_MS of silence (never the 0.6 or 1 s of STT2), then asks the stable text", () => {
    expect(earlyEnd("retourne à", EARLY_SILENCE_MS, 1300)).toBeNull();
    expect(earlyEnd("retourne à l'étape", 1500, 1300)).toBeNull();
    expect(earlyEnd("retourne à l'étape", ORDER_OPEN_MS, 1300)).toBe("order");
    expect(speechEnd("retourne à l'étape").ms).toBeGreaterThanOrEqual(ORDER_OPEN_MS);
    expect(speechEnd("retourne à l'étape", { final: true, answer: true }).ms).toBeGreaterThanOrEqual(ORDER_OPEN_MS);
    expect(speechEnd("retourne à l'étape un", { final: true }).ms).toBeLessThan(ORDER_OPEN_MS);
  });

  describe("in the recognition (Chrome)", () => {
    beforeEach(() => {
      vi.useFakeTimers();
      loud = false;
    });
    afterEach(() => vi.useRealTimers());

    it("« retourne à » … 1.2 s … « l'étape un »: one sentence, the whole order", () => {
      const { log, opts } = options();
      listen(opts, chrome());
      const rec = SlowRecognition.last;
      speak(rec, "retourne à");
      vi.advanceTimersByTime(1200); // the student looks for his words: trial, turn 3
      expect(rec.stops).toBe(0);
      expect(log).toEqual([]);
      speak(rec, "retourne à l'étape un");
      vi.advanceTimersByTime(EARLY_SILENCE_MS + EARLY_GRACE_MS + 400);
      expect(rec.stops).toBe(1); // a whole order: its final result asked for
      expect(log).toEqual([]); // never the provisional words
      rec.hear("retourne à l'étape un", true);
      expect(log).toEqual(["retourne à l'étape un"]);
    });

    it("« retourne à l'étape » then silence: sent only after 2 s, on the final text", () => {
      const { log, opts } = options();
      listen(opts, chrome());
      const rec = SlowRecognition.last;
      speak(rec, "retourne à l'étape");
      vi.advanceTimersByTime(ORDER_OPEN_MS - 200);
      expect(rec.stops).toBe(0);
      vi.advanceTimersByTime(400);
      expect(rec.stops).toBe(1);
      expect(log).toEqual([]);
      rec.hear("retourne à l'étape", true);
      expect(log).toEqual(["retourne à l'étape"]); // the lesson then asks « Quelle étape ? »
    });

    it("without our track: Chrome's own silence timer waits as long", () => {
      const { log, opts } = options();
      listen({ ...opts, track: undefined }, chrome());
      const rec = SlowRecognition.last;
      rec.hear("passe à", false);
      vi.advanceTimersByTime(ORDER_OPEN_MS - 100);
      expect(rec.stops).toBe(0);
      vi.advanceTimersByTime(200);
      expect(rec.stops).toBe(1);
      expect(log).toEqual([]);
    });
  });

  it("the reply to « Quelle étape ? » completes the order", () => {
    expect(completeOrder("retourne à l'étape", "trois")).toBe("retourne à l'étape trois");
    expect(matchOrder(completeOrder("retourne à", "3"))).toMatchObject({ ordre: "etape", etape: 3 });
    expect(matchOrder(completeOrder("retourne à l'étape", "l'étape 2"))).toMatchObject({ ordre: "etape", etape: 2 });
    expect(matchOrder(completeOrder("reviens à", "la précédente"))).toMatchObject({ ordre: "precedente" });
    expect(completeOrder("retourne à", "retourne à l'étape une")).toBe("retourne à l'étape une");
    // a description: the whole sentence goes to the tutor (it finds the step in the plan)
    expect(completeOrder("retourne à", "là où tu parlais de la pente")).toBe("retourne à là où tu parlais de la pente");
    expect(orderOpen(completeOrder("retourne à", "là où tu parlais de la pente"))).toBe(false);
  });
});

describe("R33: never a pause the student did not ask for", () => {
  it("the words that ask to wait", () => {
    for (const t of ["Attends", "pause", "stop", "Arrête-toi", "une seconde", "attends, je note", "laisse-moi réfléchir"]) expect(pauseAsked(t), t).toBe(true);
    for (const t of ["retourne à l'étape", "j'ai pas compris", "c'est quoi la pente ?", "", "réponds-moi"]) expect(pauseAsked(t), t).toBe(false);
  });

  it("a failed, not understood or asked-again answer resumes; a question asked waits; a pause asked stays", () => {
    const fault = { text: "Je n'ai pas pu te répondre", voiceUrl: null, hold: true };
    expect(holdOnlyAsked(fault, "retourne à l'étape").hold).toBe(false);
    expect(afterHand(false, holdOnlyAsked(fault, "c'est quoi ?"))).toBe("resume");
    const asked = { text: "Quelle étape ?", voiceUrl: null, hold: true, asks: true };
    expect(afterHand(false, holdOnlyAsked(asked, "retourne à"))).toBe("await"); // waits his reply, the box open
    const wait = { text: "", voiceUrl: null, hold: true };
    expect(afterHand(false, holdOnlyAsked(wait, "attends"))).toBe("pause");
    expect(holdOnlyAsked({ text: "", voiceUrl: null, hold: true, leaves: true }, "le chapitre 2").hold).toBe(true); // another board opens
    const plain: { text: string; hold?: boolean } = { text: "" };
    expect(holdOnlyAsked(plain, "stop").hold).toBeUndefined();
  });

  it("the « Petite pause » card: only for a pause, never while a reply is awaited", () => {
    const base = { cahier: true, started: true, paused: true, follow: true, barOpen: false, panel: false, waiting: false, stopped: false, fullNotebook: false, touring: false, hand: "", asking: false, pending: "" };
    expect(pauseCardShown(base)).toBe(true); // the pause asked (button, « attends »)
    expect(pauseCardShown({ ...base, hand: "open", barOpen: true })).toBe(false); // « Quelle étape ? »
  });
});

describe("R33 (trial of 12/12 18 h 24): « je sais pas » is never an error", () => {
  it("Gribou's reaction is neutral (« sais_pas »), never presque/faux/juste; the hint follows", () => {
    const j = { type: "verdict" as const, verdict: "faux" as const, sais_pas: true };
    const plan = withGribou(planVerdict(j), j.verdict, j.sais_pas);
    expect(plan.gribou).toBe("sais_pas");
    expect(plan.next).toBe("hint"); // the hint first
    expect(moodOf("sais_pas")).toBe(""); // not puzzled
    expect(GRIBOU_FALLBACK.sais_pas).toBe("Pas de souci.");
    // the 2nd time: the answer explained, Gribou neutral again
    const second = withGribou(planVerdict({ ...j, fin: true }, { presque: 0, faux: 1 }), "faux", true);
    expect(second).toMatchObject({ gribou: "sais_pas", next: "solution" });
    // a real wrong answer keeps its reaction
    expect(withGribou(planVerdict({ type: "verdict", verdict: "faux" }), "faux").gribou).toBe("faux");
  });

  it("its cached phrases are picked by `sais_pas.<i>` (`/voix/gribou/dire/sais_pas.0`)", () => {
    const info = readGribou({ entree: 2, reactions: { juste: 6, presque: 6, faux: 6, hors_sujet: 6, sais_pas: 6 } })!;
    expect(new GribouPicker(info, () => 0).reaction("sais_pas")).toBe("sais_pas.0");
    // an API before R33 (no « sais_pas »): no key, the fallback text is read
    expect(new GribouPicker(readGribou({ entree: 2, reactions: { faux: 6 } })!, () => 0).reaction("sais_pas")).toBeNull();
  });
});
