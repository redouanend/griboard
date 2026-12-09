import { describe, expect, it } from "vitest";

import { settingNotice } from "./intervene";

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
