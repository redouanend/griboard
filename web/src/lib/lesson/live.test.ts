import { describe, expect, it } from "vitest";

import { failureText, LIVE_START, liveReducer, liveRequest, parseSse, partialScenario, readEvents, type LiveEvent, type LiveState } from "./live";

const sse = (ev: object) => `event: x\ndata: ${JSON.stringify(ev)}\n\n`;
const header = { version: 1, lang: "fr", layout: "cahier", title: "T", mode: "exercise", plan: [{ id: "s1" }, { id: "s2" }] };
const step = (id: string) => ({ id, kind: "explain", beats: [{ say: "Bonjour." }] });

describe("parseSse", () => {
  it("keeps an unfinished event for the next chunk", () => {
    const text = sse({ type: "wait", position: 2 }) + sse({ type: "header", header }).slice(0, 20);
    const { events, rest } = parseSse(text);
    expect(events).toEqual([{ type: "wait", position: 2 }]);
    expect(rest.startsWith("event: x")).toBe(true);
  });

  it("reads CRLF and skips a broken event", () => {
    const text = "data: {broken\r\n\r\n" + sse({ type: "end", status: "valide" }).replace(/\n/g, "\r\n");
    expect(parseSse(text).events).toEqual([{ type: "end", status: "valide" }]);
  });
});

describe("liveReducer", () => {
  const run = (...evs: object[]): LiveState => evs.reduce<LiveState>((s, e) => liveReducer(s, e as LiveEvent), LIVE_START);

  it("builds the lesson received so far", () => {
    expect(partialScenario(run({ type: "wait", position: 1 }, { type: "header", header }))).toBeNull();
    const s = run({ type: "wait", position: 1 }, { type: "header", header }, { type: "step", step: step("s1") });
    expect(s.position).toBeNull();
    expect(partialScenario(s)?.steps.map((x) => x.id)).toEqual(["s1"]);
    expect(s.done).toBe(false);
  });

  it("a step sent twice is kept once; a removed step leaves the plan; the end is kept", () => {
    const s = run(
      { type: "header", header },
      { type: "step", step: step("s1") },
      { type: "step", step: step("s1") },
      { type: "plan", plan: [{ id: "s1" }], removed: "s2" },
      { type: "end", status: "partiel", reason: "" },
    );
    expect(s.steps).toHaveLength(1);
    expect(s.header?.plan).toEqual([{ id: "s1" }]);
    expect([s.done, s.status]).toEqual([true, "partiel"]);
  });
});

describe("liveRequest", () => {
  it("reads the statement and its options, with safe defaults", () => {
    expect(liveRequest(new URLSearchParams("mode=notion"))).toBeNull();
    expect(liveRequest(new URLSearchParams("enonce=%20R%C3%A9soudre%202x%3D4&mode=bad&arrets=guide"))).toEqual({
      statement: "Résoudre 2x=4",
      mode: "exercise",
      level: "lycée",
      stops: "guide",
    });
  });
});

describe("readEvents", () => {
  it("reads events cut anywhere between chunks", async () => {
    const text = sse({ type: "header", header }) + sse({ type: "step", step: step("s1") }) + sse({ type: "end", status: "valide" });
    const bytes = new TextEncoder().encode(text);
    const body = new ReadableStream<Uint8Array>({
      start(c) {
        for (let i = 0; i < bytes.length; i += 7) c.enqueue(bytes.slice(i, i + 7));
        c.close();
      },
    });
    const got: string[] = [];
    for await (const ev of readEvents(body)) got.push(ev.type);
    expect(got).toEqual(["header", "step", "end"]);
  });
});

it("failure texts", () => {
  expect(failureText("busy")).toMatch(/déjà en cours/);
  expect(failureText("x")).toMatch(/n'a pas réussi/);
});
