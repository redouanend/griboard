import { describe, expect, it } from "vitest";

import { boardHref, coursesFirst, localBoards, MAX_QUERY, parseBoards } from "@/lib/tableaux/store";

import { boardUrl, changePlan, examBoard, examBody, examLessonOf, examOf, examQuery, newExam, notionsOf, prepareExam, progress, rankKey, readSpace, withNotion, MOCK, type ExamPage } from "./exam";
import { loadExam, markNotion } from "./keep";

const NAMES = ["Decision trees", "Bagging", "Random forests"];

/** A course as the API gives it (B3): two chapters. */
function api(names: string[] = NAMES, extra: Record<string, unknown> = {}) {
  const notions = names.map((t, i) => ({ id: `n${i + 2}`, titre: t, etat: "-", session: "" }));
  return {
    id: "xabc123",
    titre: "Machine learning",
    lecture: "k1",
    chapitres: [
      { id: "c1", titre: "Les arbres", notions: notions.slice(0, 1) },
      { id: "c9", titre: "Les ensembles", notions: notions.slice(1) },
    ],
    blanc: { etat: "-", session: "" },
    suivante: "n2",
    exercice: null,
    date: "2026-12-11T10:00:00Z",
    ...extra,
  };
}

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

const offline = (async () => new Response("{}", { status: 503 })) as typeof fetch;

describe("B3: a course, its plan in chapters", () => {
  it("is read from the API: chapters, notions, next notion and exercise", () => {
    const page = readSpace(api(NAMES, { exercice: "n3", suivante: "n4" }))!;
    expect(page.chapters.map((c) => c.title)).toEqual(["Les arbres", "Les ensembles"]);
    expect(notionsOf(page).map((n) => n.title)).toEqual(NAMES);
    expect(page.next).toBe("n4");
    expect(page.exercise).toBe("n3");
    expect(page.synced).toBe(true);
    expect(readSpace({ ...api(), suivante: "n99" })!.next).toBeNull(); // not a notion of the plan
    expect(readSpace({ ...api([]) })).toBeNull();
    expect(readSpace({ ...api(), id: "bad id" })).toBeNull();
    expect(newExam).toBe(readSpace);
  });

  it("counts the notions seen", () => {
    let page = readSpace(api())!;
    page = withNotion(page, "n3", "v");
    expect(progress(notionsOf(page))).toEqual({ seen: 1, total: 3 });
    expect(progress(page.chapters[1].notions)).toEqual({ seen: 1, total: 2 });
  });

  it("is a board of « Mes tableaux » that opens the page and keeps every state", () => {
    let page = readSpace(api())!;
    page = withNotion(page, "n3", "e", "sess1");
    page = withNotion(page, "n2", "v", "sess0");
    const board = examBoard(page);
    expect(board.mode).toBe("exam");
    expect(board.title).toBe("Mon cours : Machine learning");
    expect(boardHref(board)).toBe("/examen?id=xabc123");
    const back = examOf(parseBoards(JSON.stringify({ boards: [board] }))[0])!;
    expect(back.synced).toBe(false);
    expect(notionsOf(back).map((n) => [n.title, n.state, n.session])).toEqual([
      ["Decision trees", "v", "sess0"],
      ["Bagging", "e", "sess1"],
      ["Random forests", "-", ""],
    ]);
    expect(back.lecture).toBe("k1");
    expect(back.next).toBe("1"); // in progress first
  });

  it("a notion seen stays seen when opened again; all seen: the board is done", () => {
    let page = readSpace(api())!;
    page = withNotion(page, "n2", "v");
    expect(notionsOf(withNotion(page, "n2", "e"))[0].state).toBe("v");
    for (const r of ["n3", "n4", MOCK]) page = withNotion(page, r, "v");
    expect(examBoard(page).state).toBe("terminee");
  });

  it("the query stays under the limit of a board (long notions with accents)", () => {
    const names = Array.from({ length: 10 }, (_, i) => `Équation différentielle linéaire du second ordre n°${i} àéèùç`);
    let page = readSpace(api(names))!;
    for (const n of notionsOf(page)) page = withNotion(page, n.id, "e", `session${n.id}abcdef`);
    expect(examQuery(page).length).toBeLessThanOrEqual(MAX_QUERY);
    expect(notionsOf(examOf(examBoard(page))!)).toHaveLength(10);
  });

  it("a rank names a notion by its id, or by its place in a page made before B3", () => {
    const page = readSpace(api())!;
    expect(rankKey(page, "n3")).toBe("n3");
    expect(rankKey(page, "1")).toBe("n3");
    expect(rankKey(page, MOCK)).toBe(MOCK);
    expect(rankKey(page, "n42")).toBeNull();
  });

  it("opens a notion on its pages of the course, a lesson written is taken up", () => {
    let page = readSpace(api())!;
    const url = new URL(boardUrl(page, "n3"), "http://x");
    expect(url.pathname).toBe("/lecon/nouvelle");
    expect(url.searchParams.get("lecture")).toBe("k1");
    expect(url.searchParams.get("demande")).toBe("Bagging");
    expect(url.searchParams.get("rang")).toBe("n3");
    expect(url.searchParams.get("session")).toBeNull();
    // the notions of its chapter first
    expect(url.searchParams.getAll("n")).toEqual(["Bagging", "Random forests", "Decision trees"]);
    page = withNotion(page, "n3", "e", "sess1");
    expect(new URL(boardUrl(page, "n3"), "http://x").searchParams.get("session")).toBe("sess1");
    // the course gone: the notion alone, after the curriculum
    const gone = new URL(boardUrl(page, "n4", true), "http://x").searchParams;
    expect(gone.get("lecture")).toBeNull();
    expect(gone.get("enonce")).toBe("Random forests");
  });

  it("the mock exam carries the notions; the lesson knows its page", () => {
    const page = readSpace(api())!;
    const params = new URL(boardUrl(page, MOCK), "http://x").searchParams;
    const lesson = examLessonOf(params)!;
    expect(lesson).toEqual({ id: "xabc123", rank: "blanc", subject: "Machine learning", notions: NAMES });
    expect(examBody(lesson)).toEqual({ examen: "blanc", sujet: "Machine learning", notions: NAMES });
    const one = examLessonOf(new URL(boardUrl(page, "n2"), "http://x").searchParams)!;
    expect(one.rank).toBe("n2");
    // R10 (feedback 68): a notion's board knows the page's notions too
    expect(examBody(one)).toEqual({ examen: "notion", sujet: "Machine learning", notions: NAMES });
    expect(examLessonOf(new URLSearchParams("examen=x1&rang=99"))).toBeNull();
    expect(examLessonOf(new URLSearchParams("examen=x1&rang=n2;x"))).toBeNull();
    expect(examLessonOf(new URLSearchParams("examen=x1&rang=1"))!.rank).toBe("1"); // begun before B3
    expect(examLessonOf(new URLSearchParams("enonce=a"))).toBeNull();
  });

  it("a notion opened then back: sent to the API, kept in its board", async () => {
    const store = localBoards(memory());
    const sent: { url: string; body: Record<string, unknown> }[] = [];
    let kept = api();
    const fake = (async (url: RequestInfo | URL, init?: RequestInit) => {
      const u = String(url);
      if (init?.method === "POST") {
        const body = JSON.parse(String(init.body)) as Record<string, unknown>;
        sent.push({ url: u, body });
        const chapitres = kept.chapitres.map((c) => ({ ...c, notions: c.notions.map((n) => (n.id === body.notion ? { ...n, etat: body.etat, session: body.session || n.session } : n)) }));
        kept = { ...kept, chapitres } as typeof kept;
      }
      return new Response(JSON.stringify(kept), { status: 200 });
    }) as typeof fetch;
    await markNotion("xabc123", "n3", "e", "sess1", store, fake);
    const after = await markNotion("xabc123", "n3", "v", "", store, fake);
    expect(sent.map((s) => s.url.endsWith("/examen/xabc123/etat"))).toEqual([true, true]);
    expect(sent[1].body).toEqual({ notion: "n3", etat: "v", session: "" });
    expect(notionsOf(after!)[1].state).toBe("v");
    const board = (await store.list())[0];
    expect(board.title).toBe("Mon cours : Machine learning");
    expect(notionsOf(examOf(board)!)[1].session).toBe("sess1");
  });

  it("a page made before B3: read from its board, kept as is when the API cannot take it", async () => {
    const store = localBoards(memory());
    const old = { ...readSpace(api())!, synced: false } as ExamPage;
    await store.save(examBoard(old));
    const page = await loadExam("xabc123", store, offline);
    expect(page!.synced).toBe(false);
    const after = await markNotion("xabc123", "1", "e", "sess9", store, offline); // its place
    expect(notionsOf(after!)[1]).toMatchObject({ state: "e", session: "sess9" });
    expect(await markNotion("unknown", "0", "v", "", store, offline)).toBeNull();
  });

  it("a change of the plan is posted; a refusal is said", async () => {
    const calls: unknown[] = [];
    const ok = (async (_u: RequestInfo | URL, init?: RequestInit) => {
      calls.push(JSON.parse(String(init?.body)));
      return new Response(JSON.stringify(api(["A", "B"])), { status: 200 });
    }) as typeof fetch;
    const out = await changePlan("xabc123", { op: "ajouter", phrase: "il manque la loi normale", chapitre: "c1" }, ok);
    expect("page" in out && notionsOf(out.page).map((n) => n.title)).toEqual(["A", "B"]);
    expect(calls).toEqual([{ op: "ajouter", phrase: "il manque la loi normale", chapitre: "c1" }]);
    const no = (async () => new Response(JSON.stringify({ detail: { code: "plan", message: "Garde au moins une notion dans ton cours." } }), { status: 422 })) as typeof fetch;
    expect(await changePlan("xabc123", { op: "retirer", cible: "n2" }, no)).toEqual({ error: "Garde au moins une notion dans ton cours." });
  });

  it("« Mes tableaux » shows the courses first", () => {
    const boards = [{ id: "a", mode: "notion" as const }, { id: "b", mode: "exam" as const }, { id: "c", mode: "exercise" as const }, { id: "d", mode: "exam" as const }];
    expect(coursesFirst(boards).map((b) => b.id)).toEqual(["b", "d", "a", "c"]);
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
    const page = { lecture: "k1", notions: NAMES };
    expect(await prepareExam(page, fake(200))).toBe("ok");
    expect(calls[0].url).toMatch(/examen\/preparer$/);
    expect(calls[0].body).toEqual({ lecture: "k1", notions: NAMES });
    expect(await prepareExam(page, fake(404))).toBe("gone");
    expect(await prepareExam(page, fake(500))).toBe("error");
    expect(await prepareExam({ notions: ["a"] }, fake(200))).toBe("error");
    expect(calls).toHaveLength(3);
  });
});
