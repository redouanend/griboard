// V1 (DECISIONS 10/12 17 h 50): the programme is only written, not read, when step 1 is ready
// (its voice there); otherwise it is read (no blank while step 1 is coming).
import { describe, expect, it } from "vitest";

import { FIL_START, type FilState } from "./fil";
import { isQuietProgramme, openingScenario, PROGRAMME, quietProgramme } from "./opening";

const header = {
  version: 1, lang: "fr", layout: "cahier", title: "Le réservoir", mode: "exercise",
  plan: [{ id: "s1", title: "Le problème", kind: "explain", dur: 30 }, { id: "s2", title: "Le calcul", kind: "explain", dur: 30 }],
} as unknown as NonNullable<FilState["header"]>;
const s1 = { id: "s1", kind: "explain", beats: [{ say: "On commence.", do: [] }] } as unknown as FilState["steps"][number];
const start = ["Aujourd'hui, on voit le réservoir.", "On va voir deux choses : le problème et le calcul."];

describe("V1: the programme written without being read when step 1 is ready", () => {
  it("step 1 ready: one beat, the title said, the title and the plan written together", () => {
    const fil: FilState = { ...FIL_START, header, steps: [s1] };
    const sc = openingScenario(fil, { hello: "Bonjour !", start }, { mode: "exercise" }, true)!;
    const prog = sc.steps.find((s) => s.id === PROGRAMME)!;
    expect(prog.beats.map((b) => b.say)).toEqual([start[0]]);
    const drawn = (prog.beats[0].do ?? []).map((a) => (a as { el: { id: string } }).el.id);
    expect(drawn).toEqual(["g_titre", "g_prog_t", "g_prog"]);
    expect(isQuietProgramme(prog)).toBe(true);
  });

  it("step 1 not ready: read as before (title, then the plan said)", () => {
    const fil: FilState = { ...FIL_START, header, steps: [] };
    const sc = openingScenario(fil, { hello: "Bonjour !", start }, { mode: "exercise" })!;
    const prog = sc.steps.find((s) => s.id === PROGRAMME)!;
    expect(prog.beats.map((b) => b.say)).toEqual(start);
    expect(isQuietProgramme(prog)).toBe(false);
  });

  it("ready means step 1 there with its voice (voice off: there is enough)", () => {
    expect(quietProgramme(undefined, () => true)).toBe(false);
    expect(quietProgramme(s1, () => false)).toBe(false);
    expect(quietProgramme(s1, (id) => id === "s1")).toBe(true);
  });
});
