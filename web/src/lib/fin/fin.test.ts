// A3: the end of a lesson: the big buttons, the stars (once per lesson), the recap read, the
// quiz (corrected at once, a missed question asked again at the end), the cards shuffled.
import { describe, expect, it, vi } from "vitest";

import {
  endButtons, keepRated, loadRecap, quizDone, quizNext, quizPick, quizRetry, quizStart, ratedHere, ratingBody,
  readRecap, recapHref, recapStage, RECAP_STAGES, shuffled, type Recap,
} from "./fin";
import { wholeView } from "./overview";

const RECAP: Recap = {
  essentiel: ["a", "b", "c", "d"],
  quiz: [
    { question: "Q1", choix: ["1", "2", "3", "4"], bonne: 1, explication: "e1" },
    { question: "Q2", choix: ["1", "2", "3", "4"], bonne: 0, explication: "e2" },
    { question: "Q3", choix: ["1", "2", "3", "4"], bonne: 3, explication: "e3" },
  ],
  cartes: [1, 2, 3, 4, 5].map((n) => ({ recto: `r${n}`, verso: `v${n}` })),
};

describe("the end screen", () => {
  it("the big buttons: continue first, share only with a link, recap only for a kept lesson", () => {
    expect(endButtons({ recap: true, share: false })).toEqual(["continuer", "recap", "revoir", "quitter"]);
    expect(endButtons({ recap: true, share: true })).toEqual(["continuer", "recap", "revoir", "partager", "quitter"]);
    expect(endButtons({ recap: false, share: false })).toEqual(["continuer", "revoir", "quitter"]);
  });
  it("the recap's page", () => {
    expect(recapHref("abc123")).toBe("/lecon/abc123/recap");
  });
  it("the whole notebook above the band", () => {
    const v = wholeView(4000, [1000, 800], { top: 60, right: 0, bottom: 0, left: 0 }, 300);
    // the notebook's height fits in the room left above the band (800 - 60 - 316 px)
    const scale = 1000 / v[2];
    expect(4000 * scale).toBeLessThanOrEqual(800 - 60 - 316 + 1);
    expect(v[1]).toBeLessThan(0); // the top of the notebook under the top pills
  });
});

describe("the stars", () => {
  it("a rating of 1 to 5 whole stars, the comment trimmed to 500 characters", () => {
    expect(ratingBody(0, "")).toBeNull();
    expect(ratingBody(6, "")).toBeNull();
    expect(ratingBody(2.5, "")).toBeNull();
    expect(ratingBody(4, "  bien  ")).toEqual({ etoiles: 4, commentaire: "bien" });
    expect(ratingBody(5, "x".repeat(600))!.commentaire).toHaveLength(500);
  });
  it("asked once per lesson", () => {
    const map = new Map<string, string>();
    const storage = { getItem: (k: string) => map.get(k) ?? null, setItem: (k: string, v: string) => void map.set(k, v) };
    expect(ratedHere(storage, "l1")).toBe(false);
    keepRated(storage, "l1", 4);
    expect(ratedHere(storage, "l1")).toBe(true);
    expect(ratedHere(storage, "l2")).toBe(false);
    expect(ratedHere(undefined, "l1")).toBe(false);
  });
});

describe("the recap", () => {
  it("is read only whole", () => {
    expect(readRecap(RECAP)).toEqual(RECAP);
    expect(readRecap({ ...RECAP, quiz: [{ ...RECAP.quiz[0], choix: ["a", "b"] }] })).toBeNull();
    expect(readRecap({ ...RECAP, quiz: [{ ...RECAP.quiz[0], bonne: 4 }] })).toBeNull();
    expect(readRecap({ ...RECAP, cartes: [{ recto: "", verso: "v" }] })).toBeNull();
    expect(readRecap(null)).toBeNull();
  });
  it("the waiting screen says each stage in turn, the last one stays", () => {
    expect(recapStage(0)).toBe(0);
    expect(recapStage(2600)).toBe(1);
    expect(recapStage(60_000)).toBe(RECAP_STAGES.length - 1);
  });
  it("kept: GET; made: POST; an error says the API's sentence", async () => {
    const fetchMock = vi.fn(async (_url: string, init?: RequestInit) =>
      init?.method === "POST"
        ? new Response(JSON.stringify({ titre: "T", recap: RECAP }), { status: 200 })
        : new Response(JSON.stringify({ detail: "Pas encore" }), { status: 404 }));
    vi.stubGlobal("fetch", fetchMock);
    const got = await loadRecap("l1", false);
    expect(got).toEqual({ ok: false, status: 404, message: "Pas encore" });
    const made = await loadRecap("l1", true);
    expect(made).toEqual({ ok: true, title: "T", recap: RECAP });
    expect(fetchMock.mock.calls[1][0]).toBe("/api/fin/l1/recap");
    vi.unstubAllGlobals();
  });
});

describe("the quiz", () => {
  it("right at once: no retry", () => {
    let s = quizStart(3);
    for (const q of RECAP.quiz) {
      s = quizNext(quizPick(s, RECAP.quiz, q.bonne));
    }
    expect(quizDone(s)).toBe(true);
    expect(s.right).toBe(3);
    expect(s.missed).toEqual([]);
  });
  it("a missed question comes back once at the end; the answer is locked", () => {
    let s = quizStart(3);
    s = quizPick(s, RECAP.quiz, 0); // wrong (1 is right)
    expect(quizPick(s, RECAP.quiz, 1)).toBe(s); // already answered
    s = quizNext(s);
    s = quizNext(quizPick(s, RECAP.quiz, 0));
    s = quizNext(quizPick(s, RECAP.quiz, 3));
    expect(quizDone(s)).toBe(false);
    expect(quizRetry(s)).toBe(true);
    expect(s.order[s.at]).toBe(0);
    s = quizPick(s, RECAP.quiz, 2); // wrong again: not asked a third time
    s = quizNext(s);
    expect(quizDone(s)).toBe(true);
    expect(s.right).toBe(2);
    expect(s.missed).toEqual([0]);
  });
});

describe("the cards", () => {
  it("« Mélanger » gives another order of the same cards", () => {
    const start = [0, 1, 2, 3, 4];
    for (let k = 0; k < 20; k++) {
      const out = shuffled(start);
      expect([...out].sort()).toEqual(start);
      expect(out).not.toEqual(start);
    }
    expect(shuffled([0], () => 0)).toEqual([0]);
    expect(shuffled([0, 1], () => 0.99)).not.toEqual([0, 1]);
  });
});
