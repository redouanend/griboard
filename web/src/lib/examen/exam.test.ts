import { describe, expect, it } from "vitest";

import { boardHref, localBoards, MAX_QUERY, parseBoards } from "@/lib/tableaux/store";

import { boardUrl, examBoard, examBody, examLessonOf, examOf, examQuery, newExam, prepareExam, withNotion, MOCK } from "./exam";
import { markNotion } from "./keep";

const RAW = { id: "xabc123", titre: "Machine learning", notions: ["Decision trees", "Bagging", "Random forests"], lecture: "k1" };

function memory(): Storage {
  const data = new Map<string, string>();
  return {
    getItem: (k: string) => data.get(k) ?? null,
    setItem: (k: string, v: string) => void data.set(k, v),
    removeItem: (k: string) => void data.delete(k),
    clear: () => data.clear(),
    key: () => null,
    length: 0,
  } as Storage;
}

describe("E1: the page « Mon examen »", () => {
  it("is made from the answer of POST /examen, every notion not opened", () => {
    const page = newExam(RAW, new Date("2026-12-10T10:00:00Z"))!;
    expect(page.notions).toHaveLength(3);
    expect(page.states).toEqual(["-", "-", "-", "-"]); // the mock exam last
    expect(newExam({ id: "x1", notions: [] })).toBeNull();
    expect(newExam({ id: "bad id", notions: ["a"] })).toBeNull();
  });

  it("is a board of « Mes tableaux » that opens the page and keeps every state", () => {
    let page = newExam(RAW)!;
    page = withNotion(page, 1, "e", "sess1");
    page = withNotion(page, 0, "v", "sess0");
    const board = examBoard(page);
    expect(board.mode).toBe("exam");
    expect(board.title).toBe("Mon examen : Machine learning");
    expect(boardHref(board)).toBe("/examen?id=xabc123");
    const back = examOf(parseBoards(JSON.stringify({ boards: [board] }))[0])!;
    expect(back.states).toEqual(["v", "e", "-", "-"]);
    expect(back.sessions).toEqual(["sess0", "sess1", "", ""]);
    expect(back.lecture).toBe("k1");
    expect(back.notions).toEqual(RAW.notions);
  });

  it("a notion seen stays seen when opened again; all seen: the board is done", () => {
    let page = newExam(RAW)!;
    page = withNotion(page, 0, "v");
    expect(withNotion(page, 0, "e").states[0]).toBe("v");
    for (const r of [1, 2, MOCK] as const) page = withNotion(page, r, "v");
    expect(examBoard(page).state).toBe("terminee");
  });

  it("the query stays under the limit of a board (long notions with accents)", () => {
    const notions = Array.from({ length: 10 }, (_, i) => `Équation différentielle linéaire du second ordre n°${i} àéèùç`);
    let page = newExam({ ...RAW, notions })!;
    for (let i = 0; i < 10; i++) page = withNotion(page, i, "e", `session${i}abcdef`);
    expect(examQuery(page).length).toBeLessThanOrEqual(MAX_QUERY);
    expect(examOf(examBoard(page))!.notions).toHaveLength(10);
  });

  it("opens a notion on its pages of the course, a lesson written is taken up", () => {
    let page = newExam(RAW)!;
    const url = new URL(boardUrl(page, 1), "http://x");
    expect(url.pathname).toBe("/lecon/nouvelle");
    expect(url.searchParams.get("lecture")).toBe("k1");
    expect(url.searchParams.get("demande")).toBe("Bagging");
    expect(url.searchParams.get("mode")).toBe("notion");
    expect(url.searchParams.get("session")).toBeNull();
    page = withNotion(page, 1, "e", "sess1");
    expect(new URL(boardUrl(page, 1), "http://x").searchParams.get("session")).toBe("sess1");
    // the course gone: the notion alone, after the curriculum
    const gone = new URL(boardUrl(page, 2, true), "http://x").searchParams;
    expect(gone.get("lecture")).toBeNull();
    expect(gone.get("enonce")).toBe("Random forests");
  });

  it("the mock exam carries the notions; the lesson knows its page", () => {
    const page = newExam(RAW)!;
    const params = new URL(boardUrl(page, MOCK), "http://x").searchParams;
    const lesson = examLessonOf(params)!;
    expect(lesson).toEqual({ id: "xabc123", rank: "blanc", subject: "Machine learning", notions: RAW.notions });
    expect(examBody(lesson)).toEqual({ examen: "blanc", sujet: "Machine learning", notions: RAW.notions });
    const one = examLessonOf(new URL(boardUrl(page, 0), "http://x").searchParams)!;
    // R10 (feedback 68): a notion's board knows the page's notions too
    expect(examBody(one)).toEqual({ examen: "notion", sujet: "Machine learning", notions: RAW.notions });
    expect(examLessonOf(new URLSearchParams("examen=x1&rang=99"))).toBeNull();
    expect(examLessonOf(new URLSearchParams("enonce=a"))).toBeNull();
  });

  it("a notion opened then back: marked in the page kept", async () => {
    const store = localBoards(memory());
    await store.save(examBoard(newExam(RAW)!));
    await markNotion("xabc123", 0, "e", "sess0", store);
    const after = await markNotion("xabc123", 0, "v", "", store);
    expect(after!.states[0]).toBe("v");
    expect(after!.sessions[0]).toBe("sess0");
    expect(await markNotion("unknown", 0, "v", "", store)).toBeNull();
  });
});

describe("E2: the notions prepared when the page opens", () => {
  it("posts the course and its notions; a 404 says the course is gone", async () => {
    const calls: { url: string; body: unknown }[] = [];
    const fake = (status: number) =>
      (async (url: RequestInfo | URL, init?: RequestInit) => {
        calls.push({ url: String(url), body: JSON.parse(String(init?.body ?? "{}")) });
        return new Response("{}", { status });
      }) as typeof fetch;
    const page = newExam(RAW)!;
    expect(await prepareExam(page, fake(200))).toBe("ok");
    expect(calls[0].url).toMatch(/examen\/preparer$/);
    expect(calls[0].body).toEqual({ lecture: "k1", notions: ["Decision trees", "Bagging", "Random forests"] });
    expect(await prepareExam(page, fake(404))).toBe("gone");
    expect(await prepareExam(page, fake(500))).toBe("error");
    expect(await prepareExam({ notions: ["a"] }, fake(200))).toBe("error");
    expect(calls).toHaveLength(3);
  });
});
