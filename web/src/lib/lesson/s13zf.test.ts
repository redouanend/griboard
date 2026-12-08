// S13zf: the voice after the trial of 08/12 (evening): a phrase paused from outside gives the
// floor back; a hidden tab no longer stops the lesson; a long programme over several beats;
// one welcome per intervention.
import { afterEach, describe, expect, it, vi } from "vitest";

import { nextTick, onAway, onVisibility } from "./away";
import { reactsAtOnce } from "./chat";
import { FIL_START, type FilState } from "./fil";
import { floor } from "./floor";
import { ACCUEIL, openingScenario, unsaidOpening } from "./opening";
import { playPhrase } from "./tutors";
import { stepSig } from "./voice";

/** An <audio> as playPhrase uses it. */
function fakeAudio() {
  const a = {
    src: "", paused: true, ended: false,
    onended: null as null | (() => void), onerror: null as null | (() => void), onplaying: null as null | (() => void), onpause: null as null | (() => void),
    play() {
      a.paused = false;
      return Promise.resolve();
    },
    pause() {
      if (a.paused) return;
      a.paused = true;
      a.onpause?.();
    },
    finish() {
      // the browser at the end of a sound: `pause` then `ended`
      a.ended = true;
      a.paused = true;
      a.onpause?.();
      a.onended?.();
    },
  };
  return a;
}

afterEach(() => floor.reset());

describe("playPhrase: the floor is always given back", () => {
  it("a phrase paused from outside (page left, student speaking) is over: the lesson's voice may start again", async () => {
    const audio = fakeAudio();
    const lesson = { stop: vi.fn() };
    const said = playPhrase(audio as never, "/a.wav");
    expect(floor.busy(lesson)).toBe(true);
    audio.pause(); // before S13zf: never resolved, the floor kept for ever (no voice until a reload)
    expect(await said).toBe(false);
    expect(floor.busy(lesson)).toBe(false);
    expect(floor.count).toBe(0);
  });

  it("a phrase that ends by itself is said", async () => {
    const audio = fakeAudio();
    const said = playPhrase(audio as never, "/a.wav");
    audio.finish();
    expect(await said).toBe(true);
    expect(floor.count).toBe(0);
  });

  it("the late `pause` event of the phrase before does not end the new one", async () => {
    const audio = fakeAudio();
    const first = playPhrase(audio as never, "/a.wav");
    const second = playPhrase(audio as never, "/b.wav"); // takes the floor: the first is stopped
    expect(await first).toBe(false);
    audio.onpause?.(); // the event of that stop comes late, while the new phrase plays
    expect(floor.count).toBe(1);
    audio.finish();
    expect(await second).toBe(true);
  });
});

function fakeDoc(state: DocumentVisibilityState = "visible") {
  const doc = new EventTarget() as EventTarget & { visibilityState: DocumentVisibilityState; show: (s: DocumentVisibilityState) => void };
  doc.visibilityState = state;
  doc.show = (s) => {
    doc.visibilityState = s;
    doc.dispatchEvent(new Event("visibilitychange"));
  };
  return doc;
}

function fakeWin() {
  const frames = new Map<number, (now: number) => void>();
  const timers = new Map<number, () => void>();
  let n = 0;
  return {
    frames, timers,
    requestAnimationFrame: (f: (now: number) => void) => (frames.set(++n, f), n),
    cancelAnimationFrame: (id: number) => void frames.delete(id),
    setTimeout: (f: () => void) => (timers.set(++n, f), n),
    clearTimeout: (id: number) => void timers.delete(id),
  };
}

describe("a hidden tab no longer pauses the lesson", () => {
  it("onAway fires when the page is left, not when its tab is hidden", () => {
    const win = new EventTarget();
    const away = vi.fn();
    const off = onAway(away, win as never);
    win.dispatchEvent(new Event("pagehide"));
    expect(away).toHaveBeenCalledTimes(1);
    off();
    win.dispatchEvent(new Event("pagehide"));
    expect(away).toHaveBeenCalledTimes(1);
  });

  it("onVisibility tells hidden then shown", () => {
    const doc = fakeDoc();
    const seen: boolean[] = [];
    const off = onVisibility((h) => seen.push(h), doc as never);
    doc.show("hidden");
    doc.show("visible");
    off();
    doc.show("hidden");
    expect(seen).toEqual([true, false]);
  });

  it("the player ticks on a frame when shown, on a timer when hidden", () => {
    const tick = vi.fn();
    const win = fakeWin();
    nextTick(tick, fakeDoc("visible") as never, win as never);
    expect([win.frames.size, win.timers.size]).toEqual([1, 0]);
    [...win.frames.values()][0](12);
    expect(tick).toHaveBeenCalledWith(12);
    const hidden = fakeWin();
    nextTick(tick, fakeDoc("hidden") as never, hidden as never);
    expect([hidden.frames.size, hidden.timers.size]).toEqual([0, 1]);
    [...hidden.timers.values()][0]();
    expect(tick).toHaveBeenCalledTimes(2);
  });

  it("a frame pending when the tab is hidden is replaced by a timer (and back), the tick runs once", () => {
    const tick = vi.fn();
    const win = fakeWin();
    const doc = fakeDoc("visible");
    nextTick(tick, doc as never, win as never);
    doc.show("hidden"); // the frame would never come while hidden
    expect([win.frames.size, win.timers.size]).toEqual([0, 1]);
    doc.show("visible");
    expect([win.frames.size, win.timers.size]).toEqual([1, 0]);
    [...win.frames.values()][0](5);
    doc.show("hidden"); // already run: nothing planned again
    expect(tick).toHaveBeenCalledTimes(1);
    expect(win.timers.size).toBe(0);
  });

  it("cancelled: no tick", () => {
    const tick = vi.fn();
    const win = fakeWin();
    const doc = fakeDoc("hidden");
    const cancel = nextTick(tick, doc as never, win as never);
    cancel();
    expect(win.timers.size).toBe(0);
    doc.show("visible");
    expect(win.frames.size).toBe(0);
    expect(tick).not.toHaveBeenCalled();
  });
});

describe("the programme said over several beats", () => {
  const header = {
    version: 1, lang: "fr", layout: "cahier", title: "Le contrôle", mode: "exercise",
    plan: [{ id: "s1", title: "Question 2 : écrire", kind: "explain", dur: 30 }, { id: "s2", title: "Question 2 : en déduire", kind: "explain", dur: 30 }],
  } as unknown as NonNullable<FilState["header"]>;

  it("the beats after the second are only said: each text of the API has its beat (and its voice)", () => {
    const start = ["Aujourd'hui, on voit le contrôle.", "On va voir deux choses : question 2, écrire.", "Et enfin, question 2, en déduire."];
    const sc = openingScenario({ ...FIL_START, header, steps: [] }, { hello: "Bonjour !", start }, { mode: "exercise" })!;
    const prog = sc.steps[1];
    expect(prog.beats.map((b) => b.say)).toEqual(start);
    expect(prog.beats[2].do).toEqual([]);
    expect(prog.beats[1].do).toHaveLength(2); // the plan is written once, during the first
    expect(stepSig(prog as never)).toBe(JSON.stringify([...start, "|"]));
  });
});

describe("one welcome per intervention", () => {
  it("a reaction said at once is told to the API (no welcome of the model after it)", () => {
    expect(reactsAtOnce("pourquoi on divise par deux ?", true)).toBe(true); // « Bonne question… »
    expect(reactsAtOnce("pourquoi on divise par deux ?", false)).toBe(false); // voice off: nothing said
    expect(reactsAtOnce("et ?", true)).toBe(false); // no reaction fits: the model welcomes
    expect(reactsAtOnce("tu m'entends ?", true)).toBe(false); // small talk: no model at all
  });
});

describe("a sentence of the opening shown in the subtitle is always said", () => {
  it("its voice failed, the voice on: not shown; voice off: shown (read)", () => {
    expect(unsaidOpening(ACCUEIL, false, true)).toBe(true);
    expect(unsaidOpening(ACCUEIL, true, true)).toBe(false);
    expect(unsaidOpening(ACCUEIL, false, false)).toBe(false);
    expect(unsaidOpening("s1", false, true)).toBe(false); // a step of the lesson is still read
  });
});
