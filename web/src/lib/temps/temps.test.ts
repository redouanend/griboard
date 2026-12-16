import { describe, expect, it, vi } from "vitest";

import { lateCheck, LessonClock, lessonsLine, pillLabel, readBalance, refusalOf, reportTime } from "./temps";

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
    expect(pillLabel(b)).toBe("17 min de tableau cette semaine");
    expect(lessonsLine(b)).toBe("environ 2 tableaux");
    expect(lessonsLine({ minutes: 0, lecons: 0 })).toBe("plus de minutes de tableau");
    expect(pillLabel({ ...b, abonne: true })).toBe("17 min de tableau");
  });

  it("maps a refused start", () => {
    expect(refusalOf("garde-solde")).toBe("solde");
    expect(refusalOf("garde-repos")).toBe("repos");
    expect(refusalOf("garde-base")).toBe("base"); // B0f: the database out of reach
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

describe("B0e: without an account, the check after a slow start", () => {
  it("says the minutes a new account gets", () => {
    const b = readBalance({ comptes: true, connecte: false, offre: "sans_compte", minutes: 0, periode: "sans_compte", offertes: 30 });
    expect(b.offertes).toBe(30);
    expect(pillLabel(b)).toBe("30 min de tableau offertes");
  });

  it("asks until the check is done, and stops on a refusal", async () => {
    const answers = [{ pret: false, arret: null }, { pret: true, arret: { code: "solde", detail: "x" } }];
    const fetcher = vi.fn(async () => new Response(JSON.stringify(answers.shift()))) as unknown as typeof fetch;
    const sleep = vi.fn(async () => {});
    expect(await lateCheck("t1", fetcher, sleep)).toBe("solde");
    expect(sleep).toHaveBeenCalledTimes(1);
    const ok = vi.fn(async () => new Response(JSON.stringify({ pret: true, arret: null }))) as unknown as typeof fetch;
    expect(await lateCheck("t1", ok, sleep)).toBeNull();
    const never = vi.fn(async () => new Response(JSON.stringify({ pret: false }))) as unknown as typeof fetch;
    expect(await lateCheck("t1", never, sleep, 3)).toBeNull();
  });
});

describe("B0g: waiting on a step", () => {
  it("marks the piece after an action of the student", () => {
    const c = new LessonClock();
    c.tick(0, "attente", 1);
    c.tick(60_000, "attente", 1);
    c.act();
    c.tick(90_000, "attente", 1);
    c.tick(120_000, "attente", 1);
    expect(c.take()).toEqual([
      { ms: 60_000, vitesse: 1, etat: "attente" },
      { ms: 60_000, vitesse: 1, etat: "attente", action: true },
    ]);
  });
});

describe("A1: an admin's minutes are not limited", () => {
  const raw = { comptes: true, connecte: true, offre: "gratuit", abonne: false, minutes: 0, lecons: 0, periode: "semaine", bonus: null, repos: false };
  it("reads `admin` and says « ∞ admin » instead of a balance", () => {
    const b = readBalance({ ...raw, admin: true });
    expect(b.admin).toBe(true);
    expect(pillLabel(b)).toBe("∞ admin");
    expect(lessonsLine(b)).toBe("minutes illimitées (compte admin)");
  });
  it("a student without `admin` keeps the balance", () => {
    const b = readBalance(raw);
    expect(b.admin).toBeUndefined();
    expect(pillLabel(b)).toBe("0 min de tableau cette semaine");
    expect(readBalance({ ...raw, admin: "oui" }).admin).toBeUndefined();
  });
});
