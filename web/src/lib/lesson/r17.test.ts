import { readFileSync } from "node:fs";
import path from "node:path";

import { describe, expect, it } from "vitest";

import { floor } from "./floor";
import { askQuestion, Speaker, type Said } from "./gribou";
import { askAgain, ASK_TRIES, atQuestion, waitTurn } from "./gribou-turn";
import { settingNotice } from "./intervene";
import { stepToggleShown } from "./step-toggle";

const Q: Said = { text: "Que vaut la pente ?", url: "/q.wav", duration: 2, words: null };
const at = { segStep: "s3", segKind: "ask", waiting: true, cueAsk: false, decided: false, answered: false, busy: false };

describe("R17 (feedback 90): the « Pas à pas » button", () => {
  it("shown in the top bar; in a notebook, only with the bar of the mode", () => {
    expect(stepToggleShown({ cahier: false, modeBar: false })).toBe(true);
    expect(stepToggleShown({ cahier: false, modeBar: true })).toBe(true);
    expect(stepToggleShown({ cahier: true, modeBar: true })).toBe(true);
    expect(stepToggleShown({ cahier: true, modeBar: false })).toBe(false);
  });

  it("the same notice as the box of the settings", () => {
    expect(settingNotice("stepMode", true)).toBe("Pas à pas : dès le prochain temps");
    expect(settingNotice("stepMode", false)).toBe("Lecture continue : dès maintenant");
  });

  it("pressed with `stepMode`, and changed through the settings' own setter (the box follows)", () => {
    const src = readFileSync(path.join(__dirname, "LessonScreen.tsx"), "utf8");
    const button = src.slice(src.indexOf('data-action="step-mode"') - 200, src.indexOf('data-action="step-mode"') + 400);
    expect(button).toContain("aria-pressed={settings.stepMode}");
    expect(button).toContain('setSetting("stepMode", !settings.stepMode)');
    expect(button).toContain(">Pas à pas</button>");
    // the box of the settings reads the same value
    expect(src).toMatch(/checked=\{settings\.stepMode\} onChange=\{\(e\) => set\("stepMode", e\.target\.checked\)\}/);
  });
});

describe("R17 (feedback 89): a question of Gribou asked in full, or not at all", () => {
  it("the lesson is at the question: its box, or the tutor's last word before it", () => {
    expect(atQuestion("s3", at)).toBe(true);
    expect(atQuestion("s3", { ...at, segKind: "beat", waiting: false, cueAsk: true })).toBe(true);
    expect(atQuestion("s3", { ...at, segStep: "s4", segKind: "beat", waiting: false })).toBe(false);
    expect(atQuestion("s3", { ...at, decided: true })).toBe(false);
    expect(atQuestion("s3", { ...at, answered: true })).toBe(false);
    expect(atQuestion("s3", { ...at, busy: true })).toBe(false);
    expect(atQuestion("", at)).toBe(false);
  });

  // piste 1: the question comes after the time kept for it (10 s after /suite): another voice
  // already plays (the tutor goes on): Gribou waits for its end, never cuts it
  it("a late question waits for the voice playing to end, then is asked", async () => {
    let busyFor = 3;
    const waited: number[] = [];
    const ok = await waitTurn(() => true, () => busyFor-- > 0, async (ms) => void waited.push(ms), 1000, 100);
    expect(ok).toBe(true);
    expect(waited).toEqual([100, 100, 100]);
  });

  it("a late question is not asked once the lesson left it, nor after waiting too long", async () => {
    let still = 2;
    expect(await waitTurn(() => still-- > 0, () => true, async () => undefined, 1000, 100)).toBe(false);
    expect(await waitTurn(() => true, () => true, async () => undefined, 300, 100)).toBe(false);
  });

  it("left during the opening phrase: the question is never shown nor said", async () => {
    let here = true;
    const said: string[] = [];
    const how = await askQuestion(Promise.resolve(Q), {
      still: () => here,
      entry: async () => {
        said.push("entree");
        here = false; // « Continuer », another step
      },
      usable: (s) => !!s?.url,
      gribou: async (s) => void said.push(`gribou:${s.text}`),
      written: async () => void said.push("ecrit"),
      wait: async () => undefined,
    });
    expect(how).toBe("rien");
    expect(said).toEqual(["entree"]);
  });

  it("not at the question any more when it should start: nothing at all", async () => {
    const said: string[] = [];
    const how = await askQuestion(Promise.resolve(Q), {
      still: () => false,
      entry: async () => void said.push("entree"),
      usable: () => true,
      gribou: async () => void said.push("gribou"),
      written: async () => void said.push("ecrit"),
      wait: async () => undefined,
    });
    expect(how).toBe("rien");
    expect(said).toEqual([]);
  });

  // piste 2: the question of the mini-step q1t cut by the lesson resuming (another voice takes
  // the floor): it still waits for an answer, so it is asked again, in full
  it("cut by another voice while it still waits: « coupee », asked again (a few times at most)", async () => {
    const how = await askQuestion(Promise.resolve(Q), {
      still: () => true,
      entry: async () => true,
      usable: () => true,
      gribou: async () => false, // stopped by the resuming voice
      written: async () => true,
      wait: async () => undefined,
    });
    expect(how).toBe("coupee");
    expect(askAgain(how, 1, true)).toBe(true);
    expect(askAgain(how, ASK_TRIES, true)).toBe(false);
    expect(askAgain(how, 1, false)).toBe(false); // answered or left: never again
  });

  it("the opening phrase cut: the question is not said over the other voice", async () => {
    const said: string[] = [];
    const how = await askQuestion(Promise.resolve(Q), {
      still: () => true,
      entry: async () => false,
      usable: () => true,
      gribou: async () => void said.push("gribou"),
      written: async () => void said.push("ecrit"),
      wait: async () => undefined,
    });
    expect(how).toBe("coupee");
    expect(said).toEqual([]);
  });

  it("cut while the lesson left it: « rien », never asked again", async () => {
    let here = true;
    const how = await askQuestion(Promise.resolve(Q), {
      still: () => here,
      entry: async () => true,
      usable: () => true,
      gribou: async () => {
        here = false;
        return false;
      },
      written: async () => true,
      wait: async () => undefined,
    });
    expect(how).toBe("rien");
    expect(askAgain(how, 1, false)).toBe(false);
  });

  it("asked in full: never asked again", () => {
    expect(askAgain("gribou", 1, true)).toBe(false);
    expect(askAgain("ecrit", 1, true)).toBe(false);
    expect(askAgain(undefined, 1, true)).toBe(false);
  });

  it("Gribou's phrase: stopped by another voice is a cut, a sound that fails is not", async () => {
    floor.reset();
    const fake = (play: () => Promise<void>) =>
      ({ src: "", currentTime: 0, onended: null, onerror: null, play, pause: () => undefined }) as unknown as HTMLAudioElement;
    const sp = new Speaker(fake(() => Promise.resolve()));
    const said = sp.play("/q.mp3");
    floor.claim({ stop: () => undefined }); // the lesson resumes: its voice takes the floor
    expect(await said).toBe(false);
    expect(sp.cut).toBe(true);
    const failing = new Speaker(fake(() => Promise.reject(new Error("NotAllowedError"))));
    expect(await failing.play("/q.mp3")).toBe(false);
    expect(failing.cut).toBe(false);
    floor.reset();
  });
});
