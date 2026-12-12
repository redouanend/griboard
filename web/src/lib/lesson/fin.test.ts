import { describe, expect, it } from "vitest";
import { END_QUESTION, END_SILENCE_MS, PRACTICE_QUESTION, PRACTICE_QUICK, endAnswer, practiceAnswer } from "./fin";

describe("R28: « Tu as besoin d'autre chose ? » before the board closes", () => {
  it("« non », « c'est bon, merci » or nothing (5 s of silence): the end", () => {
    expect(END_QUESTION).toBe("Tu as besoin d'autre chose ?");
    expect(END_SILENCE_MS).toBe(5000);
    for (const w of ["", "non", "Non merci.", "c'est bon, merci !", "euh non c'est tout"]) expect(endAnswer(w)).toBe("fin");
  });
  it("anything else is an intervention", () => {
    for (const w of ["oui, explique la dérivée seconde", "tu peux refaire l'exemple ?", "non attends, une question"]) expect(endAnswer(w)).toBe("autre");
  });
});

describe("X1: the practice exercise offered at the end of each board", () => {
  it("the question and its quick answers", () => {
    expect(PRACTICE_QUESTION).toBe("Tu veux un exercice d'entraînement ?");
    expect(PRACTICE_QUICK).toEqual(["Oui", "Non merci"]);
  });
  it("read by the code like the API (demandes.practice_answer)", () => {
    for (const w of ["oui", "Oui !", "ouais vas-y", "d'accord", "euh oui", "encore un"]) expect(practiceAnswer(w)).toBe("oui");
    for (const w of ["", "non", "Non merci", "euh", "pas maintenant"]) expect(practiceAnswer(w)).toBe("non");
    for (const w of ["arrête", "c'est bon", "stop"]) expect(practiceAnswer(w)).toBe("fin");
    for (const w of ["oui mais plus difficile avec des fractions", "je comprends pas la dérivée"]) expect(practiceAnswer(w)).toBe("autre");
  });
});
