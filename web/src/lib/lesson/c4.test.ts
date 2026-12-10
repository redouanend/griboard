// C4: step 1 comes by its first beat alone (validated), then whole with the same first beat.
import { describe, expect, it } from "vitest";

import { FIL_START, filReducer, playable, type FilAction } from "./fil";

const beat = (say: string) => ({ say, do: [] });
const step = (id: string, says: string[]) => ({ id, kind: "explain", beats: says.map(beat) }) as never;
const header = { version: 1, lang: "fr", layout: "cahier", title: "T", mode: "notion", plan: [{ id: "s1", title: "Un", kind: "explain", dur: 30 }, { id: "s2", title: "Deux", kind: "explain", dur: 30 }] } as never;

const run = (...actions: FilAction[]) => actions.reduce(filReducer, FIL_START);

describe("C4: the first beat of step 1 alone", () => {
  it("is played, and the lesson never leaves step 1 until it is whole", () => {
    const s = run({ type: "header", header }, { type: "temps", step: step("s1", ["Bonjour."]) });
    expect(s.steps).toHaveLength(1);
    expect(s.partial).toBe("s1");
    expect(playable(s, 1, s.rev)).toBe(1);
    // a step after it (never before step 1 is whole) would still not play
    const ahead = { ...s, steps: [...s.steps, step("s2", ["x"])] };
    expect(playable(ahead, 2, s.rev)).toBe(1);
  });

  it("is replaced by the whole step 1, which then plays on", () => {
    const s = run(
      { type: "header", header },
      { type: "temps", step: step("s1", ["Bonjour."]) },
      { type: "step", step: step("s1", ["Bonjour.", "Ensuite.", "Enfin."]) },
    );
    expect(s.partial).toBeNull();
    expect(s.steps[0].beats).toHaveLength(3);
    expect(s.rev).toBe(3);
  });

  it("without it, step 1 comes whole as before", () => {
    const s = run({ type: "header", header }, { type: "step", step: step("s1", ["a", "b"]) });
    expect(s.partial).toBeUndefined();
    expect(s.steps[0].beats).toHaveLength(2);
    // a second step 1 never replaces the first one
    const again = filReducer(s, { type: "step", step: step("s1", ["c"]) });
    expect(again.steps[0].beats).toHaveLength(2);
  });
});
