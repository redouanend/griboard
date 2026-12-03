import { describe, expect, it } from "vitest";

import { planVerdict, runAfterAnswer, runVerdict, type Judged } from "./answer-flow";
import { GribouPicker, gribouAsks, readGribou, saidWords, Speaker } from "./gribou";
import { DEFAULT_SETTINGS, sanitizeSettings } from "./settings";

const INFO = readGribou({ voice: "x", entree: 12 })!;

describe("S12b: Gribou asks the questions", () => {
  it("reads its info with care", () => {
    expect(INFO.entree).toBe(12);
    expect(readGribou(null)).toBeNull();
    expect(readGribou({ entree: 0 })).toBeNull();
    expect(readGribou({ entree: "3" })).toBeNull();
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

  it("never says the same opening phrase twice in a row", () => {
    let k = 0;
    const seq = [0, 0.99, 0.5, 0.01, 0.3];
    const pick = new GribouPicker(INFO, () => seq[k++ % seq.length]);
    const entries = Array.from({ length: 40 }, () => pick.entry());
    for (let i = 1; i < entries.length; i++) expect(entries[i]).not.toBe(entries[i - 1]);
    expect(entries.every((e) => /^entree\.\d+$/.test(e!))).toBe(true);
  });

  it("S13d: Gribou no longer reacts: the tutor says the relance, a clicked choice too", async () => {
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
});
