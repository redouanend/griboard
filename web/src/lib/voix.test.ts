import { describe, expect, it } from "vitest";

import { criteriaFor, exportJson, isComplete, lessonCostText, parseNotes, priceText, scores, setNote, storageKey, timingsText, type KeyEntry, type Sample } from "./voix";

const sample = (code: string, phrase = "calcul"): Sample => ({ code, fichier: `${code}.mp3`, serie: "phrases", phrase, texte: "…" });
const entry = (voix: string): KeyEntry => ({
  voix,
  libelle: voix.toUpperCase(),
  fournisseur: "google",
  modele: "m",
  timbre: "grave",
  duree_s: 3,
  cout_usd: 0.001,
  mots_horodates: 0,
});

describe("voice notes", () => {
  it("keeps only notes from 1 to 5 and survives bad storage", () => {
    expect(parseNotes(null)).toEqual({});
    expect(parseNotes("{oops")).toEqual({});
    expect(parseNotes("[1]")).toEqual({});
    expect(parseNotes(JSON.stringify({ a: { naturel: 4, envie: 9, autre: 2 }, b: null }))).toEqual({ a: { naturel: 4 } });
    expect(storageKey(true)).not.toBe(storageKey(false));
  });

  it("sets and clears a note without touching the others", () => {
    let notes = setNote({}, "a", "naturel", 3);
    notes = setNote(notes, "a", "envie", 5);
    notes = setNote(notes, "a", "naturel", null);
    expect(notes).toEqual({ a: { envie: 5 } });
    expect(isComplete(notes.a)).toBe(false);
    expect(isComplete({ naturel: 1, prononciation: 2, envie: 3 })).toBe(true);
  });

  it("ranks voices by the mean of their three means", () => {
    const samples = [sample("a1"), sample("a2", "ia"), sample("b1"), sample("c1")];
    const key = { a1: entry("a"), a2: entry("a"), b1: entry("b"), c1: entry("c") };
    const notes = {
      a1: { naturel: 4, prononciation: 4, envie: 4 },
      a2: { naturel: 2, prononciation: 4, envie: 2 },
      b1: { naturel: 5, prononciation: 5, envie: 4 },
    };
    const ranking = scores(samples, notes, key);
    expect(ranking.map((r) => r.voix)).toEqual(["b", "a", "c"]);
    expect(ranking[1].moyennes).toEqual({ naturel: 3, prononciation: 4, envie: 3 });
    expect(ranking[1].total).toBeCloseTo(10 / 3);
    expect(ranking[2]).toMatchObject({ notes: 0, total: null });
  });

  it("exports the notes, with the voice only once the key is revealed", () => {
    const samples = [sample("a1"), sample("b1")];
    const notes = { a1: { naturel: 4 } };
    const blind = JSON.parse(exportJson(samples, notes, null));
    expect(blind.notes).toEqual([{ code: "a1", serie: "phrases", phrase: "calcul", naturel: 4 }]);
    expect(blind.classement).toBeUndefined();
    const open = JSON.parse(exportJson(samples, notes, { a1: entry("a"), b1: entry("b") }));
    expect(open.notes[0].voix).toBe("a");
    expect(open.classement).toHaveLength(2);
  });

  it("S13f: shows the price and the cost per lesson of a Gribou voice, flagged above 5 %", () => {
    expect(lessonCostText({})).toBe("");
    const cheap = lessonCostText({ prix: "4 $ / million de caractères", cout_lecon_usd: 0.0012 });
    expect(cheap).toBe("4 $ / million de caractères · ≈ 0,0012 $ par leçon (2 % d'une leçon)");
    expect(lessonCostText({ cout_lecon_usd: 0.0062 })).toContain("⚠ plus de 5 %");
    const ranked = scores([sample("g1")], {}, { g1: { ...entry("g"), prix: "p", cout_lecon_usd: 0.0045 } });
    expect(ranked[0].cout).toContain("0,0045 $");
    expect(scores([sample("a1")], {}, { a1: entry("a") })[0].cout).toBeUndefined();
  });

  it("SV1: a local voice shows 0 $, its compute time per second of audio and estimated timings", () => {
    const local = { ...entry("p"), prix: "0 $ (calcul local)", calcul_par_s: 0.234, horodatage: "estimé" as const, mots_horodates: 9 };
    expect(priceText(local)).toBe("0 $ (calcul local) · 0,23 s de calcul par s de son");
    expect(timingsText(local)).toBe("mots horodatés (estimés)");
    expect(timingsText({ mots_horodates: 9, horodatage: "natif" })).toBe("mots horodatés");
    expect(timingsText({ mots_horodates: 0 })).toBe("sans horodatage");
    expect(priceText({ prix: "15 $ / million de caractères" })).toBe("15 $ / million de caractères");
    expect(scores([sample("p1")], {}, { p1: local })[0].cout).toContain("0 $ (calcul local)");
  });
});

describe("SV2: series « lecon-2 »", () => {
  const lecon = (code: string): Sample => ({ code, fichier: `${code}.mp3`, serie: "lecon-2", phrase: "reservoir", texte: "…" });

  it("asks naturel, clarté and maths bien lues", () => {
    expect(criteriaFor("lecon-2").map((c) => c.key)).toEqual(["naturel", "clarte", "maths"]);
    expect(criteriaFor("phrases").map((c) => c.key)).toEqual(["naturel", "prononciation", "envie"]);
    expect(isComplete({ naturel: 4, clarte: 3, maths: 5 }, criteriaFor("lecon-2"))).toBe(true);
    expect(isComplete({ naturel: 4, clarte: 3, maths: 5 })).toBe(false);
    expect(parseNotes(JSON.stringify({ a: { clarte: 4, maths: 2 } }))).toEqual({ a: { clarte: 4, maths: 2 } });
  });

  it("ranks on its own notes and shows the cost per minute and the first sound", () => {
    const key = {
      r1: { ...entry("romain"), prix: "15 $ / million de caractères", cout_par_min_usd: 0.016, premier_son_s: 1.23, attente_mediane_s: 0.9, horodatage: "natif" as const, mots_horodates: 400 },
      v1: { ...entry("voxtral"), prix: "13 $ / million de caractères", cout_par_min_usd: 0.0139, premier_son_s: 0.8, attente_mediane_s: 0.7, horodatage: "estimé" as const },
    };
    const notes = { r1: { naturel: 5, clarte: 5, maths: 4 }, v1: { naturel: 3, clarte: 4, maths: 2 } };
    const ranking = scores([lecon("r1"), lecon("v1")], notes, key, criteriaFor("lecon-2"));
    expect(ranking.map((r) => r.voix)).toEqual(["romain", "voxtral"]);
    expect(ranking[0].moyennes).toEqual({ naturel: 5, clarte: 5, maths: 4 });
    expect(priceText(key.r1)).toBe("15 $ / million de caractères · 0,0160 $ / min de parole · premier son 1,23 s · attente médiane 0,90 s");
    expect(timingsText(key.v1)).toBe("mots horodatés (estimés)");
    const exported = JSON.parse(exportJson([lecon("r1"), lecon("v1")], notes, key));
    expect(exported.classement[0]).toMatchObject({ serie: "lecon-2", voix: "romain" });
  });
});

describe("SV3: series « tuteurs-inworld »", () => {
  it("is heard as a lesson: same three notes as « lecon-2 »", () => {
    expect(criteriaFor("tuteurs-inworld").map((c) => c.key)).toEqual(["naturel", "clarte", "maths"]);
    const key = { m1: { ...entry("inworld2-flash-mercedes"), prix: "15 $ / million de caractères", cout_par_min_usd: 0.0153, premier_son_s: 0.83, attente_mediane_s: 0.7 } };
    expect(priceText(key.m1)).toBe("15 $ / million de caractères · 0,0153 $ / min de parole · premier son 0,83 s · attente médiane 0,70 s");
  });
});

describe("SV4: series « tuteurs-2 »", () => {
  it("is heard as a lesson, with a fourth note for the reactions", () => {
    expect(criteriaFor("tuteurs-2").map((c) => c.key)).toEqual(["naturel", "clarte", "maths", "vivant"]);
    expect(isComplete({ naturel: 4, clarte: 3, maths: 5 }, criteriaFor("tuteurs-2"))).toBe(false);
    expect(isComplete({ naturel: 4, clarte: 3, maths: 5, vivant: 2 }, criteriaFor("tuteurs-2"))).toBe(true);
    const notes = parseNotes(JSON.stringify({ g1: { naturel: 4, vivant: 5, autre: 3 } }));
    expect(notes.g1).toEqual({ naturel: 4, vivant: 5 });
  });
  it("shows the first sound of a short reaction after « Révéler »", () => {
    const lite = { ...entry("gemini-lite-tuteur-puck"), prix: "p", premier_son_s: 2.4, reaction_premier_son_s: 1.25, reaction_premier_son_max_s: 1.8 };
    expect(priceText(lite)).toBe("p · premier son 2,40 s · réaction : premier son 1,25 s (max 1,80 s)");
  });
});
