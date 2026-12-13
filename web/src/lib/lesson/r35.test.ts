// R35 (essai du 13/12 à 19 h): an explanation with its form stays a notion (point 1); with the
// voice on, a question of Gribou is never only written (point 6).
import { describe, expect, it } from "vitest";

import { guessMode, withoutForm } from "@/lib/home/mode";

import { askQuestion, type Said } from "./gribou";

describe("R35 (1): « avec des schémas » is the form of an explanation", () => {
  it.each([
    "explique le RAG avec des schémas",
    "Explique-moi le fonctionnement du RAG en dessinant",
    "explique le RAG, trace des schémas",
    "le lien entre finance quantitative et data science avec des schémas",
  ])("%s → notion", (text) => expect(guessMode(text)).toBe("notion"));
  it("an exercise stays an exercise", () => expect(guessMode("Résous 2x + 3 = 7 avec un schéma")).toBe("exercise"));
  it("the form is taken out", () => expect(withoutForm("Explique le RAG avec des schémas")).toBe("explique le rag"));
});

describe("R35 (6): a question of Gribou is said when the voice is on", () => {
  const Q: Said = { text: "Que vaut la pente ?", url: "/q.wav", duration: 2, words: null };
  const run = (ready: Promise<Said | null>, voiced: boolean, again?: () => Promise<Said | null>) => {
    const said: string[] = [];
    const how = askQuestion(ready, {
      entry: async () => void said.push("entree"),
      usable: (s) => !!s?.url,
      gribou: async (s) => void said.push(`gribou:${s.url}`),
      written: async () => void said.push("ecrit"),
      wait: (ms) => new Promise((r) => setTimeout(r, Math.min(ms, 30))),
      voiced: () => voiced,
      waiting: () => void said.push("attente"),
      again,
    });
    return how.then((w) => ({ w, said }));
  };

  it("late: awaited (written meanwhile), then said by Gribou", async () => {
    const late = new Promise<Said>((r) => setTimeout(() => r(Q), 5));
    const { w, said } = await run(late, true);
    expect(w).toBe("gribou");
    expect(said).toEqual(["entree", "attente", "gribou:/q.wav"]);
  });

  it("failed: asked again in the tutor's voice", async () => {
    const { w, said } = await run(Promise.resolve(null), true, async () => ({ ...Q, url: "/t.wav" }));
    expect(w).toBe("gribou");
    expect(said).toEqual(["entree", "attente", "gribou:/t.wav"]);
  });

  it("no sound anywhere: written, only then", async () => {
    const { w, said } = await run(Promise.resolve(null), true, async () => null);
    expect(w).toBe("ecrit");
    expect(said).toEqual(["entree", "attente", "ecrit"]);
  });

  it("voice off: written at once, as before", async () => {
    const { w, said } = await run(Promise.resolve(null), false, async () => Q);
    expect(w).toBe("ecrit");
    expect(said).toEqual(["entree", "ecrit"]);
  });
});
