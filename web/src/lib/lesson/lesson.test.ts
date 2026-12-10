import { readFileSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

import { stateAt } from "@/lib/board/state";
import { advance, buildLesson, nextSegment, type Segment } from "@/lib/board/timing";
import type { Question, Scenario } from "@/lib/scenario/types";

import { expectedAnswer } from "./answer";
import { lessonSource } from "./examples";
import { penActive } from "./felt";
import { keyAction } from "./keys";
import { DEFAULT_SETTINGS, SETTINGS_KEY, loadSettings, preparerUrl, sanitizeSettings, saveSettings } from "./settings";
import { boardOfSegments, initialStack, lastSegmentOfBoard, stackBoards, stackReducer, type StackState } from "./stack";
import { SPEECH_SHARE, chunkAt, chunkWords, estimateWordTimings, saidCount, speechEnd, wordTimingsOf } from "./words";

const examples = join(__dirname, "..", "..", "..", "..", "api", "app", "scenario", "exemples");
const load = (name: string): Scenario => JSON.parse(readFileSync(join(examples, `${name}.json`), "utf8"));

describe("word timings (karaoke)", () => {
  it("words share the speech in order, longer words take longer, punctuation adds a pause", () => {
    const w = estimateWordTimings("Le cône, très grand, se remplit lentement.", 4);
    expect(w.map((x) => x.word)).toEqual(["Le", "cône,", "très", "grand,", "se", "remplit", "lentement."]);
    expect(w[0].start).toBe(0);
    for (let i = 1; i < w.length; i++) {
      expect(w[i].start).toBeGreaterThan(w[i - 1].start);
      expect(w[i].start).toBeGreaterThanOrEqual(w[i - 1].end - 1e-9);
    }
    // the speech fills SPEECH_SHARE of the beat
    expect(speechEnd(w)).toBeCloseTo(4 * SPEECH_SHARE);
    // "remplit" (7 letters) lasts longer than "se" (2)
    expect(w[5].end - w[5].start).toBeGreaterThan(w[4].end - w[4].start);
    // after a comma, a pause before the next word
    expect(w[2].start - w[1].end).toBeGreaterThan(1e-3);
  });

  it("a punctuation mark alone sticks to the previous word; an empty sentence has no words", () => {
    expect(estimateWordTimings("À toi : combien ?", 2).map((x) => x.word)).toEqual(["À", "toi :", "combien ?"]);
    expect(estimateWordTimings("   ", 2)).toEqual([]);
  });

  it("counts the words said at an instant", () => {
    const w = estimateWordTimings("un deux trois", 3);
    expect(saidCount(w, -1)).toBe(0);
    expect(saidCount(w, 0)).toBe(1);
    expect(saidCount(w, w[2].start)).toBe(3);
    expect(saidCount(w, 99)).toBe(3);
  });

  it("the voice's timings are used when the segment has them", () => {
    const words = [{ word: "Bonjour", start: 0.2, end: 0.7 }];
    expect(wordTimingsOf({ say: "Bonjour", dur: 2, words })).toBe(words);
    expect(wordTimingsOf({ say: "Bonjour", dur: 2 })[0].start).toBe(0);
  });

  it("cuts a long sentence into lines that fit, and shows the line being said", () => {
    const words = "a bb ccc dddd ee f".split(" ");
    const width = (s: string) => s.length * 10;
    const starts = chunkWords(words, 80, width); // "a bb ccc" | "dddd ee" | "f" (no balanced cut in 3)
    expect(starts).toEqual([0, 3, 5]);
    expect(chunkAt(starts, 0)).toBe(0);
    expect(chunkAt(starts, 3)).toBe(0); // "ccc" being said
    expect(chunkAt(starts, 4)).toBe(1); // "dddd" being said
    expect(chunkAt(starts, 6)).toBe(2);
    // no last line of a single short word
    const said = "le cône se remplit vite puis lentement pied.".split(" ");
    const lines = chunkWords(said, 300, width);
    const last = said.slice(lines[lines.length - 1]).join(" ");
    expect(lines.length).toBe(2);
    expect(last.length).toBeGreaterThan(10);
    // a word wider than the line is a line of its own
    expect(chunkWords(["x", "yyyyyyyyyyyy", "z"], 50, width)).toEqual([0, 1, 2]);
  });
});

describe("stack of previous boards", () => {
  const pont = load("pont");
  const lesson = buildLesson(pont);
  const boards = boardOfSegments(pont, lesson);

  it("knows the board of each segment (same counting as the board state)", () => {
    expect(boards[0]).toBe(0);
    expect(Math.max(...boards)).toBe(1);
    const shown = new Set<string>();
    lesson.forEach((_, i) => {
      if (i % 3) return;
      expect(stateAt(pont, lesson, { seg: i, t: 0 }, shown).board).toBe(boards[i]);
    });
  });

  it("finds the last played segment of a board (solutions only when shown)", () => {
    const end = lesson.length - 1;
    const last0 = lastSegmentOfBoard(boards, lesson, new Set(), 0, end);
    expect(boards[last0]).toBe(0);
    expect(boards[nextSegment(lesson, last0, new Set())]).toBe(1);
    expect(lesson[last0].kind).not.toBe("solution");
    expect(lastSegmentOfBoard(boards, lesson, new Set(), 1, 0)).toBe(-1);
  });

  const run = (s: StackState, ...actions: Parameters<typeof stackReducer>[1][]) => actions.reduce(stackReducer, s);

  it("the old board shrinks when the lesson moves to the next one, not on a jump back", () => {
    let s = run(initialStack(0), { type: "board", board: 1 });
    expect(s.shrinking).toBe(0);
    expect(stackBoards(s)).toEqual([0]);
    s = run(s, { type: "shrunk" });
    expect(s.shrinking).toBeNull();
    s = run(s, { type: "board", board: 3 }); // jump (skip): no animation
    expect(s.shrinking).toBeNull();
    expect(stackBoards(s)).toEqual([2, 1, 0]); // most recent on top
    s = run(s, { type: "board", board: 0 });
    expect(stackBoards(s)).toEqual([]);
  });

  it("unrolls, opens a thumbnail, closes it with the cross; can be hidden", () => {
    let s = run(initialStack(2), { type: "toggle" });
    expect(s.unrolled).toBe(true);
    s = run(s, { type: "open", board: 1 });
    expect(s).toMatchObject({ opened: 1, unrolled: false });
    s = run(s, { type: "close" });
    expect(s.opened).toBeNull();
    expect(run(s, { type: "open", board: 2 }).opened).toBeNull(); // the current board is not a thumbnail
    s = run(s, { type: "toggle" }, { type: "hide", hidden: true });
    expect(s).toMatchObject({ hidden: true, unrolled: false });
    expect(run(s, { type: "toggle" }).unrolled).toBe(false);
    expect(run(initialStack(0), { type: "toggle" }).unrolled).toBe(false); // no stack on the first board
  });

  it("a new board folds the stack and closes the board opened", () => {
    const s = run(initialStack(1), { type: "open", board: 0 }, { type: "board", board: 2 });
    expect(s).toMatchObject({ opened: null, unrolled: false, board: 2, shrinking: 1 });
  });
});

describe("step-by-step mode", () => {
  const seg = (step: number, kind: Segment["kind"], dur: number): Segment => ({
    step, stepId: `s${step}`, kind, index: 0, say: "x", dur, acts: [],
  });
  const lesson = [seg(0, "beat", 2), seg(0, "beat", 2), seg(0, "ask", 1), seg(1, "beat", 2)];
  const rules = { shown: new Set<string>(), decided: new Set<string>(), pauseAtBeatEnd: true };

  it("every beat waits at its end", () => {
    expect(advance(lesson, { seg: 0, t: 1 }, 5, rules)).toEqual({ pos: { seg: 0, t: 2 }, stop: "beat" });
    expect(advance(lesson, { seg: 1, t: 0 }, 1, rules)).toEqual({ pos: { seg: 1, t: 1 }, stop: null });
    // the question box waits for its answer, not for "Suivant"
    expect(advance(lesson, { seg: 2, t: 0 }, 3, rules).stop).toBe("ask");
    const decided = { ...rules, decided: new Set(["s0"]) };
    expect(advance(lesson, { seg: 2, t: 0.5 }, 1, decided)).toEqual({ pos: { seg: 3, t: 0.5 }, stop: null });
  });

  it("without the setting, beats follow each other", () => {
    expect(advance(lesson, { seg: 0, t: 1 }, 2, { ...rules, pauseAtBeatEnd: false })).toEqual({ pos: { seg: 1, t: 1 }, stop: null });
  });
});

describe("keyboard shortcuts", () => {
  it("maps the keys", () => {
    expect(keyAction({ key: " " })).toBe("toggle");
    expect(keyAction({ key: "ArrowLeft" })).toBe("prev");
    expect(keyAction({ key: "ArrowRight" })).toBe("next");
    expect(keyAction({ key: "f" })).toBe("fullscreen");
    expect(keyAction({ key: "F" })).toBe("fullscreen");
    expect(keyAction({ key: "s" })).toBe("subtitles");
    expect(keyAction({ key: "x" })).toBeNull();
  });

  it("does nothing while typing or with a modifier", () => {
    expect(keyAction({ key: " ", target: { tagName: "input" } })).toBeNull();
    expect(keyAction({ key: "s", target: { tagName: "TEXTAREA" } })).toBeNull();
    expect(keyAction({ key: "f", target: { tagName: "DIV", isContentEditable: true } })).toBeNull();
    expect(keyAction({ key: "f", ctrlKey: true })).toBeNull();
    expect(keyAction({ key: " ", target: { tagName: "DIV" } })).toBe("toggle");
  });
});

describe("settings", () => {
  const store = (init: Record<string, string> = {}) => {
    const m = new Map(Object.entries(init));
    return { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => void m.set(k, v), m };
  };

  it("round-trips through the storage", () => {
    const st = store();
    const s = { ...DEFAULT_SETTINGS, font: "Kalam", speed: 1.5, speedChosen: true, stepMode: true, felt: 0, rough: 0.5, theme: "dark" as const };
    saveSettings(st, s);
    expect(loadSettings(st)).toEqual(s);
  });

  it("falls back to the defaults on missing, broken or out-of-range values", () => {
    expect(loadSettings(store())).toEqual(DEFAULT_SETTINGS);
    expect(loadSettings(store({ [SETTINGS_KEY]: "{oops" }))).toEqual(DEFAULT_SETTINGS);
    expect(loadSettings(null)).toEqual(DEFAULT_SETTINGS);
    const bad = sanitizeSettings({ font: "Comic", speed: 3, subtitles: "yes", rough: 9, theme: "pink", stepMode: true });
    expect(bad).toEqual({ ...DEFAULT_SETTINGS, stepMode: true });
    expect(sanitizeSettings([1, 2])).toEqual(DEFAULT_SETTINGS);
  });

  it("survives a storage that throws", () => {
    const throwing = {
      getItem: () => {
        throw new Error("denied");
      },
      setItem: () => {
        throw new Error("full");
      },
    };
    expect(loadSettings(throwing)).toEqual(DEFAULT_SETTINGS);
    expect(() => saveSettings(throwing, DEFAULT_SETTINGS)).not.toThrow();
  });
});

describe("answer bar and felt-pen noise", () => {
  const base = { ask: "?", at: { zone: "q" }, hints: ["h"], solution: [{ say: "s" }] } as unknown as Question;

  it("writes the expected answer", () => {
    expect(expectedAnswer({ ...base, answer: { type: "number", value: 0.16, unit: "ft/min" } })).toBe("0,16 ft/min");
    expect(expectedAnswer({ ...base, answer: { type: "expr", value: "2*x" } })).toBe("2*x");
    expect(expectedAnswer({ ...base, answer: { type: "choice", index: 1 }, choices: ["a", "b"] })).toBe("b");
    expect(expectedAnswer({ ...base, answer: { type: "text", criteria: ["un", "deux"] } })).toBe("un ; deux");
  });

  it("the pen sounds only while a text or a stroke is being traced", () => {
    const cone = load("cone");
    const lesson = buildLesson(cone);
    const first = lesson[0].acts.find((a) => a.act.do === "draw" && !("fade" in a.act && a.act.fade))!;
    const mid = (first.t0 + first.t1) / 2;
    expect(penActive(stateAt(cone, lesson, { seg: 0, t: mid }, new Set()))).toBe(true);
    expect(penActive(stateAt(cone, lesson, { seg: 0, t: lesson[0].dur }, new Set()))).toBe(false);
  });
});

describe("lesson source (S07)", () => {
  it("serves the examples and the acceptance scenarios, nothing else", () => {
    expect(lessonSource("cone")).toBe("/api/scenario/exemples/cone");
    expect(lessonSource("recette-01")).toBe("/api/scenario/recette/01");
    expect(lessonSource("recette-1")).toBeNull();
    expect(lessonSource("recette-01/../x")).toBeNull();
    expect(lessonSource("inconnu")).toBeNull();
  });
});

describe("preparer URL (S08n)", () => {
  it("sends the student's font, Caveat by default, and the partial flag", () => {
    expect(DEFAULT_SETTINGS.font).toBe("Caveat");
    expect(preparerUrl(DEFAULT_SETTINGS.font)).toBe("/api/scenario/preparer?police=Caveat");
    expect(preparerUrl("Lexend", true)).toBe("/api/scenario/preparer?police=Lexend&partiel=1");
  });
});