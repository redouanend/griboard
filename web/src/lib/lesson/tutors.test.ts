import { describe, expect, it } from "vitest";

import { DEFAULT_SETTINGS, sanitizeSettings } from "./settings";
import {
  chosenTutor, clipsOf, nextVariant, phraseUrl, readTutors, RelancePicker, situationOf, startOver,
} from "./tutors";

const API = {
  default: "samuel",
  tutors: [
    { id: "lea", name: "Léa", gender: "femme", color: "#B4497A", summary: "Patiente", voice: "speechify-lea", relances: { bonne: 4, erreur: 4, voyons: 3 } },
    { id: "samuel", name: "Samuel", gender: "homme", color: "#3B5B8C", summary: "Calme", voice: "speechify-romain", relances: { bonne: 1 } },
    { id: "BAD id", name: "x" },
  ],
};

describe("S11d tutors", () => {
  it("reads the tutor list and picks the chosen or the default one", () => {
    const list = readTutors(API)!;
    expect(list.tutors.map((t) => t.id)).toEqual(["lea", "samuel"]);
    expect(chosenTutor(list, "lea").name).toBe("Léa");
    expect(chosenTutor(list, "").id).toBe("samuel");
    expect(chosenTutor(list, "inconnu").id).toBe("samuel");
    expect(readTutors({ tutors: [] })).toBeNull();
    expect(readTutors(null)).toBeNull();
  });

  it("never says the same variant twice in a row", () => {
    let last: number | undefined;
    let seed = 1;
    const rnd = () => ((seed = (seed * 9301 + 49297) % 233280) / 233280);
    for (let i = 0; i < 60; i++) {
      const got = nextVariant(4, last, rnd);
      expect(got).not.toBe(last);
      expect(got).toBeGreaterThanOrEqual(0);
      expect(got).toBeLessThan(4);
      last = got;
    }
    expect(nextVariant(1, 0)).toBe(0);
  });

  it("picks relance keys per situation", () => {
    const lea = readTutors(API)!.tutors[0];
    const picker = new RelancePicker(() => 0);
    expect(picker.key(lea, "bonne")).toBe("bonne.0");
    expect(picker.key(lea, "bonne")).toBe("bonne.1"); // not 0 again
    expect(picker.key(lea, "indice")).toBeNull(); // none for this tutor
    expect(phraseUrl("lea", "bonne.1")).toBe("/api/voix/tuteurs/lea/dire/bonne.1");
  });

  it("maps the moments of the player to situations", () => {
    expect(situationOf("qcm", true)).toBe("bonne");
    expect(situationOf("qcm", false)).toBe("erreur");
    expect(situationOf("qcm", null)).toBeNull(); // a free answer: judged in S12
    expect(situationOf("ne_sais_pas")).toBe("ne_sais_pas");
    expect(situationOf("indice")).toBe("indice");
    expect(situationOf("solution")).toBe("solution");
    expect(situationOf("reprise")).toBe("reprendre");
  });

  it("reads the clips of the spoken start, a failed text left out", () => {
    const raw = {
      type: "voice",
      beats: [{ url: "/api/voix/lecon/a.mp3" }, null, { url: "https://ailleurs/x.mp3" }],
      texts: ["Voyons ça…", "L'énoncé.", "Autre"],
    };
    expect(clipsOf(raw)).toEqual([{ url: "/api/voix/lecon/a.mp3", text: "Voyons ça…" }]);
    expect(clipsOf({ type: "none" })).toEqual([]);
  });

  it("starts step 1 only after the spoken start, even when it is ready before", () => {
    // step 1 ready while the statement is read: the lesson waits for the end of the start
    expect(startOver({ debut: false, plan: false, header: true })).toBe(false);
    // the header came: the plan is announced before step 1
    expect(startOver({ debut: true, plan: false, header: true })).toBe(false);
    expect(startOver({ debut: true, plan: true, header: true })).toBe(true);
    // no header yet when the statement ends: nothing more is said, step 1 when it comes
    expect(startOver({ debut: true, plan: false, header: false })).toBe(true);
  });

  it("keeps the tutor in the settings", () => {
    expect(DEFAULT_SETTINGS.tutor).toBe("");
    expect(sanitizeSettings({ tutor: "hugo" }).tutor).toBe("hugo");
    expect(sanitizeSettings({ tutor: "<script>" }).tutor).toBe("");
    expect(sanitizeSettings({ tutor: 3 }).tutor).toBe("");
  });
});
