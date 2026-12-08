import { describe, expect, it } from "vitest";

import { CARD_TAIL, cardStart, goLabel, KNOWN_MS, portraitUrl, waitFor, wantsCard } from "./tutor-choice";
import type { Tutor, TutorList } from "./tutors";

const tutor = (id: string, name: string): Tutor => ({ id, name, gender: "", color: "#000", summary: "", voice: "v", relances: {} });
const LIST: TutorList = { default: "samuel", tutors: [tutor("lea", "Léa"), tutor("hugo", "Hugo"), tutor("ines", "Inès"), tutor("samuel", "Samuel")] };

describe("S14d: the card of the tutors", () => {
  it("is asked by the home page only", () => {
    expect(wantsCard(new URLSearchParams(`enonce=x${CARD_TAIL}`))).toBe(true);
    expect(wantsCard(new URLSearchParams("enonce=x"))).toBe(false);
    expect(wantsCard(new URLSearchParams("enonce=x&carte=0"))).toBe(false);
  });

  it("shows the four tutors at the first lesson, the default one preselected", () => {
    expect(cardStart(LIST, "")).toEqual({ mode: "first", tutor: LIST.tutors[3] });
    // a tutor that no longer exists: as a first lesson
    expect(cardStart(LIST, "zoe").mode).toBe("first");
  });

  it("shows the tutor kept for 3 s afterwards", () => {
    expect(cardStart(LIST, "ines")).toEqual({ mode: "known", tutor: LIST.tutors[2] });
    expect(KNOWN_MS).toBe(3000);
  });

  it("names the portrait and the button", () => {
    expect(portraitUrl("lea")).toBe("/tuteurs/lea.svg");
    expect(goLabel("Samuel")).toBe("C'est parti avec Samuel");
  });

  it("waits for the session, never for ever", async () => {
    let calls = 0;
    const sleep = async () => undefined;
    expect(await waitFor(() => (++calls >= 3 ? "abc" : ""), 1000, 50, sleep)).toBe("abc");
    expect(await waitFor(() => "", 200, 50, sleep)).toBeNull();
  });
});
