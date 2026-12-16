import { describe, expect, it } from "vitest";

import { guessFileMode, guessMode, modeOf, MODES, plain } from "./mode";

describe("S14: the mode guessed on the home page", () => {
  it("the three bubbles, in the order of the mock-up", () => {
    expect(MODES.map((m) => m.label)).toEqual(["Une notion", "Un exercice", "Un cours"]);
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

  // C2 (trial of 09/12, 16 h 23): the verbs of an exercise and a literal expression
  it.each([
    ["Isole x dans 4x+3", "exercise"],
    ["isoler x", "exercise"],
    ["Simplifie cette fraction", "exercise"],
    ["Développe puis réduis (x+2)(x-3)", "exercise"],
    ["Factorise l'expression", "exercise"],
    ["Dérive cette fonction", "exercise"],
    ["Trace la courbe de f", "exercise"],
    ["Encadre racine de 7 entre deux entiers", "exercise"],
    ["Compare ces deux fractions", "exercise"],
    ["Vérifie que le triangle est rectangle", "exercise"],
    ["Exprime y en fonction de x", "exercise"],
    ["Résous cette équation", "exercise"],
    ["4x+3", "exercise"],
    ["2a-b", "exercise"],
    ["x^2 - 4", "exercise"],
    ["3 + 2x", "exercise"],
    ["que vaut a+b", "exercise"],
  ])("C2: « %s » → %s", (text, mode) => {
    expect(guessMode(text)).toBe(mode);
  });

  it.each([
    "les dérivées",
    "la dérive des continents",
    "la trace d'une matrice",
    "comment factoriser",
    "le développé limité",
    "les oméga-3",
    "le covid-19",
    "le C++",
    "la Seconde Guerre mondiale (1939-1945)",
    "l'identité remarquable",
    "y a-t-il une vie sur Mars",
    "les vitamines A et D",
  ])("C2: « %s » stays a notion", (text) => {
    expect(guessMode(text)).toBe("notion");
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

  it("R22 (B3): a file named as a course and of several pages opens « Un cours »", () => {
    expect(guessFileMode("Cours chapitre 4.pdf", 12)).toBe("exam");
    expect(guessFileMode("Cours chapitre 4.pdf", 4)).toBe("exam");
    expect(guessFileMode("Cours chapitre 4.pdf", 3)).toBe("notion"); // short: a notion
    expect(guessFileMode("Cours chapitre 4.pdf", null)).toBe("notion"); // unknown: a notion
    expect(guessFileMode("diapos_thermo.pptx")).toBe("exam"); // slides: several pages
    expect(guessFileMode("Slides CM2.key")).toBe("exam");
    expect(guessFileMode("amphi.pptx")).toBe("notion"); // not named as a course
    expect(guessFileMode("td3.pdf", 20)).toBe("exercise"); // long, not named as a course
    expect(modeOf({ text: "", fileName: "lecon-suites.pdf", pages: 9 }, null)).toBe("exam");
    expect(modeOf({ text: "", fileName: "lecon-suites.pdf", pages: 9 }, "notion")).toBe("notion");
    expect(modeOf({ text: "explique-moi", fileName: "chapitre2.pdf", pages: 9 }, null)).toBe("exam");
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

  it("09/12: more verbs of an exercise (résout, trouve, cherche, prouve…), not after an article", () => {
    for (const ex of ["Résout l'équation 2x + 1 = 5", "Trouve la valeur de x", "Cherche le minimum de f", "Prouve que la suite converge", "Établis la relation de récurrence", "Étudie les variations de f sur [0 ; 2]", "Estime la hauteur de la tour", "Représente graphiquement la fonction", "Construis le triangle ABC", "Indique le réactif limitant", "Rédige la conclusion du raisonnement"])
      expect(modeOf({ text: ex }, null)).toBe("exercise");
    for (const notion of ["comment trouver une primitive", "la preuve par récurrence", "donne-moi un cours sur les suites", "explique pourquoi le ciel est bleu", "les dérivées"])
      expect(modeOf({ text: notion }, null)).toBe("notion");
  });
});

describe("hintOf (15/12: the grey text explains each mode)", () => {
  it("gives a different explanation for each mode", async () => {
    const { hintOf } = await import("./mode");
    expect(hintOf("notion")).toMatch(/notion à comprendre/);
    expect(hintOf("exercise")).toMatch(/énoncé/);
    expect(hintOf("exam")).toMatch(/cours/);
    expect(new Set([hintOf("notion"), hintOf("exercise"), hintOf("exam")]).size).toBe(3);
  });
});
