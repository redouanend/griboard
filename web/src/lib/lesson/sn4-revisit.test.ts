// SN4: the next visit (recall, next objective, the copy read again once the API forgot the lesson).
import { describe, expect, it } from "vitest";
import type { Scenario } from "@/lib/scenario/types";
import { parseBoards, STATE_LABELS } from "@/lib/tableaux/store";
import { loadResume, loadResumeAtStep, RESUME_PREFIX, saveResume } from "./cahier";
import { keepLesson, LESSON_KEPT_PREFIX, LESSONS_INDEX_KEY, loadLesson, MAX_KEPT_LESSONS, revisitNote, type KeptLesson } from "./revisit";

const lesson = (n = 4): KeptLesson =>
  ({
    header: { title: "Le cône", plan: Array.from({ length: n }, (_, i) => ({ id: `s${i + 1}`, title: `Notion ${i + 1}`, kind: "explain", dur: 30 })) },
    steps: [{ id: "s1", kind: "explain", beats: [{ say: "…" }] }],
  }) as unknown as KeptLesson;

function memory(limit = Infinity) {
  const data = new Map<string, string>();
  const size = () => [...data.values()].reduce((n, v) => n + v.length, 0);
  return {
    data,
    getItem: (k: string) => data.get(k) ?? null,
    setItem: (k: string, v: string) => {
      if (size() - (data.get(k)?.length ?? 0) + v.length > limit) throw new Error("QuotaExceededError");
      data.set(k, v);
    },
    removeItem: (k: string) => void data.delete(k),
  };
}

describe("the recall of a board opened again (SN4)", () => {
  const s = lesson(6) as unknown as Scenario;
  it("says in one sentence what was seen, and the next objective", () => {
    expect(revisitNote(s, "s3")).toEqual({ recall: "La dernière fois, on a vu « Notion 1 » et « Notion 2 ».", next: "Prochain objectif : « Notion 3 »." });
    expect(revisitNote(s, "s2").recall).toBe("La dernière fois, on a vu « Notion 1 ».");
    expect(revisitNote(s, "s6").recall).toBe("La dernière fois, on a vu notamment « Notion 3 », « Notion 4 » et « Notion 5 ».");
  });
  it("a lesson just begun, or a step out of the plan (the opening): no invented recall", () => {
    expect(revisitNote(s, "s1")).toEqual({ recall: "La dernière fois, on venait de commencer.", next: "Prochain objectif : « Notion 1 »." });
    expect(revisitNote(s, "accueil")).toEqual({ recall: "La dernière fois, on venait de commencer.", next: "" });
    expect(revisitNote(s, undefined).next).toBe("");
  });
});

describe("the copy of a lesson kept in the browser (SN4)", () => {
  it("is kept and read again; the voice and the answers are not in it", () => {
    const store = memory();
    keepLesson(store, "abc", lesson());
    expect(loadLesson(store, "abc")).toEqual(lesson());
    expect(Object.keys(JSON.parse(store.data.get(LESSON_KEPT_PREFIX + "abc")!))).toEqual(["v", "header", "steps"]);
    expect(loadLesson(store, "other")).toBeNull();
  });
  it("nothing to keep, or an unreadable copy: none, never an error", () => {
    const store = memory();
    keepLesson(store, "", lesson());
    keepLesson(store, "a", null);
    keepLesson(store, "a", { ...lesson(), steps: [] });
    expect(store.data.size).toBe(0);
    store.data.set(LESSON_KEPT_PREFIX + "bad", "{pas du json");
    store.data.set(LESSON_KEPT_PREFIX + "empty", JSON.stringify({ header: { plan: [] }, steps: [] }));
    store.data.set(LESSON_KEPT_PREFIX + "noplan", JSON.stringify({ header: {}, steps: [{}] }));
    for (const id of ["bad", "empty", "noplan"]) expect(loadLesson(store, id)).toBeNull();
  });
  it("keeps the most recent lessons only", () => {
    const store = memory();
    for (let i = 0; i < MAX_KEPT_LESSONS + 3; i++) keepLesson(store, `l${i}`, lesson());
    keepLesson(store, "l5", lesson()); // written again: the most recent
    const ids = JSON.parse(store.data.get(LESSONS_INDEX_KEY)!) as string[];
    expect(ids).toHaveLength(MAX_KEPT_LESSONS);
    expect(ids[ids.length - 1]).toBe("l5");
    expect(loadLesson(store, "l0")).toBeNull();
    expect(loadLesson(store, "l2")).toBeNull();
    expect(loadLesson(store, "l3")).not.toBeNull();
  });
  it("a full storage drops the oldest copies, and never throws", () => {
    const one = JSON.stringify({ v: 1, ...lesson() }).length;
    const store = memory(one * 3 + 200);
    for (const id of ["a", "b", "c", "d"]) keepLesson(store, id, lesson());
    expect(loadLesson(store, "d")).not.toBeNull();
    expect(loadLesson(store, "a")).toBeNull();
    const tiny = memory(10);
    expect(() => keepLesson(tiny, "x", lesson())).not.toThrow();
    expect(loadLesson(tiny, "x")).toBeNull();
  });
});

describe("the position of a lesson read again (SN4)", () => {
  it("is found by the step it was at, whatever the opening steps before", () => {
    const store = memory();
    saveResume(store, "fil-abc", { seg: 7, shown: ["s2"], decided: ["s2"], at: 5, step: "s3" });
    const segments = [{ stepId: "s1" }, { stepId: "s2" }, { stepId: "s2" }, { stepId: "s3" }, { stepId: "s3" }];
    expect(loadResumeAtStep(store, "fil-abc", segments)).toEqual({ seg: 3, shown: ["s2"], decided: ["s2"], at: 5, step: "s3" });
    expect(loadResume(store, "fil-abc", 20)?.seg).toBe(7); // the lesson « au fil » keeps its own
  });
  it("no step kept, a step the copy does not hold, or the first one: from the start", () => {
    const store = memory();
    const segments = [{ stepId: "s1" }, { stepId: "s2" }];
    expect(loadResumeAtStep(store, "fil-none", segments)).toBeNull();
    store.data.set(RESUME_PREFIX + "fil-old", JSON.stringify({ seg: 3, shown: [], decided: [], at: 1 }));
    expect(loadResumeAtStep(store, "fil-old", segments)).toBeNull();
    saveResume(store, "fil-x", { seg: 3, shown: [], decided: [], at: 1, step: "s9" });
    expect(loadResumeAtStep(store, "fil-x", segments)).toBeNull();
    saveResume(store, "fil-y", { seg: 3, shown: [], decided: [], at: 1, step: "s1" });
    expect(loadResumeAtStep(store, "fil-y", segments)).toBeNull();
  });
});

describe("« Mes tableaux » (SN4)", () => {
  it("knows a lesson that can only be read again", () => {
    const text = JSON.stringify({ v: 1, boards: [{ id: "abc", title: "Le cône", mode: "notion", subject: "maths", date: "2026-12-09T10:00:00.000Z", state: "a_relire", query: "" }] });
    expect(parseBoards(text)[0].state).toBe("a_relire");
    expect(STATE_LABELS.a_relire).toBe("À relire (sans voix)");
  });
});

describe("B0g: a finished board opened again", () => {
  it("is kept as finished: its last segment, whatever its length", () => {
    const store = new Map<string, string>();
    const storage = { getItem: (k: string) => store.get(k) ?? null, setItem: (k: string, v: string) => void store.set(k, v) };
    saveResume(storage, "fini", { seg: 0, shown: ["s1"], decided: [], at: 1, step: "s3", ended: true });
    expect(loadResume(storage, "fini", 9)).toMatchObject({ seg: 8, ended: true, shown: ["s1"] });
    const segs = [{ stepId: "a" }, { stepId: "b" }, { stepId: "c" }];
    expect(loadResumeAtStep(storage, "fini", segs)).toMatchObject({ seg: 2, ended: true });
    expect(loadResume(storage, "fini", 1)).toBeNull(); // nothing to show
  });
});
