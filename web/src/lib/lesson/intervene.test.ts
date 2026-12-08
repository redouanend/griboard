import { describe, expect, it } from "vitest";

import { isNothing, settingNotice, wantsMore } from "./intervene";

describe("S13d: the raised hand and the check", () => {
  it("« non », « c'est bon »: no question after all", () => {
    for (const t of ["Non", "non merci", "C'est bon !", "rien", "Non, ça va.", "pas de question"]) expect([t, isNothing(t)]).toEqual([t, true]);
    for (const t of ["Non, pourquoi on dérive ?", "Oui j'ai une question", "comment on trouve r ?"]) expect([t, isNothing(t)]).toEqual([t, false]);
  });

  it("the answer to « C'est plus clair ? »: more only when the student says so", () => {
    for (const t of ["non", "Pas vraiment", "toujours pas", "j'ai pas compris", "et pourquoi 3 ?"]) expect([t, wantsMore(t)]).toEqual([t, true]);
    for (const t of ["oui", "Oui merci", "d'accord", "c'est clair", ""]) expect([t, wantsMore(t)]).toEqual([t, false]);
  });
});

describe("S13d: a notice when a setting changes", () => {
  it("says when it takes effect", () => {
    expect(settingNotice("mode", "expose")).toBe("Mode « J'écoute » : dès la prochaine question");
    expect(settingNotice("tutor", "lea")).toBe("Nouvelle voix à la prochaine étape");
    expect(settingNotice("gribou", false)).toBe("Gribou ne posera plus les questions");
    expect(settingNotice("gribou", true, { gribouAsks: false })).toContain("Je participe");
    expect(settingNotice("listen", false)).toContain("🎙️");
    expect(settingNotice("font", "x")).toBeNull();
  });
});
