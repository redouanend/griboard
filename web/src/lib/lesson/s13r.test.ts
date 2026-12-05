import { describe, expect, it } from "vitest";
import { reactionTo, slower, smallTalk } from "./chat";
import { VoiceFloor } from "./floor";
import { SpokenLog } from "./spoken";

describe("S13r: small talk answered without the model", () => {
  it("knows « tu m'entends ? » and its friends", () => {
    expect(smallTalk("Tu m'entends ?")).toBe("entendu");
    expect(smallTalk("allô, est-ce que tu m'entends ?")).toBe("entendu");
    expect(smallTalk("Tu es là ?")).toBe("entendu");
    expect(smallTalk("Répète s'il te plaît")).toBe("repete");
    expect(smallTalk("Pardon ?")).toBe("repete");
    expect(smallTalk("plus lentement")).toBe("lentement");
    expect(smallTalk("tu vas trop vite")).toBe("lentement");
    expect(smallTalk("Attends")).toBe("attends");
    expect(smallTalk("merci beaucoup")).toBe("merci");
  });
  it("leaves the real questions to the model", () => {
    expect(smallTalk("tu m'entends quand je parle de la vitesse du son ?")).toBeNull();
    expect(smallTalk("pourquoi le son change ?")).toBeNull();
    expect(smallTalk("attends je comprends pas pourquoi c'est un tiers")).toBeNull();
    expect(smallTalk("")).toBeNull();
  });
  it("reacts « Bonne question… » to a question, « D'accord… » otherwise", () => {
    expect(reactionTo("pourquoi le son change")).toBe("bonne_question");
    expect(reactionTo("c'est quoi une onde")).toBe("bonne_question");
    expect(reactionTo("je comprends pas")).toBe("autrement"); // S13s: its own reaction
  });
  it("slows down one notch, never below 0.75", () => {
    expect(slower(1, [0.5, 0.75, 1, 1.25])).toBe(0.75);
    expect(slower(0.75, [0.5, 0.75, 1])).toBe(0.75);
  });
});

describe("S13r: never two voices at once", () => {
  it("a new voice stops the one playing", () => {
    const floor = new VoiceFloor();
    const stopped: string[] = [];
    const step = { stop: () => stopped.push("step") };
    const hook = { stop: () => stopped.push("hook") };
    floor.claim(step);
    const release = floor.claim(hook); // « D'accord… » while the step's voice played
    expect(stopped).toEqual(["step"]);
    expect(floor.count).toBe(1);
    expect(floor.busy(step)).toBe(true); // the step's voice waits
    release();
    expect(floor.busy(step)).toBe(false);
  });
  it("two phrases started together: only the last one plays", () => {
    const floor = new VoiceFloor();
    let playing = 0;
    const play = () => {
      playing++;
      const h = { stop: () => playing-- };
      floor.claim(h);
    };
    play();
    play();
    expect(playing).toBe(1);
  });
});

describe("S13r: the echo window", () => {
  it("what was said in the last 4 s is still an echo", () => {
    let t = 0;
    const log = new SpokenLog(() => t);
    log.start("Aujourd'hui, on voit l'effet Doppler.")();
    t = 3500;
    expect(log.isEcho("on voit les fêtes de pleins")).toBe(true);
    t = 9000;
    expect(log.isEcho("on voit les fêtes de pleins")).toBe(false);
  });
});
