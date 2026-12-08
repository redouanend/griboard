import { describe, expect, it } from "vitest";

import { guessSubject, SUBJECT_IDS, SUBJECTS, subjectLook } from "./subject";

describe("S14e: the subject of a lesson, guessed from its plan", () => {
  it.each([
    ["Théorème de Pythagore", "maths"],
    ["Dérivée et taux d'accroissement", "maths"],
    ["Saut à ski", "autre"],
    ["Chute libre d'une bille", "physique"],
    ["La montée du nazisme", "histoire"],
    ["Les CNN", "informatique"],
    ["Contrôle d'architecture L3", "informatique"],
    ["La molécule d'eau", "chimie"],
    ["Le cœur qui bat", "svt"],
    ["Le present perfect", "langues"],
    ["L'inflation", "economie"],
    ["Les figures de style", "lettres"],
    ["Ma recette de crêpes", "autre"],
  ])("%s -> %s", (title, subject) => {
    expect(guessSubject({ title })).toBe(subject);
  });

  it("uses the plan and the objectives when the title says nothing", () => {
    const header = {
      title: "Saut à ski",
      plan: [{ id: "s1", title: "La vitesse du skieur au tremplin" }, { id: "s2", title: "La trajectoire" }],
      objectifs: ["Appliquer la deuxième loi de Newton"],
    };
    expect(guessSubject(header)).toBe("physique");
  });

  it("gives more weight to the title than to the plan", () => {
    const header = { title: "Histoire de la guerre froide", plan: [{ title: "Une équation" }, { title: "Une fonction" }] };
    expect(guessSubject(header)).toBe("histoire");
  });

  it("only matches whole words, without accents nor capitals", () => {
    expect(guessSubject({ title: "Les trieurs de courrier" })).toBe("autre"); // not « tri »
    expect(guessSubject({ title: "ÉQUATIONS du second degré" })).toBe("maths");
  });

  it("never fails on a header badly shaped", () => {
    expect(guessSubject(null)).toBe("autre");
    expect(guessSubject({ title: 3, plan: "x", objectifs: [4, null] })).toBe("autre");
    expect(guessSubject({ title: "x", plan: [null, { title: 2 }, "y"] })).toBe("autre");
  });

  it("has one fixed colour per subject, all different", () => {
    expect(SUBJECTS.map((s) => s.id)).toEqual(SUBJECT_IDS);
    expect(new Set(SUBJECTS.map((s) => s.ink)).size).toBe(SUBJECTS.length);
    expect(new Set(SUBJECTS.map((s) => s.paper)).size).toBe(SUBJECTS.length);
    for (const s of SUBJECTS) expect(s.paper + s.ink).toMatch(/^#[0-9A-F]{6}#[0-9A-F]{6}$/);
    // the colours of the mock-up
    expect(subjectLook("physique")).toMatchObject({ paper: "#DDF2F3", ink: "#0E8C96" });
    expect(subjectLook("histoire")).toMatchObject({ paper: "#F7E3D4", ink: "#D85A30" });
    expect(subjectLook("maths")).toMatchObject({ paper: "#E8E4F6", ink: "#6B5BB8" });
    expect(subjectLook("informatique")).toMatchObject({ paper: "#E3EFD9", ink: "#4E7A2E" });
    expect(subjectLook("inconnue").id).toBe("autre");
  });
});
