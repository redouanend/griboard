import { describe, expect, it } from "vitest";
import { reactionTo, repeatsReaction } from "./chat";
import { CutFlow } from "./cutflow";
import { BargeGate, CUT_MIN_MS, isEcho, studentWords } from "./interrupt";
import { SpokenLog } from "./spoken";

const TUTOR = "Donc on dérive chaque terme, et le 3x² devient 6x : le 2 passe devant et on enlève 1 à l'exposant.";
const ANSWER = "D'accord. Voyons comment faire ça par un autre moyen.";

describe("S13w: the tutor's own voice is never the student (the trial of 07/12)", () => {
  it("the cause: the tutor's voice misheard, word after word, leaves nothing", () => {
    // the bar showed « comment ça par un autre mot »: the first word alone was not an echo
    // (S13r: one word must be exact; here « comme » for « comment »), it cut the tutor, and
    // the rest was written unfiltered
    const log = new SpokenLog(() => 0);
    log.start(ANSWER);
    const gate = new BargeGate();
    let t = 0;
    for (const heard of ["comme", "comment ça", "comment ça par", "comment ça par un autre", "comment ça par un autre mot"]) {
      const words = log.student(heard, TUTOR);
      expect(gate.feed(words, (t += 150)), heard).toBe(false);
    }
    expect(log.student("comment ça par un autre mot", TUTOR)).toBe("");
    expect(log.student("on dérive chaque terme et le 3x² devient", "")).not.toBe("");
    expect(log.student("on dérive chaque terme et le 3x² devient", TUTOR)).toBe("");
  });

  it("the student is heard: a question that reuses words of the tutor's sentence is not an echo", () => {
    // the bag of words (S13r) threw it away: 60 % of its words were somewhere in the sentence
    for (const q of ["attends pourquoi le 2 descend devant", "pourquoi on enlève 1", "c'est quoi un exposant", "je comprends pas le 6x"]) {
      expect(isEcho(q, TUTOR), q).toBe(false);
      expect(studentWords(q, [TUTOR, ANSWER]), q).toBe(q);
    }
  });

  it("the tutor's words then the student's: only the student's are kept", () => {
    expect(studentWords("donc on dérive chaque terme attends pourquoi le 2", [TUTOR])).toBe("attends pourquoi le 2");
    expect(studentWords("donc on dérive chaque terme et le", [TUTOR])).toBe("");
  });

  it("less sensitive: 2 words, or one word that stays 600 ms; a cough or « euh » never cut", () => {
    const gate = new BargeGate();
    expect(gate.feed("euh", 0)).toBe(false);
    expect(gate.feed("euh hum", 2000)).toBe(false);
    expect(gate.feed("", 2100)).toBe(false);
    expect(gate.feed("attends", 3000)).toBe(false);
    expect(gate.feed("attends", 3000 + CUT_MIN_MS - 50)).toBe(false);
    expect(gate.feed("attends", 3000 + CUT_MIN_MS)).toBe(true);
    gate.reset();
    expect(gate.feed("euh pourquoi", 5000)).toBe(false);
    expect(gate.feed("euh pourquoi le", 5100)).toBe(true);
  });
});

describe("S13w: one fixed sequence after a cut", () => {
  it("silence, reaction, answer, check, back, lesson: always in this order", () => {
    const flow = new CutFlow(() => 0);
    expect(flow.phase).toBe("lesson");
    const gen = flow.cut();
    expect(flow.phase).toBe("silence");
    expect(flow.begin()).toBe(gen); // the question sent belongs to this cut
    expect(flow.to(gen, "reaction")).toBe(true);
    expect(flow.to(gen, "answer")).toBe(true);
    expect(flow.to(gen, "answer")).toBe(false); // one answer only
    expect(flow.to(gen, "reaction")).toBe(false); // never backwards
    expect(flow.to(gen, "back")).toBe(true); // the check is optional
    expect(flow.to(gen, "check")).toBe(false);
    expect(flow.end(gen)).toBe(true);
    expect(flow.log.map((m) => m.phase)).toEqual(["silence", "reaction", "answer", "back", "lesson"]);
    expect(flow.to(gen, "answer")).toBe(false); // the lesson plays: nothing more of it
  });

  it("a new cut during the answer replaces it: what was left of it is dropped", () => {
    const flow = new CutFlow(() => 0);
    const first = flow.cut();
    flow.to(first, "reaction");
    flow.to(first, "answer");
    const second = flow.cut();
    expect(flow.live(first)).toBe(false);
    expect(flow.to(first, "check")).toBe(false);
    expect(flow.to(first, "back")).toBe(false);
    expect(flow.end(first)).toBe(false); // the lesson never resumes under the new answer
    expect(flow.phase).toBe("silence");
    expect(flow.to(second, "answer")).toBe(true);
    expect(flow.end(second)).toBe(true);
  });

  it("a question typed or a raised hand starts its own sequence", () => {
    const flow = new CutFlow(() => 0);
    const gen = flow.begin();
    expect(flow.phase).toBe("silence");
    flow.to(gen, "answer");
    expect(flow.begin()).not.toBe(gen); // « non » to the check: one more explanation, a new sequence
  });
});

describe("S13w: a reaction that fits, or none", () => {
  it.each([
    ["pourquoi le 2 descend devant ?", "bonne_question"],
    ["comment on trouve la dérivée", "bonne_question"],
    ["est-ce que ça marche avec x cube", "bonne_question"],
    ["je comprends pas", "autrement"],
    ["j'ai rien compris à cette étape", "autrement"],
    ["mais non c'est faux", "voyons"],
    ["je suis pas d'accord avec ça", "voyons"],
    ["ah oui c'est comme pour les carrés", "ecoute"],
    ["on l'a déjà vu en cours", "ecoute"],
    ["euh", null], // noise
    ["hum hum", null],
    ["pourquoi", null], // too short to be sure
    ["mais", null],
    ["pourquoi est-ce que le", null], // a sentence cut
    ["et si on prend un", null],
    ["le 2", null],
  ] as const)("« %s » → %s", (text, reaction) => {
    expect(reactionTo(text)).toBe(reaction);
  });

  it("the first sentence never repeats the reaction", () => {
    expect(repeatsReaction("Bonne question…", "Bonne question ! Tu demandes pourquoi le 2 descend.")).toBe(true);
    expect(repeatsReaction("Ah, bonne question…", "Bonne question, regarde.")).toBe(false);
    expect(repeatsReaction("Bonne question…", "Tu demandes pourquoi le 2 descend.")).toBe(false);
    expect(repeatsReaction("", "Bonne question.")).toBe(false);
    expect(repeatsReaction("D'accord…", "D'accord, regarde.")).toBe(true);
  });
});
