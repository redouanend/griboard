import { describe, expect, it } from "vitest";

import DEFAULT_JSON from "./grille.json";
import { cardsOf, COMPARISON, DEFAULT_GRID, euros, fetchGrid, hourPrice, INCLUDED, MONTH_MINUTES, minutesRangeOf, passOf, PERIODES, PHRASES, PLAN_KEY, readGrid, readPlan, timeLeft } from "./offers";

const store = (start: Record<string, string> = {}) => {
  const data = { ...start };
  return { data, getItem: (k: string) => data[k] ?? null, setItem: (k: string, v: string) => void (data[k] = v) };
};

// the values come from the default copy of the API's grid (api/app/grille.py), never written here
const offer = (id: string) => DEFAULT_JSON.offres.find((o) => o.id === id)!;

describe("T1: three offers in three periods, from the API's grid (DECISIONS 10/12 3 h 30)", () => {
  it("shows Essentiel, Plus (framed) and Intensif for each period", () => {
    expect(PERIODES.map((p) => p.label)).toEqual(["Mensuel", "Trimestriel", "Annuel"]);
    for (const { id: periode } of PERIODES) {
      const cards = cardsOf(DEFAULT_GRID, periode);
      expect(cards.map((c) => c.id)).toEqual([`essentiel_${periode}`, `plus_${periode}`, `intensif_${periode}`]);
      expect(cards.filter((c) => c.featured).map((c) => c.offre)).toEqual(["plus"]);
      for (const c of cards) {
        expect(c.cents).toBe(offer(c.id).cents);
        expect(c.minutes).toBe(offer(c.id).minutes);
        expect(c.phrase).toBe(PHRASES[c.offre]);
        expect(c.billing).not.toMatch(/\d\s?h\b|heure/); // minutes, never hours
      }
    }
    expect(PHRASES).toEqual({
      essentiel: "Pour apprendre de temps en temps",
      plus: "Pour progresser chaque semaine",
      intensif: "Pour travailler tous les jours",
    });
    expect(INCLUDED).toEqual(["Tous les modes", "Tous les tuteurs", "Tous les sujets"]);
    expect(DEFAULT_GRID.offres.some((o) => (o.id as string) === "etudiant")).toBe(false);
    expect(MONTH_MINUTES).toBe(offer("plus_mensuel").minutes);
    expect(minutesRangeOf(DEFAULT_GRID)).toEqual([offer("essentiel_mensuel").minutes, offer("intensif_mensuel").minutes]);
    expect(DEFAULT_GRID.gratuit).toEqual({ offertes: 30, semaine: 10 }); // TEMPS_*_MIN of the API
  });

  it("says how each period is billed", () => {
    const [monthly, quarterly, yearly] = PERIODES.map((p) => cardsOf(DEFAULT_GRID, p.id)[1]);
    expect(monthly.billing).toBe("Facturé chaque mois · sans engagement");
    expect(quarterly.billing).toBe(`Facturé ${euros(offer("plus_trimestriel").facture_cents)} tous les 3 mois`);
    expect(yearly.billing).toBe(`Facturé ${euros(offer("plus_annuel").facture_cents)} par an`);
    expect(offer("plus_annuel").facture_cents).toBe(offer("plus_annuel").cents * 12);
  });

  it("keeps the Pass révision apart", () => {
    expect(passOf(DEFAULT_GRID)).toEqual({ id: "pass", name: "Pass révision", cents: offer("pass").cents, minutes: offer("pass").minutes, jours: offer("pass").jours });
  });

  it("compares with a private teacher, Major from Plus monthly", () => {
    const plus = offer("plus_mensuel");
    const perHour = plus.cents / 100 / (plus.minutes / 60);
    expect(hourPrice(plus)).toBeCloseTo(perHour, 3);
    expect(COMPARISON).toEqual({ teacher: 30, major: (Math.round(perHour * 10) / 10).toFixed(1).replace(".", ",").replace(",0", "") });
  });

  it("follows the API's grid, and keeps the default copy when it is broken", async () => {
    const changed = structuredClone(DEFAULT_GRID);
    changed.offres.find((o) => o.id === "plus_mensuel")!.cents = 1499;
    const read = readGrid(changed);
    expect(cardsOf(read, "mensuel")[1].cents).toBe(1499);
    expect(readGrid({ offres: [] })).toBe(DEFAULT_GRID);
    expect(readGrid({ offres: DEFAULT_GRID.offres.filter((o) => o.id !== "intensif_annuel") })).toBe(DEFAULT_GRID);
    expect(readGrid(null)).toBe(DEFAULT_GRID);
    const ok = (async () => new Response(JSON.stringify(changed))) as unknown as typeof fetch;
    expect((await fetchGrid(ok)).offres.find((o) => o.id === "plus_mensuel")!.cents).toBe(1499);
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

  it("shows « 12 min de tableau cette semaine » and the button to a free student", () => {
    expect(timeLeft("gratuit")).toMatchObject({ label: "12 min de tableau cette semaine", upgrade: true });
  });

  it("shows only the minutes left to a subscriber", () => {
    const t = timeLeft("abonne");
    expect(t.upgrade).toBe(false);
    expect(t.label).toMatch(/^\d+ min de tableau$/);
  });
});
