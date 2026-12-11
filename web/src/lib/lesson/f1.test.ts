// F1: every step beat by beat, the acknowledgement of an intervention, the fluidity measured.
import { describe, expect, it } from "vitest";

import { ACK_AFTER_MS, AckGate, ackDelay, ackKind, ackSituation } from "./accuse";
import { FIL_START, filAnswer, filReducer, filTemps, playable, type FilAction } from "./fil";
import { FluidityMeter, GEL_MS, percentile } from "./fluidite";
import { SITUATIONS } from "./tutors";

const beat = (say: string) => ({ say, do: [] });
const step = (id: string, says: string[]) => ({ id, kind: "explain", beats: says.map(beat) }) as never;
const header = {
  version: 1, lang: "fr", layout: "cahier", title: "T", mode: "notion",
  plan: [{ id: "s1", title: "Un", kind: "explain", dur: 30 }, { id: "s2", title: "Deux", kind: "explain", dur: 30 }, { id: "s3", title: "Trois", kind: "explain", dur: 30 }],
} as never;
const run = (...actions: FilAction[]) => actions.reduce(filReducer, FIL_START);
const started = () => run({ type: "header", header }, { type: "step", step: step("s1", ["a", "b"]) });

describe("F1: a step beat by beat", () => {
  it("plays the beats of the next step as they come, never past it until it is whole", () => {
    let s = filReducer(started(), { type: "ask", at: "s1", hold: false });
    s = filReducer(s, filTemps("suite", "s1", { type: "temps", step: step("s2", ["Un."]) })!);
    expect(s.steps.map((st) => st.id)).toEqual(["s1", "s2"]);
    expect(s.partial).toBe("s2");
    expect(s.busy).toBe(1); // the call is still in flight
    // a step after it (never before s2 is whole) would not play
    expect(playable({ ...s, steps: [...s.steps, step("s3", ["x"])] }, 3, s.rev)).toBe(2);
    s = filReducer(s, filTemps("suite", "s1", { type: "temps", step: step("s2", ["Un.", "Deux."]) })!);
    expect(s.steps[1].beats).toHaveLength(2);
    s = filReducer(s, filAnswer("suite", "s1", { type: "step", step: step("s2", ["Un.", "Deux.", "Trois."]) }));
    expect(s.partial).toBeNull();
    expect(s.busy).toBe(0);
    expect(s.steps[1].beats).toHaveLength(3);
  });

  it("places the beats of a mini-step where the mini-step goes, its cut included", () => {
    const split = { head: step("s1", ["a"]), tail: step("q1t", ["b"]), beat: 0 };
    let s = filReducer(started(), { type: "ask", at: "s1", hold: true });
    const line = { type: "temps", step: step("q1", ["Je t'explique."]), split, after: "s1" };
    s = filReducer(s, filTemps("question", "s1", line)!);
    s = filReducer(s, filTemps("question", "s1", { ...line, step: step("q1", ["Je t'explique.", "Voilà."]) })!);
    expect(s.steps.map((st) => st.id)).toEqual(["s1", "q1", "q1t"]);
    expect(s.partial).toBe("q1");
    expect(s.holding).toBe(1); // the lesson still waits for the whole answer
    s = filReducer(s, filAnswer("question", "s1", { type: "step", step: step("q1", ["Je t'explique.", "Voilà.", "Fin."]), split }, true));
    expect(s.partial).toBeNull();
    expect(s.holding).toBe(0);
    expect(s.steps.map((st) => st.id)).toEqual(["s1", "q1", "q1t"]);
  });

  it("puts the cut step back whole when the cut was given up", () => {
    const split = { head: step("s1", ["a"]), tail: step("q1t", ["b"]), beat: 0 };
    let s = filReducer(started(), { type: "ask", at: "s1", hold: true });
    s = filReducer(s, filTemps("question", "s1", { type: "temps", step: step("q1", ["x"]), split })!);
    s = filReducer(s, filAnswer("question", "s1", { type: "step", step: step("q1", ["x", "y"]), entiere: step("s1", ["a", "b"]) }, true));
    expect(s.steps.map((st) => st.id)).toEqual(["s1", "q1"]);
    expect(s.steps[0].beats).toHaveLength(2);
  });

  it("drops the beats of an older plan", () => {
    const s = { ...started(), lessonRev: 2 };
    const out = filReducer(s, filTemps("suite", "s1", { type: "temps", step: step("s2", ["x"]), revision: 1 })!);
    expect(out).toBe(s);
  });
});

describe("F1: the acknowledgement", () => {
  it("is chosen by the kind of what the student said", () => {
    expect(ackKind("pourquoi on divise par deux ?")).toBe("question");
    expect(ackKind("C'est quoi une dérivée")).toBe("question");
    expect(ackKind("je comprends pas")).toBe("incompris");
    expect(ackKind("J’ai pas compris pourquoi ?")).toBe("incompris");
    expect(ackKind("explique-moi encore")).toBe("demande");
    expect(ackKind("tu peux me montrer un exemple")).toBe("demande");
    for (const nothing of ["ok", "merci !", "oui", "attends", "12", "la réponse B"]) expect(ackKind(nothing)).toBeNull();
    expect(ackSituation("incompris")).toBe("accuse_incompris");
    for (const k of ["question", "demande", "incompris"] as const) expect(SITUATIONS).toContain(ackSituation(k));
  });

  it("is never said for two interventions in a row", () => {
    const gate = new AckGate();
    expect(gate.may("question")).toBe(true);
    gate.done(true);
    expect(gate.may("question")).toBe(false);
    gate.done(false);
    expect(gate.may("demande")).toBe(true);
    expect(gate.may(null)).toBe(false);
  });

  it("waits 1.2 s from the end of the speech", () => {
    expect(ACK_AFTER_MS).toBe(1200);
    expect(ackDelay(null)).toBe(1200);
    expect(ackDelay(500)).toBe(700);
    expect(ackDelay(3000)).toBe(0);
  });
});

describe("F1: the fluidity measured", () => {
  it("counts the waits between steps and between beats, and the freezes", () => {
    const m = new FluidityMeter(new Set(["accueil"]));
    m.tick(true, "accueil", 0); // the opening: never counted
    m.tick(false, "s1", 500);
    m.tick(false, "s2", 1000); // no wait: 0 ms
    m.tick(true, "s2", 2000);
    m.tick(false, "s2", 2600); // between two beats of s2
    m.tick(true, "s2", 3000);
    m.tick(false, "s3", 3900); // between s2 and s3
    m.frame(GEL_MS - 1);
    m.frame(450);
    expect(m.report()).toEqual({
      attentes: [{ kind: "etape", ms: 0 }, { kind: "temps", ms: 600 }, { kind: "etape", ms: 900 }],
      gels: 1, pire_gel_ms: 450,
    });
  });

  it("gives percentiles by nearest rank", () => {
    expect(percentile([], 50)).toBeNull();
    expect(percentile([3, 1, 2], 50)).toBe(2);
    expect(percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 100], 95)).toBe(100);
  });
});
