// S11g: a pause that holds: the start followed again after a cut, a page loaded again takes up
// the lesson, a lesson gone says so; the first name of the settings.
import { describe, expect, it } from "vitest";

import { FIL_START, filReducer } from "./fil";
import { followStart, liveSession, loadKept, saveKept } from "./live";
import { cleanName, sanitizeSettings } from "./settings";

const sse = (...events: object[]) => events.map((e) => `data: ${JSON.stringify(e)}\n\n`).join("");

function response(text: string, status = 200): Response {
  return new Response(text, { status, headers: { "content-type": "text/event-stream" } });
}

const noWait = async () => undefined;

describe("followStart", () => {
  it("a stream cut during a pause is followed again from where it was, never asked again", async () => {
    const calls: string[] = [];
    const first = async () => {
      calls.push("POST");
      return response(sse({ type: "session", id: "abc123" }, { type: "header", header: {} })); // cut
    };
    const again = async (id: string, n: number) => {
      calls.push(`flux ${id} ${n}`);
      return response(sse({ type: "step", step: { id: "s1" } }, { type: "end", status: "valide" }));
    };
    const got = [];
    for await (const ev of followStart(first, again, { sleep: noWait })) got.push(ev.type);
    expect(got).toEqual(["session", "header", "step", "end"]);
    expect(calls).toEqual(["POST", "flux abc123 2"]);
  });

  it("only heartbeats for a while is not a cut; a network error is retried, then given up", async () => {
    let n = 0;
    const again = async () => {
      n += 1;
      throw new TypeError("network");
    };
    const first = async () => response(`: ping\n\n${sse({ type: "session", id: "abc123" })}: ping\n\n`);
    const run = async () => {
      for await (const ev of followStart(first, again, { sleep: noWait, tries: 3 })) void ev;
    };
    await expect(run()).rejects.toThrow("cut");
    expect(n).toBe(3); // three reconnections, then given up
  });

  it("a page loaded again follows its session from the event reached; a lesson gone says so", async () => {
    const calls: string[] = [];
    const first = async () => {
      calls.push("POST");
      return response("");
    };
    const again = async (id: string, since: number) => {
      calls.push(`flux ${id} ${since}`);
      return since === 3 ? response(sse({ type: "end", status: "valide" })) : response("", 404);
    };
    const got = [];
    for await (const ev of followStart(first, again, { id: "abc123", since: 3, sleep: noWait })) got.push(ev.type);
    expect(got).toEqual(["end"]);
    const gone = async () => {
      for await (const ev of followStart(first, again, { id: "abc123", since: 1, sleep: noWait })) void ev;
    };
    await expect(gone()).rejects.toThrow("expired");
    expect(calls).not.toContain("POST");
  });

  it("a refused start is not followed again", async () => {
    const run = async () => {
      for await (const ev of followStart(async () => response("", 409), async () => response(""))) void ev;
    };
    await expect(run()).rejects.toThrow("busy");
  });
});

describe("a page loaded again", () => {
  it("reads the session of the URL, only a session id", () => {
    expect(liveSession(new URLSearchParams("enonce=x&session=a1b2c3d4e5f6"))).toBe("a1b2c3d4e5f6");
    expect(liveSession(new URLSearchParams("session=../x"))).toBe("");
    expect(liveSession(new URLSearchParams("session=" + "a".repeat(41)))).toBe("");
    expect(liveSession(new URLSearchParams("enonce=x"))).toBe("");
  });

  it("restores the steps written, the hidden solutions and the student's events", () => {
    const store = new Map<string, string>();
    const storage = { getItem: (k: string) => store.get(k) ?? null, setItem: (k: string, v: string) => void store.set(k, v) };
    saveKept(storage, "abc123", { events: [{ step: "s1", kind: "reponse", text: "4", correct: true }], hidden: ["s1", "zz"] });
    const kept = loadKept(storage, "abc123");
    expect(kept.events[0].text).toBe("4");
    const header = { title: "T", layout: "cahier", plan: [{ id: "s1" }, { id: "s2" }] } as never;
    const steps = [{ id: "s1", beats: [] }, { id: "s2", beats: [] }] as never;
    const st = filReducer({ ...FIL_START, rev: 4 }, { type: "restore", id: "abc123", mode: "expose", header, steps, hidden: kept.hidden, started: true });
    expect(st.id).toBe("abc123");
    expect(st.steps.map((s) => s.id)).toEqual(["s1", "s2"]);
    expect(st.hidden).toEqual(["s1"]); // a step not there is dropped
    expect(st.mode).toBe("expose");
    expect(st.started && st.status === "valide" && st.rev === 5).toBe(true);
    expect(loadKept({ getItem: () => "{bad" }, "x")).toEqual({ events: [], hidden: [] });
  });
});

describe("the first name (« Ton prénom »)", () => {
  it("keeps letters, spaces, hyphens and apostrophes", () => {
    expect(cleanName("  Anne-Laure ")).toBe("Anne-Laure");
    expect(cleanName("Zoé<script>")).toBe("Zoéscript");
    expect(cleanName("N'Golo")).toBe("N'Golo");
    expect(sanitizeSettings({ name: "Redouane" }).name).toBe("Redouane");
    expect(sanitizeSettings({ name: 3 }).name).toBe("");
  });
});
