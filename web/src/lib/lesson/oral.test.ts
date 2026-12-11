// O1: the times of an oral intervention (simulated clock).
import { describe, expect, it, vi } from "vitest";
import { OralTimes, postOralTimes, postOralTrace, type OralRecord } from "./oral";

// the times alone (Q1: the trace goes with them, tested below)
const t = (r: OralRecord | null | undefined) => {
  if (!r) return r;
  const { trace: _trace, ...times } = r; // eslint-disable-line @typescript-eslint/no-unused-vars -- left out
  return times;
};

function clock() {
  let t = 0;
  return { now: () => t, at: (v: number) => (t = v) };
}

describe("OralTimes", () => {
  it("measures each stage from the end of the speech, once, and sends the record", () => {
    const c = clock();
    const sent: OralRecord[] = [];
    const o = new OralTimes(c.now, (r) => sent.push(r));
    c.at(10_600);
    o.begin(10_000); // last words at 10 s, the final text sent 0.6 s later
    o.attach(3);
    c.at(11_900);
    o.mark("premiere_phrase"); // the first sentence streamed before the decision is whole
    c.at(12_300);
    o.mark("decision");
    c.at(12_400);
    o.mark("premiere_phrase"); // the rest of the answer: never counted again
    c.at(15_000);
    expect(t(o.finish(true))).toEqual({ texte_final: 600, premiere_phrase: 1900, decision: 2300, reprise: 5000, tour: 3 });
    expect(sent).toHaveLength(1);
    expect(o.finish(true)).toBeNull(); // sent once
  });

  it("measures nothing for a typed intervention; a turn left open is sent at the next one", () => {
    const c = clock();
    const sent: OralRecord[] = [];
    const o = new OralTimes(c.now, (r) => sent.push(r));
    o.mark("decision");
    o.attach(1);
    expect(o.finish()).toBeNull();
    o.begin(0);
    c.at(500);
    o.begin(400); // the student spoke again before any resume
    expect(sent.map(t)).toEqual([{ texte_final: 0 }]);
    expect(t(o.finish(false))).toEqual({ texte_final: 100 }); // no resume: the lesson waits
  });

  it("simulated budget: the first sentence streamed (S13r, kept) before the whole decision", () => {
    // end of speech 0.5 s (a sentence clearly over, SN4), first sentence of `dit` written after
    // 0.8 s of the decision, voice 0.35 s, whole decision 1.7 s, answer 3 s long
    const c = clock();
    const runOne = (streamed: boolean) => {
      const out: OralRecord[] = [];
      const o = new OralTimes(c.now, (r) => out.push(r));
      c.at(500);
      o.begin(0);
      c.at(500 + (streamed ? 800 : 1700) + 350);
      o.mark("premiere_phrase");
      c.at(500 + 1700);
      o.mark("decision");
      c.at(500 + (streamed ? 800 : 1700) + 350 + 3000);
      o.finish(true);
      return out[0];
    };
    expect(t(runOne(false))).toEqual({ texte_final: 500, premiere_phrase: 2550, decision: 2200, reprise: 5550 });
    expect(t(runOne(true))).toEqual({ texte_final: 500, premiere_phrase: 1650, decision: 2200, reprise: 4650 });
  });

  it("posts to the API of the lesson, never throws", async () => {
    const f = vi.fn(() => Promise.reject(new Error("offline")));
    postOralTimes("abc", { tour: 2, decision: 1200 }, f as unknown as typeof fetch);
    expect(f).toHaveBeenCalledWith("/api/generation/fil/abc/intervention/temps", expect.objectContaining({ method: "POST" }));
    await Promise.resolve();
  });

  it("Q1: keeps the trace of the intervention (heard, board before, said) and posts it once the board settled", () => {
    vi.useFakeTimers();
    try {
      const c = clock();
      const o = new OralTimes(c.now);
      let board = { ids: ["a", "b"], etape: "s2", temps: 4 };
      o.board = () => board;
      o.heard("efface le");
      o.note({ annonce: "ignored: no turn begun" });
      c.at(600);
      o.begin(0);
      o.note({ transcription: "efface le tableau", nettoye: "efface le tableau", ordre: "effacer_tableau" });
      o.note({ annonce: "C'est effacé.", echo: undefined });
      board = { ids: [], etape: "s2", temps: 4.5 };
      const r = o.finish(true)!;
      expect(r.trace).toMatchObject({ provisoire: "efface le", transcription: "efface le tableau", ordre: "effacer_tableau", annonce: "C'est effacé.", avant: { ids: ["a", "b"] } });
      expect(typeof r.trace?.debut).toBe("number");
      const f = vi.fn(() => Promise.resolve(new Response(null, { status: 204 })));
      postOralTrace("abc", { ...r, tour: 7 }, () => board, 800, f as unknown as typeof fetch);
      expect(f).not.toHaveBeenCalled();
      vi.advanceTimersByTime(800);
      const [url, init] = f.mock.calls[0] as unknown as [string, RequestInit];
      expect(url).toBe("/api/generation/fil/abc/intervention/trace");
      const body = JSON.parse(String(init.body));
      expect(body).toMatchObject({ tour: 7, apres: { ids: [] }, avant: { ids: ["a", "b"] }, temps: { texte_final: 600, reprise: 600 } });
      // the next intervention starts clean (no provisional words of this one)
      o.begin(0);
      expect(o.finish()?.trace?.provisoire).toBeUndefined();
    } finally {
      vi.useRealTimers();
    }
  });
});
