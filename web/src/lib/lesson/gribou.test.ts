import { describe, expect, it } from "vitest";

import { planVerdict, runAfterAnswer, runVerdict, type Judged } from "./answer-flow";
import { askQuestion, GribouPicker, gribouAsks, moodOf, readGribou, readSaid, saidWords, Speaker, withGribou, wordsOf, type Said } from "./gribou";
import { DEFAULT_SETTINGS, sanitizeSettings } from "./settings";

const INFO = readGribou({ voice: "x", entree: 12, reactions: { juste: 6, presque: 6, faux: 6, hors_sujet: 6 } })!;

describe("S12b: Gribou asks the questions", () => {
  it("reads its info with care", () => {
    expect(INFO.entree).toBe(12);
    expect(readGribou(null)).toBeNull();
    expect(readGribou({ entree: 0 })).toBeNull();
    expect(readGribou({ entree: "3" })).toBeNull();
    expect(readGribou({ entree: 3, reactions: { juste: "a" } })!.reactions.juste).toBe(0);
    expect(readGribou({ entree: 3 })!.reactions.faux).toBe(0); // an older API: no reaction
  });

  it("asks only in Interactif with the setting on (on by default, kept)", () => {
    expect(gribouAsks("interactif", true)).toBe(true);
    expect(gribouAsks("interactif", false)).toBe(false);
    expect(gribouAsks("expose", true)).toBe(false);
    expect(gribouAsks(undefined, true)).toBe(false);
    expect(DEFAULT_SETTINGS.gribou).toBe(true);
    expect(sanitizeSettings({ gribou: false }).gribou).toBe(false);
    expect(sanitizeSettings({ gribou: "non" }).gribou).toBe(true);
  });

  it("never says the same opening phrase or reaction twice in a row", () => {
    let k = 0;
    const seq = [0, 0.99, 0.5, 0.01, 0.3];
    const pick = new GribouPicker(INFO, () => seq[k++ % seq.length]);
    const entries = Array.from({ length: 40 }, () => pick.entry());
    for (let i = 1; i < entries.length; i++) expect(entries[i]).not.toBe(entries[i - 1]);
    expect(entries.every((e) => /^entree\.\d+$/.test(e!))).toBe(true);
    const r = Array.from({ length: 20 }, () => pick.reaction("faux"));
    for (let i = 1; i < r.length; i++) expect(r[i]).not.toBe(r[i - 1]);
    expect(r.every((e) => /^faux\.[0-5]$/.test(e!))).toBe(true);
    expect(new GribouPicker(readGribou({ entree: 1 })!).reaction("juste")).toBeNull();
  });

  it("S13h: Gribou reacts, then the tutor says only the model's sentence or the solution", () => {
    const right = withGribou(planVerdict({ type: "verdict", verdict: "juste" }), "juste");
    expect(right.gribou).toBe("juste");
    expect(right.say).toBeNull(); // no second « Bravo » by the tutor
    const second = planVerdict({ type: "verdict", verdict: "faux" }, { presque: 0, faux: 1 });
    expect(withGribou(second, "faux").say).toBe("solution");
    const notJudged = planVerdict({ type: "verdict", verdict: null });
    expect(withGribou(notJudged, null)).toEqual(notJudged);
    expect(moodOf("juste")).toBe("happy");
    expect(moodOf("hors_sujet")).toBe("puzzled");
  });

  it("S13h: the flow: Gribou's reaction, the tutor's sentence, then on; a clicked choice too", async () => {
    const said: string[] = [];
    const j: Judged = { type: "verdict", verdict: "presque", missing: "l'unité", relance: "Il manque l'unité.", voice: { url: "/api/voix/lecon/a.mp3" } };
    const hooks = {
      gribou: async (v: string) => void said.push(`gribou:${v}`),
      say: async (s: string) => void said.push(`tuteur:${s}`),
      play: async (u: string) => void said.push(`tuteur:${u}`),
      wait: async () => undefined,
      alive: () => true,
      hint: () => void said.push("indice"),
      go: (s: boolean) => void said.push(`go:${s}`),
    };
    expect(await runVerdict(withGribou(planVerdict(j), "presque"), hooks)).toBe("retry");
    const good = withGribou(planVerdict({ type: "verdict", verdict: "juste" }), "juste");
    await runVerdict(good, hooks);
    await runAfterAnswer({ kind: "qcm", correct: false }, hooks);
    expect(said).toEqual(["gribou:presque", "tuteur:/api/voix/lecon/a.mp3", "gribou:juste", "go:false", "gribou:faux", "go:true"]);
  });

  it("setting off (no Gribou hook): the tutor reacts as in S12-S13d", async () => {
    const said: string[] = [];
    const j: Judged = { type: "verdict", verdict: "presque", missing: "l'unité", relance: "Il manque l'unité.", voice: { url: "/api/voix/lecon/a.mp3" } };
    const next = await runVerdict(planVerdict(j), {
      say: async (s) => void said.push(`tuteur:${s}`),
      play: async (u) => void said.push(`tuteur:${u}`),
      wait: async () => undefined,
      alive: () => true,
      hint: () => said.push("indice"),
      go: (s) => void said.push(`go:${s}`),
    });
    expect(next).toBe("retry");
    await runAfterAnswer({ kind: "qcm", correct: false }, {
      say: async (s) => void said.push(`tuteur:${s}`),
      wait: async () => undefined,
      alive: () => true,
      go: (s) => void said.push(`go:${s}`),
    });
    expect(said).toEqual(["tuteur:/api/voix/lecon/a.mp3", "tuteur:erreur", "go:true"]);
  });

  it("one Gribou phrase at a time: a new one ends the previous", async () => {
    const audio = { src: "", currentTime: 1.5, onended: null, onerror: null, play: () => Promise.resolve(), pause: () => undefined } as unknown as HTMLAudioElement;
    const sp = new Speaker(audio);
    const first = sp.play("/a.mp3");
    const second = sp.play("/b.mp3");
    expect(await first).toBe(false);
    (audio.onended as () => void)();
    expect(await second).toBe(true);
    expect(sp.time()).toBe(1.5);
  });

  it("karaoke of its subtitle", () => {
    const words = [{ word: "Trop", start: 0, end: 0.3 }, { word: "fort", start: 0.35, end: 0.7 }];
    expect(saidWords(words, 0.1, "Trop fort")).toBe(1);
    expect(saidWords(words, 0.5, "Trop fort")).toBe(2);
    expect(saidWords(null, 0, "Trop fort !")).toBe(3);
  });

  it("S13h: its subtitle is estimated over the duration (Gemini gives no timings)", () => {
    const s = readSaid({ text: "Que vaut la pente ?", url: "/a.wav", duration: 2, words: null })!;
    const w = wordsOf(s)!;
    expect(w.map((x) => x.word)).toEqual(["Que", "vaut", "la", "pente ?"]);
    expect(w[0].start).toBe(0);
    expect(w[w.length - 1].end).toBeCloseTo(2, 1);
    expect(saidWords(w, 1, s.text)).toBeGreaterThan(1);
    expect(saidWords(w, 1, s.text)).toBeLessThan(4);
    expect(wordsOf({ ...s, duration: 0 })).toBeNull();
    expect(readSaid({ text: "" })).toBeNull();
  });
});

describe("S13h: Gribou's question made in advance", () => {
  const Q: Said = { text: "Que vaut la pente ?", url: "/q.wav", duration: 2, words: null };
  const run = (ready: Promise<Said | null>, waited: number[] = []) => {
    const said: string[] = [];
    const who = askQuestion(ready, {
      entry: async () => void said.push("entree"),
      usable: (s) => !!s?.url,
      gribou: async (s) => void said.push(`gribou:${s.text}`),
      tutor: async () => void said.push("tuteur"),
      wait: (ms) => {
        waited.push(ms);
        return new Promise((r) => setTimeout(r, 5));
      },
    });
    return who.then((w) => ({ w, said }));
  };

  it("ready before the opening phrase ends: Gribou says it at once", async () => {
    const waited: number[] = [];
    const { w, said } = await run(Promise.resolve(Q), waited);
    expect(w).toBe("gribou");
    expect(said).toEqual(["entree", "gribou:Que vaut la pente ?"]);
    expect(waited).toEqual([]); // no wait
  });

  it("a little late: waited for at most ≈ 3 s after the opening phrase", async () => {
    const waited: number[] = [];
    const late = new Promise<Said>((r) => setTimeout(() => r(Q), 1));
    const { w } = await run(late, waited);
    expect(w).toBe("gribou");
    expect(waited).toEqual([3000]);
  });

  it("too late, failed or without sound: the tutor says it (never a long silence)", async () => {
    const never = new Promise<Said | null>(() => undefined);
    expect((await run(never)).w).toBe("tuteur");
    expect((await run(Promise.reject(new Error("x")))).said).toEqual(["entree", "tuteur"]);
    expect((await run(Promise.resolve({ ...Q, url: null }))).w).toBe("tuteur");
  });
});
