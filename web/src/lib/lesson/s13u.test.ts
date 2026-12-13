// S13u: Gribou asks by level unless the student chose; Gemini Live out of the lesson.
import { describe, expect, it } from "vitest";

import { gribouAsks, gribouByLevel } from "./gribou";
import { DEFAULT_SETTINGS, sanitizeSettings } from "./settings";

describe("S13u Gribou asks by level", () => {
  it("Gribou asks in lycée (or level unknown), the tutor in higher education", () => {
    expect(gribouByLevel("lycee")).toBe(true);
    expect(gribouByLevel("college")).toBe(true); // Q6
    expect(gribouByLevel(null)).toBe(true);
    for (const n of ["prepa_bts_but", "licence", "master"]) expect(gribouByLevel(n)).toBe(false);
    expect(gribouAsks("interactif", DEFAULT_SETTINGS, "licence")).toBe(false);
    expect(gribouAsks("interactif", DEFAULT_SETTINGS, "lycee")).toBe(true);
    expect(gribouAsks("expose", DEFAULT_SETTINGS, "lycee")).toBe(false);
  });

  it("the student's explicit choice wins over the level", () => {
    expect(gribouAsks("interactif", { gribou: true, gribouChoisi: true }, "master")).toBe(true);
    expect(gribouAsks("interactif", { gribou: false, gribouChoisi: true }, "lycee")).toBe(false);
  });

  it("an old saved « on » was the default; an old « off » was the student's choice", () => {
    expect(sanitizeSettings({ gribou: true }).gribouChoisi).toBe(false);
    expect(sanitizeSettings({ gribou: false })).toMatchObject({ gribou: false, gribouChoisi: true });
    expect(sanitizeSettings({ gribou: true, gribouChoisi: true }).gribouChoisi).toBe(true);
  });
});

import { VoiceFloor } from "./floor";

describe("S13u never a voice over the student", () => {
  it("the student speaking stops every voice and none starts until he is done", async () => {
    const f = new VoiceFloor();
    let stopped = 0;
    f.claim({ stop: () => stopped++ });
    f.studentSpeaks(true);
    expect(stopped).toBe(1);
    expect(f.busy()).toBe(true);
    let late = 0;
    f.claim({ stop: () => late++ });
    await Promise.resolve();
    expect(late).toBe(1); // stopped right after it claimed
    f.studentSpeaks(false);
    expect(f.busy()).toBe(false);
    f.claim({ stop: () => late++ });
    await Promise.resolve();
    expect(late).toBe(1);
  });
});

import { BASE_PACE, SPEEDS } from "../board/speeds";

describe("S13u faster base pace", () => {
  it("the new 1× is ≈ 1.15 × the old one, the speeds stay true ratios", () => {
    expect(BASE_PACE).toBeCloseTo(1.15);
    expect(SPEEDS).toEqual(expect.arrayContaining([0.75, 1, 1.25, 1.5]));
  });
});

import { resumeAnswer, RESUME_ASK_S } from "./resume-ask";

describe("S13u « On reprend ? »", () => {
  it("5 s; « oui », « vas-y », « c'est bon » go on; « attends », « non », « une autre question » hold", () => {
    expect(RESUME_ASK_S).toBe(5);
    for (const t of ["Oui", "vas-y", "C'est bon !", "ok on reprend"]) expect(resumeAnswer(t)).toBe("go");
    for (const t of ["attends", "Non", "j'ai une autre question", "non c'est pas bon"]) expect(resumeAnswer(t)).toBe("hold");
    expect(resumeAnswer("pourquoi le cône ?")).toBeNull();
  });
});
