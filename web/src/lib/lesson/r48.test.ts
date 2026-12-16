// R48: the trials of Redouane (15/12). The reader's side:
// 1. « À ton avis, on fait quoi ? » (the method question the code adds) is no line of the
//    programme: not written, not in « Étape suivante : … », not counted;
// 3. what closes a step at the head of the next one (`reprise`: the result written by the code,
//    the take-up of a wrong answer, « il fallait… ») is played BEFORE the passage through the plan;
// 4 / C. « un exercice en plus » at the end of the board, then its correction, read by the code;
// A. the last line of the programme is ticked by the tutor at the end;
// B. « oui » to the exercise offered: the steps kept by the new plan never block the lesson.
import { readFileSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

import { buildLesson } from "@/lib/board/timing";
import type { BoardState } from "@/lib/board/state";
import type { Scenario } from "@/lib/scenario/types";

import chute from "./__fixtures__/t1-chute-libre.json";
import { planStates } from "./cahier";
import { FIL_START, filAnswer, filReducer, playable, type FilAction, type FilState } from "./fil";
import { correctionRequest, practiceRequest, questionCount, questionNumber, SEARCH_QUICK } from "./fin";
import { openingCount, openingScenario } from "./opening";
import { planPlace } from "./sync";
import { METHOD_TITLE, offProgramme } from "./titres";
import { closingBeats, passages, planBeforeEnd, waitsOnPlan, withTransitions } from "./transitions";

type Step = Scenario["steps"][number];
const trial = (chute as unknown as { scenario: Scenario }).scenario;

/** The lesson of the trial as the reader plays it: the opening steps, then the steps. */
function played(scenario: Scenario): Scenario {
  const fil: FilState = { ...FIL_START, id: "f", header: scenario.header, first: scenario.header.plan, steps: scenario.steps, started: true };
  const out = openingScenario(fil, { hello: "Bonjour !", wait: "", start: ["Aujourd'hui, on voit la chute libre.", "Au programme."], title: "" } as never, { mode: "exercise" });
  return out as unknown as Scenario;
}
const acts = (step: Step) => step.beats.flatMap((b) => (b.do ?? []) as unknown as { do: string; el?: { id?: string; items?: string[] } }[]);

describe("R48 point 1: the method question is no line of the programme", () => {
  const plan = trial.header.plan;
  const off = offProgramme(plan);

  it("the trial: « À ton avis » opens the step after it", () => {
    expect(plan[1].title).toContain(METHOD_TITLE);
    expect([...off]).toEqual([["s2", "s4"]]);
    expect(offProgramme([{ id: "s1", title: "Intro" }, { id: "s2", title: "À ton avis, on fait quoi ?" }]).size).toBe(0); // the last step: nothing to open
    expect(offProgramme([{ id: "s1", title: "x" }, { id: "s2", title: "Distance : à ton avis, on fait quoi ?" }, { id: "s3", title: "y" }]).size).toBe(0);
  });

  it("the programme written has no line for it, and numbers as the board", () => {
    const scenario = played(trial);
    const list = scenario.steps.flatMap(acts).find((a) => a.do === "draw" && a.el?.id === "g_prog");
    expect(list?.el?.items).toEqual(["La situation", "Méthode : quelle équation ?", "Calcul du temps", "Temps de chute", "Vitesse à l'arrivée", "À retenir"]);
    const sections = trial.steps.flatMap(acts).filter((a) => a.do === "section").map((a) => (a as unknown as { title: string }).title);
    expect(sections).toEqual(list!.el!.items!.map((t, k) => `${k + 1}. ${t}`));
  });

  it("« Étape N sur M » does not count it; the plan's line is current from the question on", () => {
    const scenario = played(trial);
    const lead = openingCount(scenario.steps);
    const ids = scenario.header.plan.map((p) => p.id);
    const at = (id: string) => planPlace(scenario.steps, scenario.steps.findIndex((s) => s.id === id), lead, ids, off);
    expect([at("s1").n, at("s2").n, at("s4").n, at("s5").n, at("s7").n]).toEqual([1, 2, 2, 3, 6]);
    expect(at("s2").total).toBe(6);
    const lesson = buildLesson(scenario);
    const states = (id: string) => planStates(scenario, lesson, lesson.findIndex((s) => s.stepId === id), false);
    const k = (id: string) => scenario.header.plan.findIndex((p) => p.id === id);
    expect(states("s2")[k("s4")]).toBe("current"); // asked at the start of « Méthode »
    expect(states("s4")[k("s4")]).toBe("current");
    expect(states("s5")[k("s4")]).toBe("done");
    expect(states("s2")[k("s2")]).toBe("todo"); // never shown
  });

  it("one passage for the two steps, named after the step it opens", () => {
    const scenario = played(trial);
    const lesson = withTransitions(buildLesson(scenario), scenario, true);
    const said = lesson.filter((s) => s.kind === "transition").map((s) => `${s.stepId}: ${s.say}`);
    expect(said).toEqual([
      "s2: Étape suivante : méthode : quelle équation ?",
      "s5: Étape suivante : calcul du temps.",
      "s3: Étape suivante : temps de chute.",
      "s6: Étape suivante : vitesse à l'arrivée.",
      "s7: Étape suivante : à retenir.",
    ]);
    // waiting for the step it opens: its section is already open, the camera does not go to the plan
    const upTo = (id: string) => ({ ...scenario, steps: scenario.steps.slice(0, scenario.steps.findIndex((s) => s.id === id) + 1) }) as Scenario;
    expect(waitsOnPlan(upTo("s2"), "s2")).toBeNull();
    expect(waitsOnPlan(upTo("s1"), "s1")).toBe("s2");
    expect(waitsOnPlan(upTo("s4"), "s4")).toBe("s5");
  });
});

describe("R48 point 3: what closes a step is played before the passage", () => {
  it("chronology of the trial: the result, the take-up, then « Étape suivante »", () => {
    const scenario = played(trial);
    const by = new Map(scenario.steps.map((s) => [s.id, s]));
    expect(closingBeats(by.get("s5")!)).toBe(1); // « Du premier coup, c'est ça. »
    expect(closingBeats(by.get("s4")!)).toBe(3); // « C'est bien ça. » + the take-up of the wrong answer
    expect(closingBeats(by.get("s1")!)).toBe(0);
    const lesson = withTransitions(buildLesson(scenario), scenario, true);
    for (const id of ["s5", "s3", "s6", "s7"]) {
      const step = lesson.filter((s) => s.stepId === id);
      const kinds = step.map((s) => (s.kind === "transition" ? "passage" : `${s.kind}${s.index}`));
      const closing = closingBeats(by.get(id)!);
      expect(closing, id).toBeGreaterThan(0);
      // before R48: ["passage", "beat0", "beat1", …]: the programme shown, then « il fallait… »
      expect(kinds.slice(0, closing + 2), id).toEqual([...Array.from({ length: closing }, (_, k) => `beat${k}`), "passage", `beat${closing}`]);
      // the section title is written right after the passage
      const opens = by.get(id)!.beats[closing].do ?? [];
      expect(opens.some((a) => a.do === "section"), id).toBe(true);
    }
    // the passages: after the closing beats, the step's own title, its announce
    const moved = passages(scenario).filter((x) => x.head);
    expect(moved.map((x) => scenario.steps[x.step].id)).toEqual(["s5", "s3", "s6", "s7"]);
  });

  it("the announce said by the voice goes with the passage moved", () => {
    const scenario = played(trial);
    const voices = new Map([["s5", { announce: { url: "/v/a.wav", duration: 1.5 } }]]);
    const lesson = withTransitions(buildLesson(scenario), scenario, true, voices as never);
    const passage = lesson.find((s) => s.kind === "transition" && s.stepId === "s5")!;
    expect(passage.audio?.url).toBe("/v/a.wav");
    expect(lesson[lesson.indexOf(passage) - 1]).toMatchObject({ stepId: "s5", kind: "beat", index: 0 });
  });

  it("a step without closing beat keeps its passage at its start", () => {
    const scenario = played(trial);
    const steps = scenario.steps.map((s) => ({ ...s, reprise: undefined })) as unknown as Step[];
    const plain = { ...scenario, steps } as Scenario;
    const lesson = withTransitions(buildLesson(plain), plain, true);
    const s5 = lesson.filter((s) => s.stepId === "s5");
    expect(s5[0].kind).toBe("transition");
  });
});

describe("R48 point 4 and C: one more exercise, then its correction", () => {
  const cases = JSON.parse(readFileSync(join(__dirname, "../../../../api/tests/fixtures/exercice_demande.json"), "utf-8")).cas as [string, string | null][];
  it.each(cases)("« %s » → %j (the same file as the API)", (words, wish) => {
    expect(practiceRequest(words)).toBe(wish);
  });

  it.each([
    ["corrige la question 1", { question: 1 }],
    ["Corrige la question deux s'il te plaît", { question: 2 }],
    ["la correction de la 3e question", { question: 3 }],
    ["tu peux corriger la première question ?", { question: 1 }],
    ["corrige tout", { question: 0 }],
    ["Tout corriger", { question: 0 }],
    ["la correction", { question: 0 }],
    ["donne-moi la solution", { question: 0 }],
    ["je ne sais pas", { question: 0 }],
    ["Corriger une question", { ask: true }],
    ["j'ai trouvé 12 mètres", null],
    ["la réponse est 3,03 s", null],
    ["pourquoi on divise par g ?", null],
    ["", null],
  ])("« %s » → %j", (words, found) => {
    expect(correctionRequest(words)).toEqual(found);
  });

  it("the questions of the statement are counted; a number said is read", () => {
    const statement = (text: string) => ({ beats: [{ do: [{ do: "draw", el: { type: "text", id: "t", text } }] }] });
    expect(questionCount(statement("Un train roule à 30 m/s. 1) Quelle distance en 10 s ? 2) En combien de temps fait-il 900 m ?"))).toBe(2);
    expect(questionCount(statement("Calcule la distance parcourue en 10 s."))).toBe(1);
    expect(questionCount({ beats: [{ do: [{ do: "draw", el: { type: "list", id: "l", items: ["1) a", "2) b", "3) c"] } }] }] })).toBe(3);
    expect(questionCount(undefined)).toBe(1);
    expect([questionNumber("Question 2"), questionNumber("la première"), questionNumber("la 3"), questionNumber("euh")]).toEqual([2, 1, 3, 0]);
    expect(SEARCH_QUICK).toEqual(["Corriger une question", "Tout corriger"]);
  });
});

describe("R48 A: the last line of the programme is ticked by the tutor", () => {
  it("until then the board of a finished lesson shows it in progress", () => {
    const aside = { current: 5, p: 1, ended: true };
    const state = { els: [{ id: "g_prog", aside }, { id: "t" }] } as unknown as BoardState;
    const open = planBeforeEnd(state);
    expect(open.els[0].aside).toEqual({ current: 5, p: 1, ended: false });
    expect(planBeforeEnd(open)).toBe(open); // nothing to hold
  });
});

describe("R48 B: « oui » to the exercise offered, then the board loaded for ever", () => {
  const step = (id: string): Step => ({ id, beats: [{ say: id, do: [] }] }) as unknown as Step;
  const plan = (ids: string[]) => ids.map((id) => ({ id, title: id, kind: "explain", dur: 40 }));
  /** A lesson of 3 steps played to its end with the real API (every step stamped with its
   * plan revision), then the exercise: a new plan revision, its first step. */
  const events: FilAction[] = [
    { type: "session", id: "f" },
    { type: "header", header: { title: "t", plan: plan(["s1", "s2", "s3"]) } as never },
    { type: "step", step: step("s1") },
    { type: "ask", at: "s1", hold: false }, filAnswer("suite", "s1", { type: "step", step: step("s2"), revision: 0 }),
    { type: "ask", at: "s2", hold: false }, filAnswer("suite", "s2", { type: "step", step: step("s3"), revision: 0 }),
    { type: "ask", at: "s3", hold: false }, filAnswer("suite", "s3", { type: "end", revision: 0 }),
    { type: "replan", after: "s3", plan: plan(["s1", "s2", "s3", "s4"]) as never, revision: 1 },
    { type: "ask", at: "s3", hold: true }, filAnswer("suite", "s3", { type: "step", step: step("s4"), revision: 1 }, true),
  ];

  it("the statement of the exercise is playable (before: stuck at step 2 for ever)", () => {
    const st = events.reduce(filReducer, FIL_START);
    expect(st.steps.map((s) => s.id)).toEqual(["s1", "s2", "s3", "s4"]);
    expect(st.lessonRev).toBe(1);
    expect(st.revs).toMatchObject({ s2: 1, s3: 1, s4: 1 }); // the steps kept are of the new plan
    expect(playable(st, 4, st.rev)).toBe(4);
  });

  it("a step of the old plan that comes late is still never played", () => {
    let st = events.slice(0, 5).reduce(filReducer, FIL_START); // s1, s2; s3 being written
    st = filReducer(st, { type: "ask", at: "s2", hold: false });
    st = filReducer(st, { type: "replan", after: "s2", plan: plan(["s1", "s2", "s9"]) as never, revision: 1 });
    st = filReducer(st, filAnswer("suite", "s2", { type: "step", step: step("s3"), revision: 0 }));
    expect(st.steps.map((s) => s.id)).toEqual(["s1", "s2"]);
    expect(playable(st, 2, st.rev)).toBe(2);
  });
});
