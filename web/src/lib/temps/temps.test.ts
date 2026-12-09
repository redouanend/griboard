import { describe, expect, it, vi } from "vitest";

import { LessonClock, lessonsLine, pillLabel, readBalance, refusalOf, reportTime } from "./temps";

describe("B0b temps", () => {
  it("merges the pieces while the state and the speed stay the same", () => {
    const c = new LessonClock();
    c.tick(0, "actif", 1);
    c.tick(1000, "actif", 1);
    c.tick(2000, "actif", 1);
    c.tick(3000, "pause", 1);
    c.tick(5000, "actif", 2);
    expect(c.take()).toEqual([
      { ms: 2000, vitesse: 1, etat: "actif" },
      { ms: 1000, vitesse: 1, etat: "pause" },
      { ms: 2000, vitesse: 2, etat: "actif" },
    ]);
    expect(c.take()).toEqual([]);
  });

  it("reads the balance and says the rest in lessons", () => {
    expect(readBalance({ comptes: false }).comptes).toBe(false);
    const b = readBalance({ comptes: true, connecte: true, offre: "gratuit", abonne: false, minutes: 17.6, lecons: 2, periode: "semaine", bonus: null, repos: false });
    expect(pillLabel(b)).toBe("17 min cette semaine");
    expect(lessonsLine(b)).toBe("il te reste environ 2 leçons");
    expect(lessonsLine({ minutes: 0, lecons: 0 })).toBe("plus de minutes de leçon");
    expect(pillLabel({ ...b, abonne: true })).toBe("17 min restantes");
  });

  it("maps a refused start", () => {
    expect(refusalOf("garde-solde")).toBe("solde");
    expect(refusalOf("garde-repos")).toBe("repos");
    expect(refusalOf("busy")).toBeNull();
  });

  it("sends nothing when there is nothing to send", async () => {
    const f = vi.fn();
    expect(await reportTime("abc", [], f as unknown as typeof fetch)).toBeNull();
    expect(f).not.toHaveBeenCalled();
    const ok = vi.fn(async () => new Response(JSON.stringify({ comptes: true, minutes: 3, lecons: 0 }), { status: 200 }));
    const got = await reportTime("abc", [{ ms: 1000, vitesse: 1, etat: "actif" }], ok as unknown as typeof fetch);
    expect(got?.minutes).toBe(3);
    expect((ok.mock.calls[0] as unknown[])[0]).toContain("temps/lecon/abc");
  });
});
