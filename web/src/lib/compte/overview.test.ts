import { describe, expect, it } from "vitest";

import { DEFAULT_GRID } from "@/lib/offers/offers";
import { NO_ACCOUNTS, type Balance } from "@/lib/temps/temps";

import { greeting, initialOf, minutesCard, nextMonday, offerCard } from "./overview";

const week: Balance = { ...NO_ACCOUNTS, comptes: true, connecte: true, offre: "gratuit", minutes: 6.4, periode: "semaine" };
const me = { comptes: true, connecte: true, eleve: { id: "a", email: "lea@exemple.fr", nom: "Léa", age: null } };

describe("P1 « Mon compte »: the cards", () => {
  it("the free week: 10 min per week, set back to 10 on Monday, never carried over", () => {
    const c = minutesCard(week, DEFAULT_GRID, undefined, false, new Date("2026-12-15T10:00:00Z"));
    expect(c.big).toBe("6 min");
    expect(c.ratio).toBeCloseTo(0.64);
    expect(c.rule).toBe("10 min de tableau par semaine, remises à 10 le lundi 21/12 (non cumulables)");
    expect(c.rule).not.toContain("+");
    expect(c.more).toBe(true);
  });

  it("next Monday is never today", () => {
    expect(nextMonday(new Date("2026-12-14T10:00:00Z")).toISOString().slice(0, 10)).toBe("2026-12-21");
    expect(nextMonday(new Date("2026-12-20T10:00:00Z")).toISOString().slice(0, 10)).toBe("2026-12-21");
  });

  it("the offered minutes, then the week", () => {
    const c = minutesCard({ ...week, minutes: 18, periode: "offertes" }, DEFAULT_GRID, undefined, false);
    expect(c.small).toBe("offertes");
    expect(c.rule).toContain("non cumulables");
  });

  it("an admin: ∞, no bar, no button", () => {
    const c = minutesCard(week, DEFAULT_GRID, undefined, true);
    expect(c).toMatchObject({ admin: true, big: "∞", small: "admin", ratio: null, more: false });
  });

  it("a subscriber: the minutes of the plan per month", () => {
    const c = minutesCard({ ...week, abonne: true, offre: "essentiel_mensuel", minutes: 60, periode: "mois" }, DEFAULT_GRID, undefined, false);
    expect(c.ratio).toBeCloseTo(0.5);
    expect(c.rule).toContain("120 min de tableau par mois");
  });

  it("the offer: free, paid, canceled (the words of B0h)", () => {
    expect(offerCard(undefined, DEFAULT_GRID, {})).toMatchObject({ badge: "Gratuite", free: true, manage: false });
    const paid = { offre: "plus_mensuel", fin: "2027-01-15T00:00:00Z", abonnement: true, gerer: true, resiliation: false };
    expect(offerCard(paid, DEFAULT_GRID, { plus_mensuel: "Plus mensuel" })).toMatchObject({ badge: "Plus mensuel", free: false, manage: true });
    expect(offerCard(paid, DEFAULT_GRID, {}).line).toContain("payée jusqu'au 15/01/2027");
    expect(offerCard({ ...paid, resiliation: true }, DEFAULT_GRID, {}).line).toContain("résiliée, prend fin le 15/01/2027");
  });

  it("the greeting and the avatar's letter", () => {
    expect(greeting(me)).toBe("Salut Léa !");
    expect(initialOf(me)).toBe("L");
    expect(initialOf({ ...me, eleve: { ...me.eleve, nom: null } })).toBe("L");
    expect(greeting({ ...me, eleve: { ...me.eleve, nom: null } })).toBe("Salut !");
  });
});
