import { describe, expect, it } from "vitest";
import { finAnswer, readActions, readFait, readPhrase, SpeechTurn, type ActionsLine, type SaidLine } from "./parole";

/** A turn whose sentences end when the test says so (`end()`), its events in order. */
function rig() {
  const log: string[] = [];
  const ends: (() => void)[] = [];
  const turn = new SpeechTurn({
    say: (line: SaidLine) => {
      log.push(`dit:${line.text}`);
      return new Promise<void>((resolve) => ends.push(() => {
        log.push(`fini:${line.text}`);
        resolve();
      }));
    },
    act: async (line: ActionsLine) => {
      log.push(`actes:${line.acts.map((a) => a.nom).join(",")}`);
    },
  });
  const end = async () => {
    ends.shift()?.();
    await new Promise((r) => setTimeout(r, 0));
  };
  return { log, turn, end };
}
const tick = () => new Promise((r) => setTimeout(r, 0));
const phrase = (text: string, extra: Record<string, unknown> = {}) => ({ type: "phrase", text, voice: { url: `/v/${text.length}` }, index: 0, ...extra });
const ERASE = { type: "actions", tableau: [{ nom: "surligner", cible: "b1" }], ecrire: null, refus: false };

describe("V3: the speech read sentence by sentence", () => {
  it("says the first sentence at once, the next one after it", async () => {
    const { log, turn, end } = rig();
    turn.line(phrase("Bonne question."));
    turn.line(phrase("C'est une pente."));
    await tick();
    expect(log).toEqual(["dit:Bonne question."]); // the first sound before the end of the stream
    await end();
    expect(log).toEqual(["dit:Bonne question.", "fini:Bonne question.", "dit:C'est une pente."]);
  });

  it("carries out the actions at the end of the sentence being said, before the next one", async () => {
    const { log, turn, end } = rig();
    turn.line(phrase("Un."));
    turn.line(phrase("Deux."));
    await tick();
    turn.line(ERASE);
    await end();
    expect(log).toEqual(["dit:Un.", "fini:Un.", "actes:surligner", "dit:Deux."]);
    expect(turn.acted).toBe(true);
    await end();
    await turn.idle();
  });

  it("carries out the actions at once when nothing is said", async () => {
    const { log, turn } = rig();
    turn.line(ERASE);
    await turn.idle();
    expect(log).toEqual(["actes:surligner"]);
  });

  it("a mini-step stops the sentences not begun yet", async () => {
    const { log, turn, end } = rig();
    turn.line(phrase("Je vois."));
    turn.line(phrase("Pas dite."));
    await tick();
    turn.line({ type: "actions", tableau: [], ecrire: { quoi: "x", type: "explication" }, refus: false });
    turn.line(phrase("Pas dite non plus."));
    await end();
    await turn.idle();
    expect(log).toEqual(["dit:Je vois.", "fini:Je vois."]);
    expect(turn.dropped).toEqual(["Pas dite.", "Pas dite non plus."]);
    expect(turn.said).toEqual(["Je vois."]);
  });

  it("stops on its question: a sentence after it is never said", async () => {
    const { log, turn, end } = rig();
    turn.line(phrase("Tu veux dire la dérivée seconde, ou la dérivée en un point ?"));
    turn.line(phrase("Là, on est sur la dérivée en un point."));
    await end();
    await turn.idle();
    expect(log).toEqual(["dit:Tu veux dire la dérivée seconde, ou la dérivée en un point ?", "fini:Tu veux dire la dérivée seconde, ou la dérivée en un point ?"]);
    expect(turn.dropped).toEqual(["Là, on est sur la dérivée en un point."]);
  });

  it("idle() waits for the end of the speech (Gribou and the rest of the answer wait for it)", async () => {
    const { turn, end } = rig();
    let done = false;
    turn.line(phrase("Tu veux dire la dérivée seconde, ou la dérivée en un point ?"));
    void turn.idle().then(() => (done = true));
    await tick();
    expect(done).toBe(false);
    await end();
    await tick();
    expect(done).toBe(true);
  });

  it("the cached reaction comes first, as a sentence", () => {
    expect(readPhrase(phrase("Bravo !", { reaction: true, index: -1 }))).toEqual({ text: "Bravo !", url: "/v/7", reaction: true });
    expect(readPhrase({ type: "phrase", text: " " })).toBeNull();
    expect(readPhrase({ type: "debut", text: "x" })).toBeNull();
  });

  it("reads the actions, the refusal and the cached phrase of the action done", () => {
    expect(readActions(ERASE)).toEqual({ acts: [{ nom: "surligner", cible: "b1" }], writes: false, refused: false });
    expect(readActions({ type: "actions", tableau: [{ nom: "effacer", cible: "a" }], refus: true })).toEqual({ acts: [], writes: false, refused: true });
    expect(readFait({ fait: { cle: "fait_retour.0", text: "On revient à cette étape.", voice: { url: "/f" } } })).toEqual({ text: "On revient à cette étape.", url: "/f" });
    expect(readFait({ fait: null })).toBeNull();
  });

  it("the end is read as the answer of …/intervention (a question cut: the lesson waits)", () => {
    const fin = { type: "fin", dit: "Tu veux dire X, ou Y ?", decision: { reprise: "attendre" }, reponses_rapides: ["X", "Y"], voice: { url: "/x" } };
    const out = finAnswer(fin);
    expect(out.type).toBe("intervention");
    expect(out.voice).toBeNull(); // already said sentence by sentence
    expect(out.reponses_rapides).toEqual(["X", "Y"]);
    expect(finAnswer({ type: "plafond", message: "m" }).type).toBe("plafond");
  });
});
