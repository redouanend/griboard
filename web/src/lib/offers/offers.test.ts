import { describe, expect, it } from "vitest";

import { COMPARISON, euros, hourPrice, MONTH_MINUTES, OFFERS, PLAN_KEY, readPlan, STUDENT_OFFER, studentLine, timeLeft } from "./offers";

const store = (start: Record<string, string> = {}) => {
  const data = { ...start };
  return { data, getItem: (k: string) => data[k] ?? null, setItem: (k: string, v: string) => void (data[k] = v) };
};

describe("S14d: the grid of the beta, in minutes (DECISIONS, 08/12)", () => {
  it("holds the four cards with their price and minutes, the monthly one put forward", () => {
    expect(OFFERS.map((o) => [o.id, euros(o.cents), o.minutes, o.monthly])).toEqual([
      ["pass", "9,99 €", 360, false],
      ["mensuel", "14,99 €", 420, true],
      ["trimestriel", "12,99 €", 420, true],
      ["annuel", "9,99 €", 420, true],
    ]);
    expect(OFFERS.filter((o) => o.featured).map((o) => o.id)).toEqual(["mensuel"]);
    expect(MONTH_MINUTES).toBe(420);
  });

  it("says the time in minutes on every card, never in hours", () => {
    for (const o of OFFERS) {
      expect(o.detail).toMatch(new RegExp(`${o.minutes} min`));
      expect(o.detail).not.toMatch(/\d\s?h\b|heure/);
    }
    expect(OFFERS[2].detail).toContain(euros(3 * OFFERS[2].cents)); // 38,97 €
    expect(OFFERS[3].detail).toContain(euros(12 * OFFERS[3].cents)); // 119,88 €
  });

  it("keeps the student offer behind its link", () => {
    expect(STUDENT_OFFER).toMatchObject({ cents: 999, minutes: 240 });
    expect(studentLine()).toBe("9,99 €/mois · 240 min");
  });

  it("compares with a private teacher at about 2 € an hour", () => {
    const monthly = OFFERS.find((o) => o.id === "mensuel")!;
    expect(Math.round(hourPrice(monthly))).toBe(COMPARISON.major);
    expect(COMPARISON.teacher).toBe(30);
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

  it("shows « 18 min cette semaine » and the button to a free student", () => {
    expect(timeLeft("gratuit")).toMatchObject({ label: "18 min cette semaine", upgrade: true });
  });

  it("shows only the minutes left to a subscriber", () => {
    const t = timeLeft("abonne");
    expect(t.upgrade).toBe(false);
    expect(t.label).toMatch(/^\d+ min restantes$/);
  });
});
