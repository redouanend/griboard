import { describe, expect, it } from "vitest";
import { VoiceFloor } from "./floor";

// R15 (retour 85): while the card of the tutors is open, only its preview speaks.
describe("R15: the floor of the voices while the card of the tutors is open", () => {
  it("a voice of the lesson claiming the floor is stopped at once, the preview goes on", async () => {
    const floor = new VoiceFloor();
    const stopped: string[] = [];
    floor.cardOpen(true);
    const preview = floor.markCard({ stop: () => stopped.push("preview") });
    floor.claim(preview);
    floor.claim({ stop: () => stopped.push("welcome") }); // « Bonjour … ! » of the lesson
    floor.claim({ stop: () => stopped.push("gribou") });
    await Promise.resolve();
    expect(stopped).toEqual(["welcome", "gribou"]);
    expect(floor.count).toBe(1); // the preview only
  });

  it("the step's voice waits (busy) while the card is open, never the preview", () => {
    const floor = new VoiceFloor();
    const step = { stop: () => undefined };
    const preview = floor.markCard({ stop: () => undefined });
    floor.cardOpen(true);
    expect(floor.busy(step)).toBe(true);
    expect(floor.busy(preview)).toBe(false);
    floor.cardOpen(false);
    expect(floor.busy(step)).toBe(false);
    expect(floor.cardShown).toBe(false);
  });

  it("the card opening stops a voice of the lesson already playing", () => {
    const floor = new VoiceFloor();
    const stopped: string[] = [];
    floor.claim({ stop: () => stopped.push("programme") });
    floor.cardOpen(true);
    expect(stopped).toEqual(["programme"]);
  });

  it("the student speaking (an echo of the preview heard) never cuts the preview", () => {
    const floor = new VoiceFloor();
    const stopped: string[] = [];
    floor.cardOpen(true);
    const preview = floor.markCard({ stop: () => stopped.push("preview") });
    floor.claim(preview);
    floor.studentSpeaks(true);
    expect(stopped).toEqual([]);
    floor.studentSpeaks(false);
  });

  it("another preview cuts the first one (one voice at a time on the card too)", () => {
    const floor = new VoiceFloor();
    const stopped: string[] = [];
    floor.cardOpen(true);
    floor.claim(floor.markCard({ stop: () => stopped.push("ines") }));
    floor.claim(floor.markCard({ stop: () => stopped.push("samuel") }));
    expect(stopped).toEqual(["ines"]);
  });

  it("once the card is closed the lesson's voices speak again", async () => {
    const floor = new VoiceFloor();
    const stopped: string[] = [];
    floor.cardOpen(true);
    floor.cardOpen(false);
    floor.claim({ stop: () => stopped.push("welcome") });
    await Promise.resolve();
    expect(stopped).toEqual([]);
  });
});
