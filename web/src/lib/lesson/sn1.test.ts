// SN1: pauses by the meaning of the beat, beats said in a group, reactions without repetition.
import { describe, expect, it } from "vitest";

import type { Segment } from "@/lib/board/timing";

import { reactionTo } from "./chat";
import { GribouPicker } from "./gribou";
import { freshVariant, RECENT, RelancePicker, type Tutor } from "./tutors";
import { audioCommand, pauseKind, PAUSES, readStepVoice, withVoice, type StepVoice, type VoiceMap } from "./voice";

const seg = (index: number, say: string, over: Partial<Segment> = {}): Segment => ({ step: 0, stepId: "e1", kind: "beat", index, say, dur: 3, acts: [], ...over });
const act = (d: string) => [{ act: { do: d, id: "r" }, at: 0, dur: 0.2 }] as unknown as Segment["acts"];

describe("pauses by the meaning (SN1)", () => {
  it("names the pause from what the player knows", () => {
    expect(pauseKind(seg(0, "Voici le résultat."), seg(1, "", { kind: "ask" }))).toBe("before");
    expect(pauseKind(seg(0, "On calcule."), seg(1, "Et voilà.", { acts: act("box") }))).toBe("before");
    expect(pauseKind(seg(0, "On calcule."), seg(1, "Passons à la suite.", { acts: act("section") }))).toBe("before");
    expect(pauseKind(seg(0, "Ce nombre s'appelle la raison."), seg(1, "Elle vaut 2."))).toBe("definition");
    expect(pauseKind(seg(0, "On encadre.", { acts: act("box") }), seg(1, "Regarde."))).toBe("definition");
    expect(pauseKind(seg(0, "On dérive."), seg(1, "Donc la vitesse est constante."))).toBe("linked");
    expect(pauseKind(seg(0, "On obtient :"), seg(1, "Le volume."))).toBe("linked");
    expect(pauseKind(seg(0, "On dérive."), seg(1, "Le volume change."))).toBe("plain");
    expect(pauseKind(seg(0, "Fin."), seg(0, "Suite.", { stepId: "e2" }))).toBe("plain");
    expect(pauseKind(seg(0, "Fin."), undefined)).toBe("plain");
  });

  it("gives each beat the pause of its kind, the default one otherwise", () => {
    const lesson = [seg(0, "On dérive."), seg(1, "Donc ça monte."), seg(2, "Le niveau change."), seg(3, "Regarde."), seg(0, "", { kind: "ask" })];
    const beat = { url: "/a.mp3", duration: 2, words: null };
    const voices: VoiceMap = new Map<string, StepVoice>([["e1", { sig: "", beats: [beat, beat, beat, beat], solution: [] }]]);
    const out = withVoice(lesson, voices, 0.6, 1.2, PAUSES);
    expect(out.slice(0, 4).map((s) => +(s.dur - 2).toFixed(2))).toEqual([0.3, 0.6, 0.6, 0.7]);
    // the pauses stay settable: nothing longer than what the configuration says
    const flat = withVoice(lesson, voices, 0.6, 1.2, { linked: 0.6, definition: 0.6, before: 0.6 });
    expect(flat.slice(0, 4).every((s) => Math.abs(s.dur - 2.6) < 1e-9)).toBe(true);
  });
});

describe("beats said in a group (SN1, off by default)", () => {
  it("plays each beat from its place in the file and takes the voice's own silence off the pause", () => {
    const raw = { type: "voice", beats: [
      { url: "/g.mp3", duration: 2, words: [{ word: "Un.", start: 0.1, end: 1.8 }], start: 0, gap: 0.4 },
      { url: "/g.mp3", duration: 3, words: [{ word: "Deux.", start: 0.2, end: 2.9 }], start: 2, gap: 0 },
      { url: "/b.mp3", duration: 2, words: null },
    ], solution: [] };
    const voice = readStepVoice(raw, "sig") as StepVoice;
    expect(voice.beats[0]).toMatchObject({ start: 0, gap: 0.4 });
    expect(voice.beats[2]).toEqual({ url: "/b.mp3", duration: 2, words: null });
    const lesson = [seg(0, "Un."), seg(1, "Deux."), seg(2, "Trois.")];
    const out = withVoice(lesson, new Map([["e1", voice]]), 0.6, 1.2, PAUSES);
    expect(out[0].dur).toBeCloseTo(2 + 0.6 - 0.4);
    expect(out[1].audio).toEqual({ url: "/g.mp3", duration: 3, from: 2 });
    expect(out[1].words?.[0].start).toBe(0.2); // timed from the start of the beat: the cut is on the right word
    expect(audioCommand(out[1], 1, true)).toEqual({ do: "play", url: "/g.mp3", at: 3 });
    expect(audioCommand(out[1], 3, true)).toEqual({ do: "stop" });
    expect(out[2].audio).toEqual({ url: "/b.mp3", duration: 2 }); // a beat alone: as before
    expect(audioCommand(out[2], 1, true)).toEqual({ do: "play", url: "/b.mp3", at: 1 });
  });
});

describe("reactions without repetition (SN1)", () => {
  const tutor = { relances: { bonne: 6, erreur: 4, ecoute: 2 } } as unknown as Tutor;

  it("never says a reaction twice among the last five", () => {
    let x = 0;
    const picker = new RelancePicker(() => (x = (x * 7 + 3) % 11) / 11);
    const said: string[] = [];
    for (let i = 0; i < 60; i++) said.push(picker.key(tutor, "bonne")!);
    for (let i = 0; i < said.length; i++) expect(said.slice(Math.max(0, i - RECENT), i)).not.toContain(said[i]);
  });

  it("with few variants, takes the one said the longest ago, never the same twice in a row", () => {
    const picker = new RelancePicker(() => 0);
    const said = Array.from({ length: 8 }, () => picker.key(tutor, "ecoute"));
    expect(said).toEqual(["ecoute.0", "ecoute.1", "ecoute.0", "ecoute.1", "ecoute.0", "ecoute.1", "ecoute.0", "ecoute.1"]);
    expect(freshVariant("x", 3, ["x.2", "x.0", "x.1"], () => 0)).toBe(2);
    expect(freshVariant("x", 1, ["x.0"], () => 0)).toBe(0);
    expect(picker.key(tutor, "question")).toBeNull();
  });

  it("Gribou does not repeat itself either", () => {
    const picker = new GribouPicker({ entree: 3, reactions: { juste: 6 } } as never, () => 0.99);
    const said = Array.from({ length: 12 }, () => picker.reaction("juste" as never)!);
    for (let i = 0; i < said.length; i++) expect(said.slice(Math.max(0, i - RECENT), i)).not.toContain(said[i]);
  });

  it("stays quiet when the student said nothing important", () => {
    for (const t of ["ok", "Ok d'accord.", "ah oui je vois", "D'accord, merci !", "oui oui c'est bon", "euh", "mmh ok"]) expect(reactionTo(t)).toBeNull();
    expect(reactionTo("je crois que la dérivée est nulle ici")).toBe("ecoute");
    expect(reactionTo("pourquoi on divise par deux ?")).toBe("bonne_question");
    expect(reactionTo("j'ai rien compris")).toBe("autrement");
  });
});
