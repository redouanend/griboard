// B2: the replay of a board shared by a link: what leaves the browser, the answer of the API
// read with care, the student's questions placed on the step that answers them.
import { describe, expect, it } from "vitest";

import type { KeptLesson } from "@/lib/lesson/revisit";
import { keepLesson, loadLesson } from "@/lib/lesson/revisit";
import { stepSig } from "@/lib/lesson/voice";

import { questionBefore, questionsAt, questionsOf, readReplay, replayUrl, shareBody } from "./replay";

const step = (id: string, says: string[]) => ({ id, kind: "explain", beats: says.map((say) => ({ say, acts: [] })) });
const lesson = {
  header: { version: 1, lang: "fr", title: "Le cône", mode: "exercise", plan: [{ id: "s1", title: "Début", kind: "explain", dur: 20 }] },
  steps: [step("s1", ["Un cône.", "Il se remplit."]), step("q1", ["Bonne question."]), step("s2", ["La suite."])],
} as unknown as KeptLesson;

describe("B2: what the browser sends", () => {
  it("keeps the questions only when the box is ticked, never the statement", () => {
    const questions = questionsOf([
      { step: "s1", kind: "reponse", text: "12" },
      { step: "s1", kind: "question", text: "  Pourquoi un cône ?  " },
      { step: "s2", kind: "intervention", text: "J'ai pas compris" },
      { step: "s2", kind: "question" },
    ]);
    expect(questions).toEqual([{ after: "s1", text: "Pourquoi un cône ?" }, { after: "s2", text: "J'ai pas compris" }]);
    const off = shareBody(lesson, { withQuestions: false, questions });
    expect(off.questions).toEqual([]);
    expect(off.inclure_questions).toBe(false);
    expect(Object.keys(off).sort()).toEqual(["inclure_questions", "lecon", "questions"]);
    const on = shareBody(lesson, { withQuestions: true, questions, tutor: "t1", preview: "abc", fil: { ancres: { q1: "t_a" } } });
    expect(on.questions).toHaveLength(2);
    expect(on).toMatchObject({ tuteur: "t1", apercu: "abc", fil: { ancres: { q1: "t_a" } } });
    expect(JSON.stringify(on)).not.toContain("enonce");
  });

  it("the copy of a lesson keeps its answer zones (A2) for the replay", () => {
    const data = new Map<string, string>();
    const store = { getItem: (k: string) => data.get(k) ?? null, setItem: (k: string, v: string) => void data.set(k, v), removeItem: (k: string) => void data.delete(k) };
    keepLesson(store, "abc", { ...lesson, fil: { ancres: { q1: "t_a" } } });
    expect(loadLesson(store, "abc")?.fil).toEqual({ ancres: { q1: "t_a" } });
  });

  it("builds the public address", () => {
    expect(replayUrl("https://griboard.fr/", "Ab_c-1")).toBe("https://griboard.fr/replay/Ab_c-1");
  });
});

describe("B2: the answer of the API", () => {
  it("gives the voice of each step as the player wants it, none for the others", () => {
    const got = readReplay({
      titre: "Le cône",
      apercu: "/api/replay/x/apercu.jpg",
      scenario: lesson,
      voices: { s1: { beats: [{ url: "/api/voix/lecon/a.mp3", duration: 2, words: null }, null], solution: [] } },
      questions: [{ after: "s1", text: "Pourquoi ?" }, { after: 3, text: "x" }],
      pauses: { pause: 0.6, step_pause: 1.2, linked: 0.3, definition: 0.5, before: 0.7 },
      rhythm: { pauses: 9, writing: 1, silences: 1, variation: 0 },
      fil: { ancres: { q1: "t_a", bad: 2 } },
    });
    expect(got).not.toBeNull();
    const v = got!.voices.get("s1");
    expect(v !== "none" && v?.sig).toBe(stepSig(lesson.steps[0] as never));
    expect(v !== "none" && v?.beats[0]?.url).toBe("/api/voix/lecon/a.mp3");
    expect(got!.voices.get("s2")).toBe("none");
    expect(got!.questions).toEqual([{ after: "s1", text: "Pourquoi ?" }]);
    expect(got!.pauses?.rhythm?.pauses).toBe(1.25); // kept in its bounds
    expect(got!.fil).toEqual({ ancres: { q1: "t_a" } });
    expect(got!.preview).toBe("/api/replay/x/apercu.jpg");
  });

  it("refuses what cannot be played", () => {
    expect(readReplay(null)).toBeNull();
    expect(readReplay({ scenario: { header: lesson.header, steps: [] } })).toBeNull();
    expect(readReplay({ scenario: lesson, apercu: "https://ailleurs/x.jpg" })!.preview).toBeNull();
  });
});

describe("B2: the student's questions in the replay", () => {
  const ids = ["s1", "q1", "s2", "s3"];
  const qs = [{ after: "s1", text: "Pourquoi ?" }, { after: "s2", text: "Et ça ?" }];
  it("shows a question when the step that answers it starts", () => {
    expect(questionBefore(qs, ids, "q1")).toEqual([qs[0]]);
    expect(questionBefore(qs, ids, "s2")).toEqual([]);
    expect(questionsAt(qs, ids, "q1")).toEqual([qs[0]]);
    expect(questionsAt(qs, ids, "s1")).toEqual([]); // answered by q1: shown with it
  });
  it("a question without an answer step shows at its own step", () => {
    expect(questionsAt(qs, ids, "s2")).toEqual([qs[1]]);
    expect(questionsAt(qs, ids, "s3")).toEqual([]);
  });
});
