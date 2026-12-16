// P2: the prices of /offres computed from the grid, and the small window of the time pill.
import { renderToStaticMarkup } from "react-dom/server";
import { createElement } from "react";
import { describe, expect, it } from "vitest";

import { TimeWindow } from "@/components/offers/TimeWindow";
import { NO_ACCOUNTS, pillLabel, readBalance, type Balance } from "@/lib/temps/temps";

import { billedLine, columnsOf, DEFAULT_GRID, DEFAULT_PERIODE, discountOf, freeRuleOf, lessonsOf, timeLeft, type Grid } from "./offers";
import { dateLabel, dayLabel, nextMonday, pillWindowOf } from "./pillWindow";

const offer = (id: string) => DEFAULT_GRID.offres.find((o) => o.id === id)!;

describe("P2: the prices of /offres", () => {
  it("opens on the annual period, its saving read in the grid", () => {
    expect(DEFAULT_PERIODE).toBe("annuel");
    const e = (p: string) => 1 - offer(`essentiel_${p}`).cents / offer("essentiel_mensuel").cents;
    expect(discountOf(DEFAULT_GRID, "mensuel")).toBe(0);
    // the largest saving of the three offers (Essentiel: 4,99 against 6,99)
    expect(discountOf(DEFAULT_GRID, "annuel")).toBe(Math.round(e("annuel") * 100));
    expect(discountOf(DEFAULT_GRID, "annuel")).toBe(29);
    expect(discountOf(DEFAULT_GRID, "trimestriel")).toBe(14);
  });

  it("follows another grid (never written by hand)", () => {
    const grid: Grid = { ...DEFAULT_GRID, offres: DEFAULT_GRID.offres.map((o) => (o.id === "plus_annuel" ? { ...o, cents: 650 } : o)) };
    expect(discountOf(grid, "annuel")).toBe(50); // 6,50 against 12,99
  });

  it("three columns: price per month, what is billed, minutes and lessons", () => {
    const cols = columnsOf(DEFAULT_GRID, "annuel");
    expect(cols.map((c) => c.name)).toEqual(["Essentiel", "Plus", "Intensif"]);
    expect(cols.filter((c) => c.featured).map((c) => c.offre)).toEqual(["plus"]);
    const [ess, plus, int] = cols;
    expect(ess.billed).toBe("59,88 € facturés une fois par an");
    expect(ess.lessons).toBe(15);
    expect(plus.lessons).toBe(45);
    expect(int.lessons).toBe(100);
    expect(columnsOf(DEFAULT_GRID, "trimestriel")[0].billed).toBe("17,97 € facturés tous les 3 mois");
    expect(columnsOf(DEFAULT_GRID, "mensuel")[1].billed).toBe("Facturé chaque mois · sans engagement");
    expect(billedLine(offer("pass"))).toBe("Payé une fois · valable 7 jours");
    expect(lessonsOf(360, 0)).toBe(0);
  });

  it("the free rule of the code", () => {
    expect(freeRuleOf(DEFAULT_GRID)).toBe("Sans offre : 30 min de tableau offertes à l'inscription, puis 10 min de tableau par semaine (non cumulables).");
    expect(freeRuleOf({ ...DEFAULT_GRID, gratuit: { offertes: 20, semaine: 5 } })).toContain("20 min de tableau offertes à l'inscription, puis 5 min de tableau");
  });
});

const base = (o: Record<string, unknown>): Balance => readBalance({ comptes: true, connecte: true, offre: "gratuit", abonne: false, minutes: 10, lecons: 1, periode: "semaine", ...o });
const WED = new Date(2026, 11, 16, 12);

describe("P2: the window of the time pill", () => {
  it("reads the rule of the API", () => {
    const b = base({ semaine: 10, minutes_periode: 10, recharge: "2026-12-21", fin: null, admin: false });
    expect(b.semaine).toBe(10);
    expect(b.recharge).toBe("2026-12-21");
    expect(b.fin).toBeUndefined();
    expect(b.admin).toBeUndefined();
    expect(readBalance({ comptes: true, admin: true }).admin).toBe(true);
  });

  it("a free account: the balance, its lessons, 10 min per week and the day they come back", () => {
    const b = base({ minutes: 16, lecons: 2, semaine: 10, recharge: "2026-12-21" });
    const w = pillWindowOf({ balance: b, time: { plan: "gratuit", minutes: 16, label: "16 min de tableau cette semaine", upgrade: true }, grid: DEFAULT_GRID, today: WED });
    expect(w.balance).toBe("16 min");
    expect(w.lessons).toBe("environ 2 tableaux");
    expect(w.rules).toEqual(["10 min de tableau par semaine, non cumulables.", "Elles reviennent lundi 21 décembre."]);
  });

  it("the offered minutes first", () => {
    const b = base({ minutes: 30, lecons: 4, periode: "offertes", semaine: 10 });
    const w = pillWindowOf({ balance: b, time: { plan: "gratuit", minutes: 30, label: "", upgrade: true }, grid: DEFAULT_GRID, today: WED });
    expect(w.rules[0]).toBe("Tes 30 min de tableau offertes d'abord, puis 10 min de tableau par semaine (non cumulables).");
  });

  it("a subscriber: the minutes of the offer, when they come back, the renewal", () => {
    const b = base({ offre: "plus_annuel", abonne: true, minutes: 200, periode: "mois", minutes_periode: 360, recharge: "2027-01-31", fin: "2027-12-31" });
    const w = pillWindowOf({ balance: b, time: { plan: "abonne", minutes: 200, label: "", upgrade: false }, grid: DEFAULT_GRID, today: WED });
    expect(w.lessons).toBe("environ 25 tableaux");
    expect(w.rules).toEqual(["Plus : 360 min de tableau par mois.", "Tes minutes reviennent le 31 janvier 2027.", "Renouvellement le 31 décembre 2027."]);
  });

  it("the pass: its minutes until its end", () => {
    const b = base({ offre: "pass", abonne: true, minutes: 100, periode: "pass", minutes_periode: 280, fin: "2026-12-17" });
    const w = pillWindowOf({ balance: b, time: { plan: "abonne", minutes: 100, label: "", upgrade: false }, grid: DEFAULT_GRID, today: WED });
    expect(w.rules).toEqual(["Pass révision : 280 min de tableau jusqu'au 17 décembre 2026."]);
  });

  it("an administrator: ∞ admin", () => {
    const b = base({ admin: true });
    const time = { plan: "abonne" as const, minutes: b.minutes, label: pillLabel(b), upgrade: false, admin: true };
    const w = pillWindowOf({ balance: b, time, grid: DEFAULT_GRID, today: WED });
    expect(w.balance).toBe("∞ admin");
    expect(w.lessons).toBe("");
  });

  it("without an account, or simulated values: the rule of the grid, next Monday computed", () => {
    const anon = pillWindowOf({ balance: { ...NO_ACCOUNTS, comptes: true, offertes: 30 }, time: timeLeft("gratuit"), grid: DEFAULT_GRID, today: WED });
    expect(anon.lessons).toBe("en créant ton compte");
    expect(anon.rules[0]).toContain("30 min de tableau offertes à l'inscription, puis 10 min de tableau par semaine");
    const sim = pillWindowOf({ balance: null, time: timeLeft("gratuit"), grid: DEFAULT_GRID, today: WED });
    expect(sim.rules[1]).toBe("Elles reviennent lundi 21 décembre.");
    expect(nextMonday(new Date(2026, 11, 21, 9))).toBe("2026-12-28"); // on a Monday: the next one
    expect(nextMonday(new Date(2026, 11, 20, 23))).toBe("2026-12-21");
    expect(dayLabel("2026-12-21")).toBe("lundi 21 décembre");
    expect(dateLabel("bad")).toBe("");
  });

  it("the window: a dialog with the balance, the rules and the two buttons", () => {
    const html = renderToStaticMarkup(
      createElement(TimeWindow, { content: { balance: "16 min", lessons: "environ 2 tableaux", rules: ["a", "b"] }, onClose: () => {}, anchor: { current: null } }),
    );
    expect(html).toContain('role="dialog"');
    expect(html).toContain('id="time-window"');
    expect(html).toContain("<strong>16 min</strong>");
    expect(html).toMatch(/href="\/offres"[^>]*>Avoir plus de minutes</);
    expect(html).toMatch(/href="\/compte"[^>]*>Mon compte</);
  });
});
