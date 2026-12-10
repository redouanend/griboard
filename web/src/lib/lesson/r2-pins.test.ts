// R2 (test of 10/12, point 33): requests of an action never pinned « Ta question ».
import { describe, expect, it } from "vitest";

import { actionRequest, askedQuestion, readDecision } from "./chat";

describe("a request of an action is no question", () => {
  it.each(["Attends, je note", "Tu peux aller un peu plus vite ?", "Répète", "Pause", "Ok merci", "C'est bon j'ai compris, explique plutôt le boosting"])("%s", (t) => {
    expect(actionRequest(t)).toBe(true);
  });
  it.each(["Pourquoi on divise par R ?", "Attends, pourquoi on prend la dérivée ?", "C'est quoi le bagging ?", "Je ne vois pas d'où vient le 2"])("%s stays a question", (t) => {
    expect(actionRequest(t)).toBe(false);
  });
  it("the decision unpins: an action, a silence; keeps a question; unknown: no change", () => {
    const d = (intentions: string[], reponse = "repondre") => readDecision({ reponse, reprise: "auto", actions: [], intentions });
    expect(askedQuestion(d(["demande_action"]))).toBe(false);
    expect(askedQuestion(d(["question_cours"], "taire"))).toBe(false);
    expect(askedQuestion(d(["acquiescement"]))).toBe(false);
    expect(askedQuestion(d(["question_cours", "demande_action"]))).toBe(true);
    expect(askedQuestion(d([]))).toBe(null);
  });
});

import { guessSubject } from "@/lib/tableaux/subject";

describe("R2, point 35: machine learning is computer science", () => {
  it.each(["Le boosting", "Le bagging", "Les arbres de décision", "Les forêts aléatoires", "Le perceptron"])("%s", (title) => {
    expect(guessSubject({ title })).toBe("informatique");
  });
  it("a « Bilan » step does not make an economics lesson", () => {
    expect(guessSubject({ title: "La loi d'Ohm", plan: [{ title: "Bilan" }] } as never)).not.toBe("economie");
  });
});
