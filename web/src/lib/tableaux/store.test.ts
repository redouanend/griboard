import { describe, expect, it } from "vitest";

import {
  boardHref, boardOf, boardQuery, BOARDS_KEY, dateLabel, filterBoards, localBoards, MAX_BOARDS, MAX_QUERY, MAX_STATEMENT, parseBoards, withBoard, withState,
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
