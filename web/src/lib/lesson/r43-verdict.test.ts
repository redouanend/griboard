// R43 (trial of 15/12, « chute libre 45 m »): a right typed answer showed no verdict on the
// question's card and no expected value; the camera left for « Au programme » at once.
import { describe, expect, it } from "vitest";

import type { Question } from "@/lib/scenario/types";
import { stampBox, STAMP_H } from "@/lib/board/Board";
import { answerMark, markLine, MARK_LABEL } from "./answer";
import { nextText } from "./transitions";
import { ponctue } from "./ponctuation";
import { unprefixed } from "./titres";
import { planVerdict, RESUME_PAUSE_MS, runAfterAnswer, runVerdict, VERDICT_READ_MS, verdictHold, type Judged } from "./answer-flow";

const fall: Question = {
  ask: "Combien de temps dure la chute ?",
  answer: { type: "number", value: 3.03, unit: "s", tolerance: 0.05 },
  hints: ["y(t) = 0 au sol"],
} as unknown as Question;

/** A clock moved by the waits and by the relance said (`relanceMs`). */
function run(relanceMs: number) {
  let clock = 0;
  const log: string[] = [];
  const marks: string[] = [];
  return {
    log,
    marks,
    now: () => clock,
    hooks: (shownAt: number) => ({
      say: async () => {
        clock += relanceMs;
        log.push(`said@${clock}`);
      },
      play: async () => {
        clock += relanceMs;
        log.push(`played@${clock}`);
      },
      wait: async (ms: number) => {
        clock += ms;
        log.push(`wait:${ms}`);
      },
      alive: () => true,
      hint: () => log.push("hint"),
      go: (withSolution: boolean) => log.push(`go:${withSolution ? "solution" : "on"}@${clock}`),
      shownAt,
      now: () => clock,
    }),
  };
}

describe("R43: the verdict is seen before the lesson leaves the step", () => {
  it("a right typed answer (the case of the trial): verdict and expected value on the card, then a readable pause", async () => {
    const j: Judged = { type: "verdict", verdict: "juste", by: "code", missing: "", relance: "Bien vu !", voice: { url: "/r.mp3" } };
    const plan = planVerdict(j);
    expect(plan.next).toBe("continue");
    // what the card shows, built from the plan as LessonScreen does
    const mark = answerMark(fall, plan.ok, plan.next === "continue" || plan.next === "solution");
    expect(mark).toEqual({ ok: true, label: MARK_LABEL.juste, expected: "3,03 s" });
    expect(markLine(mark)).toBe("✓ Bonne réponse : 3,03 s");
    // a short relance: the lesson waits until the verdict was on the card VERDICT_READ_MS
    const r = run(300);
    await runVerdict(plan, r.hooks(0));
    expect(r.log).toEqual(["played@300", `wait:${VERDICT_READ_MS - 300}`, `go:on@${VERDICT_READ_MS}`]);
  });

  it("a long relance: never less than the usual pause after it", async () => {
    const r = run(4000);
    await runVerdict(planVerdict({ type: "verdict", verdict: "juste", relance: "Exactement, …" }), r.hooks(0));
    expect(r.log).toEqual(["said@4000", `wait:${RESUME_PAUSE_MS}`, `go:on@${4000 + RESUME_PAUSE_MS}`]);
  });

  it("a wrong answer whose solution follows: red verdict and the expected value; a try that goes on gives nothing away", () => {
    const last = planVerdict({ type: "verdict", verdict: "faux", relance: "", fin: true });
    expect(last.next).toBe("solution");
    expect(markLine(answerMark(fall, last.ok, true))).toBe("✗ Pas tout à fait · attendu : 3,03 s");
    const first = planVerdict({ type: "verdict", verdict: "faux", relance: "Regarde y(t)." });
    expect(first.next).toBe("hint");
    expect(answerMark(fall, first.ok, false)).toEqual({ ok: false, label: MARK_LABEL.faux });
  });

  it("a text answer: the verdict only (its criteria are not a value to write)", () => {
    const q = { ask: "Pourquoi ?", answer: { type: "text", criteria: ["la gravité seule", "chute libre"] }, hints: [] } as unknown as Question;
    expect(answerMark(q, true, true)).toEqual({ ok: true, label: MARK_LABEL.juste });
  });

  it("a clicked choice and a free answer not judged: the same readable pause", async () => {
    const r = run(200);
    const h = r.hooks(0);
    await runAfterAnswer({ kind: "qcm", correct: true }, { say: h.say, wait: h.wait, alive: h.alive, go: h.go, shownAt: 0, now: h.now });
    expect(r.log).toEqual(["said@200", `wait:${VERDICT_READ_MS - 200}`, `go:on@${VERDICT_READ_MS}`]);
    expect(verdictHold(undefined, undefined)).toBe(RESUME_PAUSE_MS); // no clock: as before
  });

  it("the stamp sits on the card's bottom edge, from its left, inside the gap under it", () => {
    const [x, y, w, h] = stampBox([24, 400, 600, 120], 200);
    expect(x).toBe(24 + 4 + 12);
    expect(w).toBe(228);
    expect(y).toBe(400 + 120 - 20); // the card's bottom padding, under its content
    expect(y + h).toBeLessThan(400 + 120 + 16); // ZONE_GAP of the layout
    expect(h).toBe(STAMP_H);
  });
});

// --- R43: list prefixes and the end of a sentence (twins of the API's) --------------------------

describe("R43: only the number of the programme, never « ?. »", () => {
  it("removes the list prefixes copied from the statement", () => {
    expect(unprefixed("1) À ton avis, on fait quoi ?")).toBe("À ton avis, on fait quoi ?");
    expect(unprefixed("3. 1) Temps de chute")).toBe("Temps de chute");
    expect(unprefixed("a. Calcul")).toBe("Calcul");
    expect(unprefixed("2- Méthode")).toBe("Méthode");
    expect(unprefixed("(2) Vitesse")).toBe("Vitesse");
    for (const kept of ["À ton avis", "A est vrai", "3,5 m de chute", "y(t) = H", "Question 2 : la vitesse", "1)"]) expect(unprefixed(kept)).toBe(kept);
  });
  it("ends a sentence once", () => {
    expect(nextText("1) À ton avis, on fait quoi ?")).toBe("Étape suivante : à ton avis, on fait quoi ?");
    expect(nextText("Calcul du temps")).toBe("Étape suivante : calcul du temps.");
    for (const t of ["Bravo !", "Voici :", "Et ensuite…", "Fin.", "Il dit « pourquoi ? »"]) expect(ponctue(t)).toBe(t);
    expect(ponctue("Le calcul  ")).toBe("Le calcul.");
    expect(ponctue("")).toBe("");
  });
});
