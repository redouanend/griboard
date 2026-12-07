import { describe, expect, it, vi } from "vitest";
import type { Block } from "@/lib/board/prepared";
import type { ElState } from "@/lib/board/state";
import { actionReaction } from "./blocks";
import { reactionTo } from "./chat";
import { EarlyAnswer, sameQuestion, Tape } from "./early";
import { boardItems, pointedBlocks, pointTimes, POINT_MIN_MS, spokenMs } from "./pointing";

const el = (id: string, e: Record<string, unknown>, more: Partial<ElState> = {}): ElState =>
  ({ id, el: { id, ...e }, isAsk: false, board: 0, order: 0, seg: 0, draw: 1, fade: false, erase: 0, hl: null, ...more }) as unknown as ElState;

const ELS = [
  el("t1", { type: "text", text: "Volume   d'un cône" }),
  el("f1", { type: "math", tex: "V = \\frac{1}{3} \\pi r^2 h" }),
  el("fig", { type: "figure", w: 300, h: 200 }),
  el("lab", { type: "text", text: "h", in: "fig" }),
  el("later", { type: "math", tex: "x" }, { draw: 0 }),
  el("q", { type: "text", text: "À toi" }, { isAsk: true }),
];

describe("S13v: the board sent with an intervention", () => {
  it("lists what is drawn: id, type, short text; a figure gets the texts drawn in it", () => {
    expect(boardItems(ELS)).toEqual([
      { id: "t1", type: "texte", texte: "Volume d'un cône" },
      { id: "f1", type: "formule", texte: "V = \\frac{1}{3} \\pi r^2 h" },
      { id: "fig", type: "figure", texte: "h" },
    ]);
  });
  it("keeps the 40 most recent, texts cut at 160", () => {
    const many = Array.from({ length: 50 }, (_, i) => el(`e${i}`, { type: "text", text: "a".repeat(300) }));
    const out = boardItems(many);
    expect(out).toHaveLength(40);
    expect(out[0].id).toBe("e10");
    expect(out[0].texte).toHaveLength(160);
  });
});

describe("S13v: the elements pointed at while the tutor answers", () => {
  const blocks: Block[] = [
    { id: "f1", kind: "text", box: [0, 400, 300, 60] },
    { id: "fig", kind: "figure", box: [600, 100, 300, 200] },
  ];
  it("an element inside a figure is its figure; unknown ids dropped, each block once", () => {
    expect(pointedBlocks(["lab", "nope", "f1", "fig"], ELS, blocks).map((b) => b.id)).toEqual(["fig", "f1"]);
  });
  it("moves evenly through the answer, at least POINT_MIN_MS on each", () => {
    expect(pointTimes(1, 5000)).toEqual([0]);
    expect(pointTimes(2, 6000)).toEqual([0, 3000]);
    expect(pointTimes(3, 1000)).toEqual([0, POINT_MIN_MS, 2 * POINT_MIN_MS]);
    expect(spokenMs("un deux trois quatre cinq six sept huit neuf dix onze douze treize")).toBe(5000);
  });
});

describe("S13v: the answer prepared from the provisional results", () => {
  const timers = { set: (f: () => void, ms: number) => setTimeout(f, ms) as unknown as number, clear: (id: number) => clearTimeout(id) };
  it("the same question: same words, or one word recognised otherwise (never a negation)", () => {
    expect(sameQuestion("pourquoi on divise par trois", "Pourquoi on divise par trois ?")).toBe(true);
    expect(sameQuestion("pourquoi on divise par trois", "pourquoi on divise par 3")).toBe(true);
    expect(sameQuestion("pourquoi on divise par trois", "pourquoi on divise par trois ici")).toBe(false); // went on
    expect(sameQuestion("c'est pas la hauteur", "c'est la la hauteur")).toBe(false); // a negation
    expect(sameQuestion("et h", "et r")).toBe(false); // too short for one word changed
  });
  it("a tape plays the lines already there, then the next ones, then its result", async () => {
    let push: (l: number) => void = () => undefined;
    let end: (r: string) => void = () => undefined;
    const tape = new Tape<number, string>((p) => { push = p; return new Promise((r) => (end = r)); });
    push(1);
    const seen: number[] = [];
    const done = tape.play((l) => seen.push(l));
    push(2);
    end("fin");
    expect(await done).toBe("fin");
    expect(seen).toEqual([1, 2]);
  });
  it("sent after 300 ms of stable words; the sentence goes on: aborted, sent again; taken at the end", () => {
    vi.useFakeTimers();
    const started: { text: string; signal: AbortSignal }[] = [];
    const early = new EarlyAnswer((text, signal) => (started.push({ text, signal }), text), timers);
    early.heard("pourquoi on");
    vi.advanceTimersByTime(200);
    early.heard("pourquoi on divise"); // still speaking: nothing sent yet
    vi.advanceTimersByTime(299);
    expect(started).toHaveLength(0);
    vi.advanceTimersByTime(1);
    expect(started.map((s) => s.text)).toEqual(["pourquoi on divise"]);
    early.heard("pourquoi on divise par trois"); // a pause in the middle, then it went on
    expect(started[0].signal.aborted).toBe(true);
    vi.advanceTimersByTime(300);
    expect(started.map((s) => s.text)).toEqual(["pourquoi on divise", "pourquoi on divise par trois"]);
    expect(early.take("Pourquoi on divise par trois ?")).toBe("pourquoi on divise par trois");
    expect([early.calls, early.dropped]).toEqual([2, 1]); // both count in the cap
    vi.useRealTimers();
  });
  it("the final text differs: the prepared answer is dropped (and aborted)", () => {
    vi.useFakeTimers();
    const signals: AbortSignal[] = [];
    const early = new EarlyAnswer((t, s) => (signals.push(s), t), timers);
    early.heard("c'est quoi le rayon");
    vi.advanceTimersByTime(300);
    expect(early.take("c'est quoi le rayon du cône en bas")).toBeNull();
    expect(signals[0].aborted).toBe(true);
    expect(early.take("x")).toBeNull(); // nothing left
    vi.useRealTimers();
  });
  it("simulated delays: end of speech → cached reaction and → first sentence of the answer", () => {
    // model + voice of the first sentence ≈ 1.6 s; end of speech detected 0.7 s after the last
    // words; the last words stable from the start of that silence: prepared 0.3 s in
    const MODEL_MS = 1600, END_MS = 700, REACTION_MS = 120;
    const before = END_MS + MODEL_MS; // S13u: sent at the end of the speech
    const after = END_MS + Math.max(0, MODEL_MS - (END_MS - 300)); // S13v: sent 0.3 s after the last words
    expect(END_MS + REACTION_MS).toBeLessThan(1000); // the cached « D'accord… »
    expect(before - after).toBe(400);
    expect(after).toBe(1900);
  });
});

describe("S13v: an immediate reaction, from the cache, for each way in", () => {
  it("an action: its phrase at the click (« Autrement » and « Plus simple »: another way)", () => {
    expect(actionReaction("autrement")).toBe("autrement");
    expect(actionReaction("simple")).toBe("autrement");
    expect(actionReaction("expliquer")).toBe("tableau");
    expect(actionReaction("exemple")).toBe("tableau");
  });
  it("a typed question or a raised hand: a cached reaction chosen without the model", () => {
    expect(reactionTo("Pourquoi on divise par trois ?")).toBeTruthy();
    expect(reactionTo("je comprends pas")).toBeTruthy();
  });
});
