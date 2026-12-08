import { describe, expect, it } from "vitest";
import { reactionTo } from "./chat";
import { tutorAsked } from "./gribou";
import { cutsTutor, speechEndMs, SPEECH_END_LONG_MS, tutorWord } from "./interrupt";
import { replay, type MicRecording } from "./micReplay";
import { ANSWER_QUIET_MS, shortAnswer, SpokenLog, studentFilter } from "./spoken";

// The trial of 08/12 (no headset, Chrome): noise 0.0004, the student's voice ≈ 0.05, the
// tutor's echo up to 0.40; the sentences and the transcripts are those of the two recordings.
const SIDES = "Les deux côtés qui forment cet angle droit sont les plus courts du triangle. On les appelle les côtés de l'angle droit.";
const SLOPE = "Mais une pente moyenne ne dit pas exactement ce qui se passe au point A. Il faudra donc rapprocher B de A, et c'est ce qu'on fera ensuite.";

function trial(): MicRecording {
  const levels: MicRecording["levels"] = [];
  for (let t = 0; t < 30_000; t += 50) {
    const tutor = t >= 1000 && t < 25_500 ? 1 : 0;
    const student = t >= 23_800;
    // the echo of the tutor comes and goes, up to 0.40
    levels.push([t, student ? 0.05 : tutor ? (t % 400 < 200 ? 0.4 : 0.1) : 0.0004, 0, tutor]);
  }
  return {
    version: 1, startedAt: "2026-12-08T18:26:30.747Z", durationMs: 30_000, mime: "audio/webm", audio: "",
    levels,
    said: [{ t: 1000, end: 25_500, text: SIDES }],
    heard: [
      // 20 s of the tutor alone: its own voice, recognised with mistakes
      { t: 3000, rec: 1, text: "les deux" },
      { t: 3400, rec: 1, text: "les deux côté qui forme" },
      { t: 4200, rec: 1, text: "les deux côté qui forme cet angle" },
      { t: 9000, rec: 2, text: "les plus cours" },
      { t: 9400, rec: 2, text: "les plus cours du triangle" },
      { t: 15_000, rec: 3, text: "on les appelle" },
      { t: 15_600, rec: 3, text: "on les appelle les côtés de langle" },
      // the student
      { t: 24_509, rec: 4, text: "oblig" },
      { t: 24_679, rec: 4, text: "obligatoire" },
      { t: 25_515, rec: 4, text: "obligatoire c'est" },
      { t: 25_866, rec: 4, text: "obligatoire c'est obligatoire" },
    ],
    events: [{ t: 25_520, what: "cut", detail: "obligatoire c'est" }],
  };
}

describe("S13zd, point 1: the tutor is cut at the first word", () => {
  it("the echo at 0.40 never cuts in 20 s; the voice at 0.05 cuts at its first word", () => {
    const r = replay(trial());
    const cuts = r.lines.filter((l) => l.kind.startsWith("coupe"));
    expect(cuts.map((l) => [l.t, l.text])).toEqual([[24_509, "oblig"]]); // it was at 25 515
    expect(r.lines.some((l) => l.t < 23_800 && l.kind.startsWith("coupe"))).toBe(false);
    expect(r.peakTutor).toBeCloseTo(0.4);
  });

  it("the second recording: « je » cuts (it was « je ne peux », 0.6 s later)", () => {
    expect(cutsTutor("je", [SLOPE])).toBe(true);
  });

  it("a word of the tutor's sentence never cuts alone: the next word decides", () => {
    expect(cutsTutor("triangle", [SIDES])).toBe(false);
    expect(cutsTutor("les", [SIDES])).toBe(false);
    expect(cutsTutor("les côtés", [SIDES])).toBe(false);
    expect(cutsTutor("les côtés pourquoi", [SIDES])).toBe(true);
  });

  it("the echo guard: what sounds like the tutor's words is the tutor", () => {
    expect(tutorWord("cours", [SIDES])).toBe(true); // « courts »
    expect(tutorWord("forme", [SIDES])).toBe(true); // « forment »
    expect(tutorWord("triang", [SIDES])).toBe(true); // a word still being recognised
    expect(tutorWord("langle", [SIDES])).toBe(true); // « l'angle »
    expect(tutorWord("fêtes", ["On voit l'effet Doppler."])).toBe(false);
    expect(cutsTutor("les fêtes", ["On voit l'effet Doppler."])).toBe(false); // S13r: « l'effet » misheard
    expect(tutorWord("pourquoi", [SIDES])).toBe(false);
    expect(tutorWord("obligatoire", [SIDES])).toBe(false);
  });

  it("« euh », a cough: never", () => {
    expect(cutsTutor("euh", [SIDES])).toBe(false);
    expect(cutsTutor("hum hum", [])).toBe(false);
  });

  it("« j'ai pas… » is not the end of the sentence", () => {
    expect(speechEndMs("j'ai pas")).toBe(SPEECH_END_LONG_MS);
    expect(speechEndMs("en fait je")).toBe(SPEECH_END_LONG_MS);
  });
});

describe("S13zd, point 2: a short answer while « À toi » waits", () => {
  const QUESTION = "Combien font quatre fois cinq : dix, vingt ou vingt-cinq ?";

  it("the application silent: one word or a number is the answer, as it is", () => {
    let now = 0;
    const log = new SpokenLog(() => now);
    const end = log.start(QUESTION);
    now = 4000;
    end();
    now = 4000 + ANSWER_QUIET_MS;
    expect(log.quietFor()).toBe(true);
    for (const answer of ["20", "vingt", "oui", "non", "je sais pas", "dix"]) {
      const filter = studentFilter(log, () => "", undefined, (w) => shortAnswer(log, w));
      expect(filter(answer), answer).toBe(answer);
    }
    // without it, a word of the question was thrown away as an echo
    expect(studentFilter(log)("vingt")).toBe("");
    // S13i: the whole question read aloud is still not an answer
    expect(studentFilter(log, () => "", undefined, (w) => shortAnswer(log, w))("combien font quatre fois cinq dix vingt ou vingt-cinq")).toBe("");
  });

  it("while Gribou asks, its own question heard back is still not an answer", () => {
    let now = 0;
    const log = new SpokenLog(() => now);
    log.start(QUESTION);
    now = 2000;
    expect(log.quietFor()).toBe(false);
    const echoes: string[] = [];
    const filter = studentFilter(log, () => "", (w) => echoes.push(w), (w) => shortAnswer(log, w));
    expect(filter("combien font quatre fois cinq")).toBe("");
    expect(echoes).toEqual(["combien font quatre fois cinq"]);
    // the echo found stays removed; what the student says next is kept
    expect(filter("combien font quatre fois cinq 20")).toBe("20");
  });

  it("a first word that is also a word of the question does not eat the answer", () => {
    let now = 0;
    const log = new SpokenLog(() => now);
    log.start("Quand le niveau monte, la vitesse de montée de l'eau, elle augmente ou elle diminue ?");
    now = 1000;
    const filter = studentFilter(log);
    expect(filter("elle")).toBe(""); // alone: maybe the question heard back
    expect(filter("elle reste pareille")).toBe("elle reste pareille"); // it was « reste pareille »
    const echo = studentFilter(log);
    expect(echo("quand")).toBe("");
    expect(echo("quand le niveau")).toBe("");
    expect(echo("quand le niveau monte la vitesse")).toBe("");
    expect(echo("quand le niveau monte la vitesse je sais pas")).toBe("je sais pas");
  });

  it("just after a sound (< 1.5 s) the echo filter still applies", () => {
    let now = 0;
    const log = new SpokenLog(() => now);
    const end = log.start(QUESTION);
    now = 4000;
    end();
    now = 4500;
    const filter = studentFilter(log, () => "", undefined, (w) => shortAnswer(log, w));
    expect(filter("vingt")).toBe("");
    expect(filter("vingt 20")).toBe("vingt 20"); // one word alone is judged again with the next ones
    expect(studentFilter(log, () => "", undefined, (w) => shortAnswer(log, w))("trente")).toBe("trente");
  });
});

describe("S13zd, point 3: the reaction fits the whole sentence", () => {
  it.each([
    ["je comprends pas", "autrement"],
    ["non mais j'ai toujours pas compris", "autrement"],
    ["j'ai rien compris à cette étape", "autrement"],
    ["je suis perdu", "autrement"],
    // the trial: a precise question after « j'ai pas compris »: never « autrement »
    ["j'ai pas compris l'exercice porte sur quoi", "ecoute"],
    ["j'ai pas l'exercice porte sur quoi", "ecoute"],
    ["je ne peux pas je comprends pas d'où vient ta formule de thé que tu as donné comment tu l'as calculer", "ecoute"],
    ["je comprends pas pourquoi le 2 descend", "ecoute"],
    ["j'ai pas compris, tu peux me redonner la valeur de la pente entre les deux points", "ecoute"],
    ["pourquoi le 2 descend devant ?", "bonne_question"],
    ["j'ai pas", null], // too short: no reaction (the sentence goes on, see speechEndMs)
  ] as const)("« %s » → %s", (text, reaction) => {
    expect(reactionTo(text)).toBe(reaction);
  });
});

describe("S13zd, point 4: a question is said once", () => {
  const ASK = "Combien mesure l'hypoténuse du triangle de côtés $3$ et $4$ ?";

  it("the tutor's last sentence asked it: Gribou does not ask it again", () => {
    expect(tutorAsked("On connaît les deux côtés. À toi : combien mesure l'hypoténuse de ce triangle ?", ASK)).toBe(true);
    expect(tutorAsked("Alors, combien mesure l'hypoténuse ?", ASK)).toBe(true);
  });

  it("anything else: Gribou asks", () => {
    expect(tutorAsked("On connaît les deux côtés de l'angle droit.", ASK)).toBe(false);
    expect(tutorAsked("Tu vois l'idée ?", ASK)).toBe(false); // a question, not this one
    expect(tutorAsked("Combien mesure l'hypoténuse ? On va le calculer ensemble.", ASK)).toBe(false); // not the last sentence
    expect(tutorAsked("", ASK)).toBe(false);
    expect(tutorAsked("Et ensuite ?", "$x$ ?")).toBe(false);
  });
});
