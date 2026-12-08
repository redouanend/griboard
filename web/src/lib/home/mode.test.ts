import { describe, expect, it } from "vitest";

import { guessFileMode, guessMode, modeOf, MODES, plain } from "./mode";

describe("S14: the mode guessed on the home page", () => {
  it("the three bubbles, in the order of the mock-up", () => {
    expect(MODES.map((m) => m.label)).toEqual(["Une notion", "Un exercice", "Un examen"]);
  });

  it("plain text: no accents, one case, single spaces", () => {
    expect(plain("  Révise  l’Énoncé ")).toBe("revise l'enonce");
  });

  it.each([
    ["", "notion"],
    ["la dérivée d'une fonction composée", "notion"],
    ["C'est quoi le gradient descent ?", "notion"],
    ["la Révolution française", "notion"],
    ["effet Doppler", "notion"],
    ["la Révolution de 1789 a tout changé", "notion"],
    ["Un mobile parcourt 12 % de la piste", "exercise"],
    ["Un skieur quitte un tremplin horizontal à 25 m/s, à 40 m au-dessus de la piste", "exercise"],
    ["Calculer la dérivée de f(x) = 3x² + 2", "exercise"],
    ["Résoudre x² − 5x + 6 = 0", "exercise"],
    ["Soit ABC un triangle rectangle en A", "exercise"],
    ["Exercice 3 du bac 2023 : étude de fonction", "exercise"],
    ["1) Montrer que la suite est croissante 2) En déduire sa limite", "exercise"],
    ["J'ai un partiel de thermodynamique demain", "exam"],
    ["réviser le contrôle sur les suites", "exam"],
    ["Prépare-moi au bac de maths", "exam"],
    ["DS de physique vendredi", "exam"],
  ])("« %s » → %s", (text, mode) => {
    expect(guessMode(text)).toBe(mode);
  });

  it("a long pasted text is a statement", () => {
    expect(guessMode("mot ".repeat(40))).toBe("exercise");
  });

  it("words inside other words do not count (« bactérie », « dsl »)", () => {
    expect(guessMode("la bactérie")).toBe("notion");
    expect(guessMode("les examinateurs")).toBe("notion");
  });

  it.each([
    ["IMG_2041.jpg", "exercise"],
    ["td3.pdf", "exercise"],
    ["Partiel_2024_thermo.pdf", "exam"],
    ["annales-bac-maths.pdf", "exam"],
    ["sujet DS n°2.pdf", "exam"],
    ["Cours chapitre 4.pdf", "notion"],
    ["amphi.pptx", "notion"],
    ["discours.pdf", "exercise"],
  ])("file « %s » → %s", (name, mode) => {
    expect(guessFileMode(name)).toBe(mode);
  });

  it("the mode shown: by hand first, then the file, then the text", () => {
    expect(modeOf({ text: "partiel demain" }, null)).toBe("exam");
    expect(modeOf({ text: "partiel demain" }, "notion")).toBe("notion");
    expect(modeOf({ text: "", fileName: "photo.jpg" }, null)).toBe("exercise");
    expect(modeOf({ text: "c'est pour mon partiel", fileName: "photo.jpg" }, null)).toBe("exam");
    expect(modeOf({ text: "explique-moi", fileName: "cours.pdf" }, null)).toBe("notion");
    expect(modeOf({ text: "", link: true }, null)).toBe("notion");
    expect(modeOf({ text: "", fileName: "photo.jpg" }, "exam")).toBe("exam");
  });
});
