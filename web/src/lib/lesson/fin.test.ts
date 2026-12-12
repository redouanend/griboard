import { describe, expect, it } from "vitest";
import { END_QUESTION, END_SILENCE_MS, endAnswer } from "./fin";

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
