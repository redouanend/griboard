import { describe, expect, it } from "vitest";

import DEFAULT_JSON from "./grille.json";
import { COMPARISON, DEFAULT_GRID, euros, fetchGrid, hourPrice, MONTH_MINUTES, OFFERS, offersOf, PLAN_KEY, readGrid, readPlan, STUDENT_OFFER, studentLine, studentOfferOf, timeLeft } from "./offers";

const store = (start: Record<string, string> = {}) => {
  const data = { ...start };
  return { data, getItem: (k: string) => data[k] ?? null, setItem: (k: string, v: string) => void (data[k] = v) };
};

// the minutes come from the default copy of the API's grid (api/app/grille.py)
const minutesOf = (id: string) => DEFAULT_JSON.offres.find((o) => o.id === id)!.minutes;

describe("B0h: the grid of the beta, from the API (DECISIONS, minutes ajustées 10/12)", () => {
  it("holds the four cards with their price and minutes, the monthly one put forward", () => {
    expect(OFFERS.map((o) => [o.id, euros(o.cents), o.minutes, o.monthly])).toEqual([
      ["pass", "9,99 €", minutesOf("pass"), false],
      ["mensuel", "12,99 €", minutesOf("mensuel"), true],
      ["trimestriel", "11,99 €", minutesOf("trimestriel"), true],
      ["annuel", "9,99 €", minutesOf("annuel"), true],
    ]);
    expect(OFFERS.filter((o) => o.featured).map((o) => o.id)).toEqual(["mensuel"]);
    expect(MONTH_MINUTES).toBe(minutesOf("mensuel"));
    expect(DEFAULT_GRID.gratuit).toEqual({ offertes: 30, semaine: 15 }); // TEMPS_*_MIN of the API
  });

  it("says the time in minutes on every card, never in hours", () => {
    for (const o of OFFERS) {
      expect(o.detail).toMatch(new RegExp(`${o.minutes} min`));
      expect(o.detail).not.toMatch(/\d\s?h\b|heure/);
    }
    expect(OFFERS[0].detail).toBe(`7 jours · ${minutesOf("pass")} minutes`);
    expect(OFFERS[2].detail).toContain("35,97 € tous les 3 mois");
    expect(OFFERS[3].detail).toContain("119,88 € par an");
  });

  it("keeps the student offer behind its link", () => {
    expect(STUDENT_OFFER).toMatchObject({ cents: 699, minutes: minutesOf("etudiant") });
    expect(studentLine()).toBe(`6,99 €/mois · ${minutesOf("etudiant")} min`);
  });

  it("compares with a private teacher, Major from the monthly card", () => {
    const monthly = OFFERS.find((o) => o.id === "mensuel")!;
    const perHour = 12.99 / (minutesOf("mensuel") / 60);
    expect(hourPrice(monthly)).toBeCloseTo(perHour, 3);
    expect(COMPARISON).toEqual({ teacher: 30, major: perHour.toFixed(1).replace(".", ",") });
  });

  it("follows the API's grid, and keeps the default copy when it is broken", async () => {
    const changed = structuredClone(DEFAULT_GRID);
    changed.offres.find((o) => o.id === "mensuel")!.cents = 1499;
    changed.offres.find((o) => o.id === "etudiant")!.minutes = 200;
    const read = readGrid(changed);
    expect(offersOf(read).find((o) => o.id === "mensuel")!.cents).toBe(1499);
    expect(studentOfferOf(read).detail).toBe("200 min par mois · sur simple déclaration");
    expect(readGrid({ offres: [] })).toBe(DEFAULT_GRID);
    expect(readGrid(null)).toBe(DEFAULT_GRID);
    const ok = (async () => new Response(JSON.stringify(changed))) as unknown as typeof fetch;
    expect((await fetchGrid(ok)).offres.find((o) => o.id === "mensuel")!.cents).toBe(1499);
    const down = (async () => { throw new Error("down"); }) as unknown as typeof fetch;
    expect(await fetchGrid(down)).toBe(DEFAULT_GRID);
  });
});

describe("S14d: the simulated plan and the time pill", () => {
  it("is free by default, and follows the developer setting", () => {
    expect(readPlan("", null)).toBe("gratuit");
    const s = store();
    expect(readPlan("?offre=abonne", s)).toBe("abonne");
    expect(s.data[PLAN_KEY]).toBe("abonne");
    expect(readPlan("", s)).toBe("abonne"); // kept
    expect(readPlan("?offre=gratuit", s)).toBe("gratuit");
    expect(readPlan("?offre=premium", store({ [PLAN_KEY]: "x" }))).toBe("gratuit");
  });

  it("holds when the storage is refused", () => {
    const refused = { getItem: () => { throw new Error("no"); }, setItem: () => { throw new Error("no"); } };
    expect(readPlan("", refused)).toBe("gratuit");
  });

  it("shows « 12 min cette semaine » and the button to a free student", () => {
    expect(timeLeft("gratuit")).toMatchObject({ label: "12 min cette semaine", upgrade: true });
  });

  it("shows only the minutes left to a subscriber", () => {
    const t = timeLeft("abonne");
    expect(t.upgrade).toBe(false);
    expect(t.label).toMatch(/^\d+ min restantes$/);
  });
});
