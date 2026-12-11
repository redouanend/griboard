// R8: the browser's delay at the start counts from the real start of the generation and starts
// again at each event of the server (point 55); « Où en es-tu ? » only right after a wrong
// answer, in the step-by-step mode (point 5 decided after R7).
import { describe, expect, it } from "vitest";

import { scaleAfter, scaleAsked, withWrong } from "./confidence";
import { followStart } from "./live";
import { LIVE_STALL_MS, START_WATCH, stallHeld, watchStart, type StartWatch } from "./startWatch";

const sse = (...events: object[]) => events.map((e) => `event: x\ndata: ${JSON.stringify(e)}\n\n`).join("");
const response = (text: string) => new Response(text, { status: 200, headers: { "content-type": "text/event-stream" } });
const noWait = async () => undefined;

const run = (types: string[], document: boolean): StartWatch => types.reduce((w, t) => watchStart(w, t, document), START_WATCH);

describe("R8 (point 55): the browser's delay at the start", () => {
  it("is 45 s and is held while a document is read and while the student chooses", () => {
    expect(LIVE_STALL_MS).toBe(45_000);
    expect(stallHeld(run(["session"], true))).toBe(true); // the reading
    expect(stallHeld(run(["session", "attente", "attente"], true))).toBe(true); // a long reading
    expect(stallHeld(run(["session", "lecture"], true))).toBe(false); // the generation starts
    expect(stallHeld(run(["session", "choix"], true))).toBe(true); // the card of choice
    expect(stallHeld(run(["session", "figure"], true))).toBe(true); // a missing figure asked
  });

  it("counts from the session when nothing is read, and as before once the start is over", () => {
    expect(stallHeld(run(["session"], false))).toBe(false);
    expect(stallHeld(run([], false))).toBe(true); // nothing asked to the server yet
    expect(stallHeld(run(["session", "choix", "end"], true))).toBe(false); // ended
  });

  it("starts again at every event of the server, `attente` included", () => {
    const a = run(["session", "lecture"], true);
    const b = watchStart(a, "attente", true);
    expect(b.beat).toBe(a.beat + 1);
    expect(stallHeld(b)).toBe(false);
  });

  it("a waiting event is never counted to follow a cut stream again", async () => {
    const calls: string[] = [];
    const first = async () => response(sse({ type: "session", id: "abc123" }, { type: "attente" }, { type: "lecture" }, { type: "attente" }));
    const again = async (id: string, n: number) => {
      calls.push(`flux ${id} ${n}`);
      return response(sse({ type: "end", status: "valide" }));
    };
    const got: string[] = [];
    for await (const ev of followStart(first, again, { sleep: noWait })) got.push(ev.type);
    expect(got).toEqual(["session", "attente", "lecture", "attente", "end"]);
    expect(calls).toEqual(["flux abc123 2"]); // session + lecture: 2 events kept by the API
  });
});

describe("R8 (point 5): « Où en es-tu ? » only after a wrong answer, step by step", () => {
  it("never after an explanation or a right answer", () => {
    let wrong: ReadonlySet<string> = new Set();
    wrong = withWrong(wrong, "s2", true);
    wrong = withWrong(wrong, "s3", null); // not judged
    expect([...scaleAfter(true, wrong)]).toEqual([]);
    wrong = withWrong(wrong, "s4", false);
    expect([...scaleAfter(true, wrong)]).toEqual(["s4"]);
    expect(withWrong(wrong, "s4", false)).toBe(wrong); // once per step
  });

  it("only in the step-by-step mode with a tutor behind", () => {
    const wrong = new Set(["s4"]);
    const on = (stepMode: boolean, mode: string) => scaleAfter(scaleAsked({ stepMode, canAnswer: true, mode }), wrong).size > 0;
    expect(on(true, "interactif")).toBe(true);
    expect(on(false, "interactif")).toBe(true); // A1: « Je participe » took it over
    expect(on(true, "expose")).toBe(false);
    expect(scaleAfter(scaleAsked({ stepMode: true, canAnswer: false }), wrong).size).toBe(0);
  });
});
