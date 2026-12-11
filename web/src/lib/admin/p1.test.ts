import { describe, expect, it } from "vitest";

import { creditLines, percent, rolesOf, startsLine, tokens, type Follow } from "./admin";

const follow = (roles: Record<string, number>): Follow => ({
  depuis: "2026-12-11T00:00:00+01:00",
  jetons_par_role: Object.fromEntries(Object.entries(roles).map(([r, usd]) => [r, { entree: 1, cache: 0, sortie: 1, total: 2, cout_usd: usd }])),
  etapes: 0,
  etapes_escaladees: 0,
  part_escalade: null,
  alerte_escalade: false,
  phrases_voix: 0,
  phrases_cache: 0,
  part_cache_voix: null,
  lecons: 0,
  minutes_lecon: 0,
  cout_lecons_usd: 0,
  cout_minute_usd: null,
  hors_contrat: 0,
});

describe("P1: the costs followed on /admin", () => {
  it("writes shares and tokens in French", () => {
    expect(percent(0.1234)).toBe("12,3 %");
    expect(percent(null)).toBe("—");
    expect(tokens(950)).toBe("950");
    expect(tokens(12_345)).toBe("12,3 k");
    expect(tokens(4_560_000)).toBe("4,56 M");
  });

  it("lists every role, the most expensive of the 7 days first", () => {
    const week = follow({ scenario: 1, echanges: 0.2, escalade: 3 });
    const day = follow({ figure: 0.01 });
    expect(rolesOf({ jour: day, semaine: week })).toEqual(["escalade", "scenario", "echanges", "figure"]);
  });
});

describe("R22: credit out tile", () => {
  it("is empty when all is well", () => {
    expect(creditLines(undefined)).toEqual([]);
    expect(creditLines([])).toEqual([]);
  });
  it("names the provider and the time of the refusal (Paris)", () => {
    expect(creditLines([{ fournisseur: "gemini", refus: "2026-12-11T13:32:05+00:00" }])).toEqual(["Crédit épuisé chez gemini · refus à 14:32"]);
    expect(creditLines([{ fournisseur: "speechify", refus: "??" }])).toEqual(["Crédit épuisé chez speechify"]);
  });
});

describe("F2: the starts refused on /admin", () => {
  it("writes the share and the time lost in French", () => {
    expect(startsLine(follow({}))).toBe("—");
    expect(startsLine({ ...follow({}), departs: 3, departs_refuses: 0, part_departs_refuses: 0 })).toBe("0/3 (0 %)");
    const refused = { ...follow({}), departs: 4, departs_refuses: 1, part_departs_refuses: 0.25, temps_perdu_departs_s: 13, temps_perdu_par_refus_s: 13 };
    expect(startsLine(refused)).toBe("1/4 (25 %) · 13,0 s perdues (13,0 s par refus)");
  });
  it("R26: the exact times, and how many starts refused were measured", () => {
    const refused = { ...follow({}), departs: 4, departs_refuses: 2, part_departs_refuses: 0.5, temps_perdu_departs_s: 13, temps_perdu_par_refus_s: 13 };
    expect(startsLine({ ...refused, temps_perdu_mesures: 1 })).toBe("2/4 (50 %) · 13,0 s perdues (13,0 s par refus), mesuré sur 1");
    expect(startsLine({ ...refused, temps_perdu_mesures: 2, temps_perdu_par_refus_s: 6.5 })).toBe("2/4 (50 %) · 13,0 s perdues (6,5 s par refus)");
    expect(startsLine({ ...refused, temps_perdu_mesures: 0, temps_perdu_departs_s: 0, temps_perdu_par_refus_s: null })).toBe("2/4 (50 %) · temps perdu non mesuré");
  });
});
