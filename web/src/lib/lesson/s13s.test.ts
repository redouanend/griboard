import { describe, expect, it } from "vitest";
import { reactionTo, smallTalk } from "./chat";

describe("S13s: an immediate reaction chosen from what was said", () => {
  it("picks the cached reaction by kind of intervention", () => {
    expect(reactionTo("Pourquoi la fréquence augmente ?")).toBe("bonne_question");
    expect(reactionTo("je comprends pas")).toBe("autrement");
    expect(reactionTo("J'ai rien compris à ce passage")).toBe("autrement");
    expect(reactionTo("je suis perdu")).toBe("autrement");
    expect(reactionTo("Mais non, c'est faux")).toBe("voyons");
    expect(reactionTo("je suis pas d'accord avec ça")).toBe("voyons");
    expect(reactionTo("la réponse c'est 12")).toBe("ecoute");
    expect(reactionTo("normalement on l'écrit autrement en cours")).toBe("ecoute");
  });
  it("leaves the small talk to the cached answers without the model", () => {
    expect(smallTalk("attends")).toBe("attends");
    expect(smallTalk("tu m'entends ?")).toBe("entendu");
  });
});
