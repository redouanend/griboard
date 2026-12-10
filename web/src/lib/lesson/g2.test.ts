// G2: Gribou alive. The notches of the start screen (simulated events), its three sizes in
// the lesson, its peek from the bottom edge.
import { describe, expect, it } from "vitest";

import { bottomPeekSpot, PEEK_SHOWN_BAS, waitPose } from "./gribou-anim";
import { overlaps, type Rect } from "./gribou-place";
import { gribouSize, scaleOfAct, SIZE_SCALE, sizeOfAct, thinksNow } from "./gribou-size";
import { currentNotch, pagesText, readingLabel, readProgress, startNotches, startScreen, type StartFacts } from "./gribou-start";

const NOTHING: StartFacts = { document: true, course: true, pages: [], read: false, plan: false, board: false, voiceOn: true, voice: false };
const ticked = (f: StartFacts) => startNotches(f).filter((n) => n.done).map((n) => n.key);

describe("G2: the notches of the start", () => {
  it("four notches with a document and the voice, in the order of the server", () => {
    const n = startNotches(NOTHING);
    expect(n.map((x) => x.key)).toEqual(["lecture", "plan", "tableau", "voix"]);
    expect(n.map((x) => x.label)).toEqual(["Je lis ton cours", "J'écris le plan", "Je prépare le tableau", "Je chauffe ma voix"]);
    expect(n.every((x) => !x.done)).toBe(true);
    expect(currentNotch(n)).toBe("lecture");
  });
  it("a notch is ticked only by its own event, in turn (simulated start)", () => {
    // the events of a start, one after the other: what the browser knows after each
    const steps: [string, Partial<StartFacts>][] = [
      ["progression", { pages: [3, 4] }],
      ["lecture", { read: true }],
      ["header", { plan: true }],
      ["preparer (programme)", { board: true }],
      ["voix du programme", { voice: true }],
    ];
    let f = NOTHING;
    const seen: string[][] = [];
    for (const [, change] of steps) {
      f = { ...f, ...change };
      seen.push(ticked(f));
    }
    expect(seen).toEqual([[], ["lecture"], ["lecture", "plan"], ["lecture", "plan", "tableau"], ["lecture", "plan", "tableau", "voix"]]);
    expect(startNotches({ ...NOTHING, pages: [3, 4] })[0].label).toBe("Je lis ton cours (pages 3 et 4)");
    expect(currentNotch(startNotches(f))).toBeNull();
    // the voice there before the board is laid out: ticked once the board is (left to right)
    expect(ticked({ ...NOTHING, read: true, plan: true, voice: true })).toEqual(["lecture", "plan"]);
    expect(ticked({ ...NOTHING, plan: true })).toEqual([]); // the reading first
  });
  it("the pages being read, said in words; never a share", () => {
    expect(pagesText([5])).toBe("page 5");
    expect(pagesText([3, 4])).toBe("pages 3 et 4");
    expect(pagesText([7, 3, 4, 5, 6])).toBe("pages 3 à 7");
    expect(pagesText([2, 5, 6])).toBe("pages 2, 5 et 6");
    expect(pagesText([0, -1])).toBe("");
    expect(readingLabel(false, [1])).toBe("Je lis ton document (page 1)");
    for (const n of startNotches({ ...NOTHING, pages: [1, 2, 3] })) expect(n.label).not.toMatch(/%/);
  });
  it("no document: no reading notch; voice off: no voice notch", () => {
    expect(startNotches({ ...NOTHING, document: false }).map((n) => n.key)).toEqual(["plan", "tableau", "voix"]);
    expect(startNotches({ ...NOTHING, document: false, voiceOn: false }).map((n) => n.key)).toEqual(["plan", "tableau"]);
  });
  it("the event `progression` read with care", () => {
    expect(readProgress({ type: "progression", etape: "lecture", pages: [3, "4", 5.5, 6] })).toEqual([3, 6]);
    expect(readProgress({ type: "progression", etape: "autre", pages: [1] })).toBeNull();
    expect(readProgress(null)).toBeNull();
  });
  it("shown until the programme starts, never over a card, never for a lesson taken up again", () => {
    expect(startScreen({ resumed: false, blocked: false, programme: false })).toEqual({ shown: true, gone: false });
    expect(startScreen({ resumed: false, blocked: true, programme: false })).toEqual({ shown: false, gone: false });
    expect(startScreen({ resumed: false, blocked: false, programme: true })).toEqual({ shown: false, gone: true });
    expect(startScreen({ resumed: true, blocked: false, programme: false }).shown).toBe(false);
  });
});

describe("G2: three sizes of Gribou in the lesson", () => {
  it("big for a peek, medium for a wait, small the rest of the time", () => {
    expect(sizeOfAct("peek")).toBe("gros");
    expect(sizeOfAct("wait")).toBe("moyen");
    expect(sizeOfAct("walk")).toBe("petit");
    expect(sizeOfAct("circle")).toBe("petit");
    expect(sizeOfAct(null)).toBe("petit");
    expect(SIZE_SCALE.petit).toBeLessThan(SIZE_SCALE.moyen);
    expect(SIZE_SCALE.moyen).toBeLessThan(SIZE_SCALE.gros);
    expect(scaleOfAct("peek")).toBe(SIZE_SCALE.gros);
  });
  it("at an « À toi » box, its visit keeps its own size", () => {
    expect(gribouSize({ act: null, away: true })).toBeUndefined();
    expect(gribouSize({ act: null, away: false })).toBe("petit");
    expect(gribouSize({ act: "wait", away: false })).toBe("moyen");
  });
  it("it thinks through the short waits: the next step, the answer to a question", () => {
    expect(thinksNow({ preparing: true, listening: false })).toBe(true);
    expect(thinksNow({ preparing: false, listening: true })).toBe(true);
    expect(thinksNow({ preparing: false, listening: false })).toBe(false);
    expect(waitPose(0)).toBe("scratch");
  });
});

describe("G2: the peek from the bottom edge", () => {
  const area: Rect = { x: 0, y: 0, w: 1280, h: 720 };
  const size = 64 * SIZE_SCALE.gros;
  const seen = (p: { x: number; y: number }): Rect => ({ x: p.x, y: p.y, w: size, h: area.h - p.y });
  it("only the top of its head and its eyes past the edge, out of the screen before and after", () => {
    const p = bottomPeekSpot(area, size, [])!;
    expect(p.edge).toBe("bas");
    expect(area.h - p.y).toBeCloseTo(size * PEEK_SHOWN_BAS);
    expect(p.from).toBeGreaterThan(area.h);
    expect(p.x).toBeLessThan(40); // its corner first
  });
  it("never over the interface nor the text: further along the edge, else none", () => {
    const corner: Rect = { x: 0, y: 560, w: 400, h: 160 };
    const p = bottomPeekSpot(area, size, [corner])!;
    expect(overlaps(seen(p), corner)).toBe(false);
    expect(bottomPeekSpot(area, size, [{ x: 0, y: 600, w: 1280, h: 120 }])).toBeNull();
  });
});
