import { afterEach, describe, expect, it } from "vitest";

import { listen, type Recognition } from "../lesson/speech";
import { apiWake, setWake, speechStarted, WAKE_EVERY_MS } from "./reveil";

afterEach(() => setWake(null));

describe("the voice woken when the student starts speaking (R2, I1)", () => {
  it("once every 5 s at most, nothing without a lesson", () => {
    speechStarted(0); // no lesson: nothing
    const woken: number[] = [];
    setWake(() => void woken.push(1));
    speechStarted(1000);
    speechStarted(1000 + WAKE_EVERY_MS - 1);
    speechStarted(1000 + WAKE_EVERY_MS);
    expect(woken).toHaveLength(2);
  });

  it("the first provisional words of the browser's recognition wake it", () => {
    let rec: Recognition | null = null;
    class Fake {
      lang = "";
      continuous = false;
      interimResults = false;
      onresult: Recognition["onresult"] = null;
      onerror: Recognition["onerror"] = null;
      onend: Recognition["onend"] = null;
      constructor() {
        rec = this as unknown as Recognition;
      }
      start() {}
      stop() {}
      abort() {}
    }
    const woken: string[] = [];
    setWake(() => void woken.push("reveil"));
    const texts: string[] = [];
    listen({ onText: (t) => void texts.push(t), onDone: () => undefined, onError: () => undefined, transcribe: () => Promise.resolve("") }, { SpeechRecognition: Fake } as never);
    rec!.onresult?.({ resultIndex: 0, results: [{ isFinal: false, 0: { transcript: "pour" } }] });
    rec!.onresult?.({ resultIndex: 0, results: [{ isFinal: false, 0: { transcript: "pourquoi" } }] });
    expect(woken).toEqual(["reveil"]);
    expect(texts).toEqual(["pour", "pourquoi"]);
  });

  it("apiWake posts to the lesson's route", () => {
    const asked: string[] = [];
    apiWake("abc", ((url: string, init: RequestInit) => {
      asked.push(`${init.method} ${url}`);
      return Promise.resolve(new Response(null, { status: 204 }));
    }) as unknown as typeof fetch)();
    expect(asked).toEqual(["POST /api/generation/fil/abc/voix/reveil"]);
  });
});
