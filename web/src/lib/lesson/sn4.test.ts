// SN4: the confidence scale (key steps, what the student says) and the progressive hints.
import { describe, expect, it } from "vitest";
import type { Scenario } from "@/lib/scenario/types";
import { NO_TRIES, planVerdict, WRONG_MAX, type Judged } from "./answer-flow";
import { checkReply, confidenceAnswer, keySteps, REDO_TEXT } from "./confidence";

const step = (id: string, opts: { section?: boolean; question?: boolean } = {}) => ({
  id,
  kind: opts.question ? "question" : "explain",
  beats: [{ say: "…", do: opts.section ? [{ do: "section", title: id }] : [] }],
  ...(opts.question ? { question: { ask: "?", answer: { type: "text", criteria: ["x"] }, hints: ["h"], solution: [{ say: "s" }] } } : {}),
});
const lesson = (keys: unknown, steps: ReturnType<typeof step>[]) =>
  ({
    header: { plan: steps.map((s) => ({ id: s.id, title: s.id, kind: s.kind, dur: 30 })), notions_cles: keys },
    steps,
  }) as unknown as Scenario;

describe("key steps of the confidence scale (SN4)", () => {
  const steps = [step("s1", { section: true }), step("s2"), step("s3", { section: true }), step("s4", { question: true }), step("s5", { section: true })];
  it("are the ones the header names, among the explanation steps, never the last one", () => {
    expect(keySteps(lesson(["s2", "s5"], steps))).toEqual(["s2"]); // s5 ends the lesson
    expect(keySteps(lesson(["s4", "s3"], steps))).toEqual(["s3"]); // s4 is a question
    expect(keySteps(lesson(["s9", "zz"], steps))).toEqual([]); // not in the lesson: ignored
  });
  it("at most once per section", () => {
    expect(keySteps(lesson(["s1", "s2", "s3"], steps))).toEqual(["s1", "s3"]); // s1 and s2: the same section
  });
  it("an invalid value from the model is ignored, never an error", () => {
    for (const bad of [undefined, null, "s2", 3, {}, [3, null]]) expect(keySteps(lesson(bad, steps))).toEqual([]);
  });
  it("a step not received yet (lesson « au fil ») waits for it", () => {
    expect(keySteps(lesson(["s3"], steps.slice(0, 2)))).toEqual([]);
    const plan = lesson(["s3"], steps).header;
    expect(keySteps({ header: plan, steps: steps.slice(0, 4) } as unknown as Scenario)).toEqual(["s3"]);
  });
});

describe("the scale said aloud (SN4)", () => {
  it("reads the three levels", () => {
    for (const t of ["Je suis perdu", "je suis perdue là", "j'ai pas compris", "euh j'ai rien compris", "c'est pas clair", "pas du tout"]) expect(confidenceAnswer(t), t).toBe("perdu");
    for (const t of ["Je crois avoir compris", "je pense que oui", "ça va", "oui", "ok c'est bon", "à peu près"]) expect(confidenceAnswer(t), t).toBe("crois");
    for (const t of ["Je saurais le refaire", "je sais le faire", "oui je saurais le refaire", "facile"]) expect(confidenceAnswer(t), t).toBe("refaire");
  });
  it("« pas sûr de savoir le refaire » is not « refaire », and a question is not an answer", () => {
    expect(confidenceAnswer("je suis pas sûr de savoir le refaire")).toBe("perdu");
    expect(confidenceAnswer("")).toBeNull();
    expect(confidenceAnswer("pourquoi le rayon")).toBeNull();
    expect(confidenceAnswer("attends tu peux me redire pourquoi on divise le diamètre par deux dans cette formule s'il te plaît")).toBeNull();
  });
  it("the answer to the check question goes with its question, bounded", () => {
    expect(REDO_TEXT).toBe("Je saurais le refaire.");
    expect(checkReply("Que vaut la dérivée de x² ?", " deux x ")).toBe("En réponse à ta question « Que vaut la dérivée de x² ? » : deux x");
    expect(checkReply("q".repeat(500), "r".repeat(2000)).length).toBeLessThanOrEqual(1000);
  });
});

describe("progressive hints (SN4)", () => {
  const wrong = (extra: Partial<Extract<Judged, { type: "verdict" }>> = {}): Judged => ({ type: "verdict", verdict: "faux", ...extra });
  it("the model's relance: a lead, a reminder, then a part of the solution with the solution", () => {
    const said = { relance: "Regarde la forme.", voice: { url: "/r.mp3" } };
    const a = planVerdict(wrong(said), NO_TRIES, 1);
    const b = planVerdict(wrong(said), a.tries, 1);
    const c = planVerdict(wrong(said), b.tries, 1);
    expect([a.next, b.next, c.next]).toEqual(["hint", "hint", "solution"]);
    expect(c.tries.faux).toBe(WRONG_MAX);
    expect(c.voiceUrl).toBe("/r.mp3"); // the part of the solution is said, then the solution shown
  });
  it("the code's verdict: one try per hint of the question, then the solution", () => {
    const one = planVerdict(wrong(), NO_TRIES, 1);
    expect(one).toMatchObject({ next: "hint", say: "erreur" });
    expect(planVerdict(wrong(), one.tries, 1)).toMatchObject({ next: "solution", say: "solution" }); // as before SN4
    const two = planVerdict(wrong(), one.tries, 2);
    expect(two).toMatchObject({ next: "hint", say: "indice" }); // the 2nd hint: one more try
    expect(planVerdict(wrong(), two.tries, 2)).toMatchObject({ next: "solution", say: "solution" });
  });
  it("never more than three wrong answers, whatever the hints", () => {
    let tries = NO_TRIES;
    const nexts: string[] = [];
    for (let i = 0; i < 4; i++) {
      const p = planVerdict(wrong({ relance: "Encore." }), tries, 9);
      nexts.push(p.next);
      tries = p.tries;
    }
    expect(nexts).toEqual(["hint", "hint", "solution", "solution"]);
  });
  it("« presque » keeps its single extra try, and none after a wrong answer", () => {
    const p = planVerdict({ type: "verdict", verdict: "presque", relance: "Presque." });
    expect(p.next).toBe("retry");
    expect(planVerdict({ type: "verdict", verdict: "presque" }, p.tries).next).toBe("solution");
  });
});
