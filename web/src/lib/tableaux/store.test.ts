import { describe, expect, it } from "vitest";

import {
  boardHref, boardOf, boardQuery, BOARDS_KEY, dateLabel, filterBoards, forgetLocal, localBoards, MAX_BOARDS, MAX_QUERY, MAX_STATEMENT, parseBoards, SENT_KEY,
  sendLocalOnce, serverBoards, withBackup, withBoard, withState,
  type SavedBoard,
} from "./store";

function memory(start: Record<string, string> = {}) {
  const data = new Map(Object.entries(start));
  return {
    data,
    getItem: (k: string) => data.get(k) ?? null,
    setItem: (k: string, v: string) => void data.set(k, v),
  };
}

const board = (id: string, over: Partial<SavedBoard> = {}): SavedBoard => ({
  id, title: `Leçon ${id}`, mode: "notion", subject: "maths", date: "2026-12-08T10:00:00.000Z", state: "en_cours", query: "enonce=x&mode=notion", ...over,
});

describe("S14e: the boards kept in the browser", () => {
  it("keeps a lesson and lists the most recent first", async () => {
    const storage = memory();
    const store = localBoards(storage);
    expect(await store.list()).toEqual([]);
    await store.save(board("a", { date: "2026-12-06T10:00:00.000Z" }));
    await store.save(board("b", { date: "2026-12-08T10:00:00.000Z" }));
    await store.save(board("c", { date: "2026-12-07T10:00:00.000Z" }));
    expect((await store.list()).map((b) => b.id)).toEqual(["b", "c", "a"]);
    expect(JSON.parse(storage.data.get(BOARDS_KEY) ?? "{}").v).toBe(1);
  });

  it("a lesson saved again keeps its first date; a finished lesson stays finished", async () => {
    const store = localBoards(memory());
    await store.save(board("a", { date: "2026-12-06T10:00:00.000Z" }));
    await store.setState("a", "terminee");
    await store.save(board("a", { date: "2026-12-08T10:00:00.000Z", title: "Nouveau titre" }));
    expect(await store.list()).toEqual([board("a", { date: "2026-12-06T10:00:00.000Z", title: "Nouveau titre", state: "terminee" })]);
  });

  it("marks a lesson expired on the API as no longer available", async () => {
    const store = localBoards(memory());
    await store.save(board("a"));
    await store.setState("a", "expiree");
    await store.setState("zz", "expiree"); // unknown: nothing
    expect((await store.list())[0].state).toBe("expiree");
  });

  it("drops the oldest lessons beyond the limit", () => {
    let list: SavedBoard[] = [];
    for (let i = 0; i < MAX_BOARDS + 5; i++) list = withBoard(list, board(`s${i}`, { date: new Date(Date.UTC(2026, 0, 1) + i * 3_600_000).toISOString() }));
    expect(list).toHaveLength(MAX_BOARDS);
    expect(list[0].id).toBe(`s${MAX_BOARDS + 4}`);
    expect(list.some((b) => b.id === "s0")).toBe(false);
  });

  it("ignores what is badly shaped in the storage, and a storage that refuses", async () => {
    expect(parseBoards("pas du json")).toEqual([]);
    expect(parseBoards(JSON.stringify({ v: 1, boards: "x" }))).toEqual([]);
    const text = JSON.stringify({ v: 1, boards: [board("a"), { id: "b b", title: "x" }, board("a"), { ...board("c"), mode: "zz", subject: "zz", state: "zz" }, { ...board("d"), date: "hier" }] });
    expect(parseBoards(text).map((b) => [b.id, b.mode, b.subject, b.state])).toEqual([["a", "notion", "maths", "en_cours"], ["c", "notion", "autre", "en_cours"]]);
    const refused = localBoards({ getItem: () => { throw new Error("refused"); }, setItem: () => { throw new Error("full"); } });
    await refused.save(board("a"));
    expect(await refused.list()).toEqual([]);
    expect(withBoard([], { ...board("a"), id: "pas un id" })).toEqual([]);
    expect(withState([board("a")], "a", "terminee")[0].state).toBe("terminee");
  });
});

describe("S14e: the entry of a lesson and its address", () => {
  const header = { title: "  Théorème de Pythagore ", mode: "notion", plan: [{ id: "s1", title: "Le triangle rectangle" }] };
  const now = new Date("2026-12-08T09:30:00.000Z");

  it("is made from the session, the header and the address of the lesson", () => {
    const params = new URLSearchParams("enonce=Pythagore&mode=notion&carte=1&vitesse=10&dev=1&session=t1");
    const b = boardOf("t1", header, params, now);
    expect(b).toEqual({ id: "t1", title: "Théorème de Pythagore", mode: "notion", subject: "maths", date: now.toISOString(), state: "en_cours", query: "enonce=Pythagore&mode=notion" });
    expect(boardHref(b as SavedBoard)).toBe("/lecon/nouvelle?enonce=Pythagore&mode=notion&session=t1");
  });

  it("keeps a document read by its id, and a long statement only shortened", () => {
    expect(boardQuery(new URLSearchParams("lecture=abc123&exercice=2&mode=exercise&arrets=guide&session=t1"))).toBe("arrets=guide&exercice=2&lecture=abc123&mode=exercise");
    const long = "a".repeat(5000);
    const kept = new URLSearchParams(boardQuery(new URLSearchParams({ enonce: long, mode: "exercise" })));
    expect(kept.get("enonce")).toHaveLength(MAX_STATEMENT);
    // another alphabet: longer once in the address, cut further so that the lesson is still kept
    const arabic = boardQuery(new URLSearchParams({ enonce: "م".repeat(400), mode: "notion" }));
    expect(arabic.length).toBeLessThanOrEqual(MAX_QUERY);
    expect(new URLSearchParams(arabic).get("enonce")).toBe("م".repeat(150));
    expect(boardOf("t1", { title: "X" }, new URLSearchParams({ enonce: "م".repeat(400) }))).not.toBeNull();
  });

  it("takes the mode of the address when the header has none; no entry without a title or a session", () => {
    expect(boardOf("t1", { title: "X" }, new URLSearchParams("enonce=x&mode=exam"), now)?.mode).toBe("exam");
    expect(boardOf("t1", { title: "" }, new URLSearchParams("enonce=x"), now)).toBeNull();
    expect(boardOf("", header, new URLSearchParams("enonce=x"), now)).toBeNull();
    expect(boardOf("t1", null, new URLSearchParams("enonce=x"), now)).toBeNull();
  });
});

describe("S14e: the big page: filters, search, dates", () => {
  const list = [
    board("a", { title: "Saut à ski", subject: "physique", mode: "exercise", date: "2026-12-08T08:00:00.000Z" }),
    board("b", { title: "La montée du nazisme", subject: "histoire", date: "2026-12-08T07:00:00.000Z" }),
    board("c", { title: "Théorème de Pythagore", subject: "maths", date: "2026-12-07T10:00:00.000Z" }),
    board("d", { title: "Dérivée et taux d'accroissement", subject: "maths", mode: "exam", date: "2026-12-05T10:00:00.000Z" }),
  ];
  const ids = (out: SavedBoard[]) => out.map((b) => b.id).join("");

  it("lists by date, most recent first, whatever the order given", () => {
    expect(ids(filterBoards([...list].reverse(), {}))).toBe("abcd");
  });

  it("filters by subject, by mode, and both", () => {
    expect(ids(filterBoards(list, { subject: "maths" }))).toBe("cd");
    expect(ids(filterBoards(list, { mode: "exercise" }))).toBe("a");
    expect(ids(filterBoards(list, { subject: "maths", mode: "exam" }))).toBe("d");
    expect(ids(filterBoards(list, { subject: "chimie" }))).toBe("");
  });

  it("searches the titles without accents nor capitals, every word", () => {
    expect(ids(filterBoards(list, { search: "THEOREME" }))).toBe("c");
    expect(ids(filterBoards(list, { search: "derivee taux" }))).toBe("d");
    expect(ids(filterBoards(list, { search: "  " }))).toBe("abcd");
    expect(ids(filterBoards(list, { search: "ski", subject: "maths" }))).toBe("");
  });

  it("says the date in words", () => {
    const now = new Date(2026, 11, 8, 15, 0);
    expect(dateLabel(new Date(2026, 11, 8, 0, 5).toISOString(), now)).toBe("Aujourd'hui");
    expect(dateLabel(new Date(2026, 11, 7, 23, 50).toISOString(), now)).toBe("Hier");
    expect(dateLabel(new Date(2026, 11, 6, 12, 0).toISOString(), now)).toBe("6 déc.");
    expect(dateLabel(new Date(2025, 2, 1, 12, 0).toISOString(), now)).toBe("1 mars 2025");
    expect(dateLabel("x", now)).toBe("");
  });
});

// --- B0a: the server behind the store ---------------------------------------------------------

describe("B0a: the boards on the server", () => {
  const mem = () => {
    const m = new Map<string, string>();
    return { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => void m.set(k, v), removeItem: (k: string) => void m.delete(k) };
  };
  const one = (id: string, date = "2026-12-09T10:00:00.000Z"): SavedBoard => ({ id, title: `Leçon ${id}`, mode: "notion", subject: "maths", date, state: "en_cours", query: "enonce=x" });
  const calls: { url: string; init?: RequestInit }[] = [];
  const server = (boards: SavedBoard[], ok = true) => (async (url: string, init?: RequestInit) => {
    calls.push({ url, init });
    return new Response(JSON.stringify({ boards }), { status: ok ? 200 : 503 });
  }) as unknown as typeof fetch;

  it("lists, saves and changes a state through /api/tableaux", async () => {
    calls.length = 0;
    const store = serverBoards(server([one("A", "2026-12-01T10:00:00Z"), one("B")]));
    expect((await store.list()).map((b) => b.id)).toEqual(["B", "A"]);
    await store.save(one("C"));
    await store.setState("C", "terminee");
    expect(calls.map((c) => `${c.init?.method ?? "GET"} ${c.url}`)).toEqual(["GET /api/tableaux", "PUT /api/tableaux/C", "POST /api/tableaux/C/etat"]);
    expect(JSON.parse(String(calls[2].init?.body))).toEqual({ state: "terminee" });
  });

  it("keeps the browser's copy and reads it when the server cannot answer", async () => {
    const storage = mem();
    const local = localBoards(storage);
    const store = withBackup(serverBoards(server([], false)), local);
    await store.save(one("L"));
    await store.setState("L", "terminee");
    expect(await store.list()).toEqual([{ ...one("L"), state: "terminee" }]);
    const offline = (async () => { throw new Error("offline"); }) as unknown as typeof fetch;
    expect((await withBackup(serverBoards(offline), local).list()).map((b) => b.id)).toEqual(["L"]);
  });

  it("never keeps the return of a sign-in in the request of a board", () => {
    expect(boardQuery(new URLSearchParams("enonce=x&compte=ok&session=abc"))).toBe("enonce=x");
  });

  it("sends the browser's copy once per account", async () => {
    calls.length = 0;
    const storage = mem();
    await localBoards(storage).save(one("L"));
    expect(await sendLocalOnce("s1", storage, server([]))).toBe(true);
    expect(await sendLocalOnce("s1", storage, server([]))).toBe(false);
    expect(calls.map((c) => c.url)).toEqual(["/api/tableaux/import"]);
    expect(JSON.parse(String(calls[0].init?.body)).boards.map((b: SavedBoard) => b.id)).toEqual(["L"]);
    expect(storage.getItem(SENT_KEY)).toBe("s1");
    // refused: tried again at the next visit
    const other = mem();
    await localBoards(other).save(one("M"));
    expect(await sendLocalOnce("s2", other, server([], false))).toBe(false);
    expect(other.getItem(SENT_KEY)).toBeNull();
    forgetLocal(storage);
    expect(storage.getItem(BOARDS_KEY)).toBeNull();
  });
});
