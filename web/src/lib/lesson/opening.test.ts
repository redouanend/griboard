import { describe, expect, it } from "vitest";

import { FIL_START, type FilState } from "./fil";
import { ACCUEIL, openingCount, openingScenario, PROGRAMME } from "./opening";
import { passages, programme } from "./transitions";

const header = {
  version: 1, lang: "fr", layout: "cahier", title: "Le réservoir", mode: "exercise",
  plan: [{ id: "s1", title: "Le problème", kind: "explain", dur: 30 }, { id: "s2", title: "Le calcul", kind: "explain", dur: 30 }],
} as unknown as NonNullable<FilState["header"]>;
const s1 = { id: "s1", kind: "explain", beats: [{ say: "On commence.", do: [{ do: "section", title: "1. Le problème" }] }] } as unknown as FilState["steps"][number];
const s2 = { id: "s2", kind: "explain", beats: [{ say: "On calcule.", do: [{ do: "section", title: "2. Le calcul" }] }] } as unknown as FilState["steps"][number];

describe("S11g2: the lesson starts on the board", () => {
  it("nothing before the session; the greeting alone before the header", () => {
    expect(openingScenario(FIL_START, { hello: "", start: [] }, { mode: "exercise" })).toBeNull();
    const early = openingScenario(FIL_START, { hello: "Bonjour Ana !", start: [] }, { mode: "exercise" })!;
    expect(early.steps.map((s) => s.id)).toEqual([ACCUEIL]);
    expect(early.steps[0].beats[0].say).toBe("Bonjour Ana !");
    expect(early.header.plan.map((p) => p.id)).toEqual([ACCUEIL]);
  });

  it("S11h: the greeting has two beats: « Bonjour … ! », then the tutor's sentence", () => {
    const sc = openingScenario(FIL_START, { hello: "Bonjour Ana !", wait: "Installe-toi, je prépare le tableau…", start: [] }, { mode: "exercise" })!;
    expect(sc.steps[0].beats.map((b) => b.say)).toEqual(["Bonjour Ana !", "Installe-toi, je prépare le tableau…"]);
    const fil: FilState = { ...FIL_START, header, steps: [s1] };
    const full = openingScenario(fil, { hello: "Bonjour !", wait: "Une seconde.", start: [] }, { mode: "exercise" })!;
    expect(full.steps[0].beats).toHaveLength(2);
    expect(openingScenario(FIL_START, { hello: "Bonjour !", wait: "", start: [] }, { mode: "exercise" })!.steps[0].beats).toHaveLength(1);
  });

  it("then the title and « Au programme » written by the player, before step 1", () => {
    const fil: FilState = { ...FIL_START, header, steps: [s1, s2] };
    const start = ["Aujourd'hui, on voit le réservoir.", "Au programme. D'abord, le problème. Enfin, le calcul."];
    const sc = openingScenario(fil, { hello: "Bonjour !", start }, { mode: "exercise" })!;
    expect(sc.steps.map((s) => s.id)).toEqual([ACCUEIL, PROGRAMME, "s1", "s2"]);
    expect(sc.header.plan.map((p) => p.id)).toEqual([ACCUEIL, PROGRAMME, "s1", "s2"]);
    expect(openingCount(sc.steps)).toBe(2);
    const prog = sc.steps[1];
    expect(prog.beats.map((b) => b.say)).toEqual(start);
    const list = prog.beats[1].do!.find((a) => a.do === "draw" && a.el.type === "list") as { el: { items: string[]; aside: boolean } };
    expect(list.el).toMatchObject({ items: ["Le problème", "Le calcul"], aside: true });
    // the passages through the plan use it: one before s2 (the first section is s1's)
    expect(programme(sc)).toEqual({ id: "g_prog", step: 1 });
    expect(passages(sc)).toEqual([{ step: 3, beat: null }]);
  });
});

describe("S13q: the opening steps fit the format", () => {
  it("the title of a long document is clipped in the provisional header", () => {
    const s = openingScenario(FIL_START, { hello: "Bonjour !", start: [], title: "Un document au titre interminable ".repeat(10) }, { mode: "notion" });
    expect(s!.header.title.length).toBeLessThanOrEqual(120);
  });
});

describe("S13q: the notebook view behind an annex page", () => {
  it("is the last shot not on an annex page", async () => {
    const { mainViewAt } = await import("./annex");
    const isAnnex = (v: readonly number[]) => v[1] >= 50_000;
    const shots = [{ view: [0, 0, 1600, 900] }, { view: [0, 400, 1600, 900] }, { view: [0, 100_000, 1600, 900] }, { view: [0, 100_300, 1600, 900] }] as { view: [number, number, number, number] }[];
    expect(mainViewAt(shots, 3, isAnnex)).toEqual([0, 400, 1600, 900]);
    expect(mainViewAt(shots, 0, isAnnex)).toEqual([0, 0, 1600, 900]);
  });
});
