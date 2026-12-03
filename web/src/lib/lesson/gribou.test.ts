import { describe, expect, it } from "vitest";

import { planVerdict, runAfterAnswer, runVerdict, type Judged } from "./answer-flow";
import { GribouPicker, gribouAsks, moodOf, readGribou, saidWords, Speaker, withGribou } from "./gribou";
import { DEFAULT_SETTINGS, sanitizeSettings } from "./settings";

const INFO = readGribou({ voice: "x", entree: 12, reactions: { juste: 6, presque: 6, faux: 6, hors_sujet: 6 } })!;

describe("S12b: Gribou asks the questions", () => {
  it("reads its info with care", () => {
    expect(INFO.entree).toBe(12);
    expect(readGribou(null)).toBeNull();
    expect(readGribou({ entree: 0, reactions: {} })).toBeNull();
    expect(readGribou({ entree: 3, reactions: { juste: "a" } })!.reactions.juste).toBe(0);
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
    expect(new GribouPicker({ entree: 1, reactions: { juste: 0, presque: 0, faux: 0, hors_sujet: 0 } }).reaction("juste")).toBeNull();
  });

  it("Gribou reacts, then the tutor says only what is missing or the solution", () => {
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

  it("the flow: Gribou's reaction, the tutor's sentence, then on", async () => {
    const said: string[] = [];
    const j: Judged = { type: "verdict", verdict: "presque", missing: "l'unité", relance: "Il manque l'unité.", voice: { url: "/api/voix/lecon/a.mp3" } };
    const plan = withGribou(planVerdict(j), "presque");
    const next = await runVerdict(plan, {
      gribou: async (v) => void said.push(`gribou:${v}`),
      say: async (s) => void said.push(`tuteur:${s}`),
      play: async (u) => void said.push(`tuteur:${u}`),
      wait: async () => undefined,
      alive: () => true,
      hint: () => said.push("indice"),
      go: (s) => void said.push(`go:${s}`),
    });
    expect(next).toBe("retry");
    expect(said).toEqual(["gribou:presque", "tuteur:/api/voix/lecon/a.mp3"]);
  });

  it("setting off: the tutor reacts as in S12", async () => {
    const said: string[] = [];
    await runVerdict(planVerdict({ type: "verdict", verdict: "juste" }), {
      gribou: async (v) => void said.push(`gribou:${v}`),
      say: async (s) => void said.push(`tuteur:${s}`),
      play: async () => undefined,
      wait: async () => undefined,
      alive: () => true,
      hint: () => undefined,
      go: (s) => void said.push(`go:${s}`),
    });
    expect(said).toEqual(["tuteur:bonne", "go:false"]);
  });

  it("a clicked choice: Gribou reacts instead of the tutor", async () => {
    const said: string[] = [];
    const hooks = {
      say: async (s: string) => void said.push(`tuteur:${s}`),
      wait: async () => undefined,
      alive: () => true,
      go: (s: boolean) => void said.push(`go:${s}`),
    };
    await runAfterAnswer({ kind: "qcm", correct: false }, { ...hooks, gribou: async (v) => void said.push(`gribou:${v}`) });
    await runAfterAnswer({ kind: "qcm", correct: true }, hooks);
    expect(said).toEqual(["gribou:faux", "go:true", "tuteur:bonne", "go:false"]);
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
});
