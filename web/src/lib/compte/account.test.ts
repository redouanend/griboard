// B0a: the account of the student, on the page side (no network: fetch is simulated).
import { describe, expect, it } from "vitest";

import {
  addAnonTime, ageProblem, anonTime, csrfFrom, FREE_LESSON_MS, googleHref, hereWithout, mustAsk, NOBODY, readMe, returnMessage, writeInit,
} from "./account";

const memory = () => {
  const m = new Map<string, string>();
  return { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => void m.set(k, v), removeItem: (k: string) => void m.delete(k) };
};

describe("the account", () => {
  it("reads the CSRF cookie among the others", () => {
    expect(csrfFrom("a=1; gb_csrf=abc%2Bd; b=2")).toBe("abc+d");
    expect(csrfFrom("a=1")).toBe("");
  });

  it("sends the CSRF token and JSON on a write", () => {
    const init = writeInit("POST", { x: 1 });
    expect(init.method).toBe("POST");
    expect(init.credentials).toBe("same-origin");
    expect((init.headers as Record<string, string>)["Content-Type"]).toBe("application/json");
    expect(init.body).toBe('{"x":1}');
  });

  it("reads who is there, and nobody on anything odd", () => {
    expect(readMe({ comptes: true, connecte: true, eleve: { id: "s1", email: "e@x.fr", nom: null, age: 17 }, essai_disponible: true }))
      .toEqual({ comptes: true, connecte: true, eleve: { id: "s1", email: "e@x.fr", nom: null, age: 17 }, essai_disponible: true });
    expect(readMe({ comptes: true, connecte: true, eleve: null })).toEqual({ comptes: true, connecte: false, eleve: null });
    expect(readMe(null)).toEqual(NOBODY);
  });

  it("asks an age of 15 and more", () => {
    expect(ageProblem("")).toBe("Indique ton âge.");
    expect(ageProblem("14")).toContain("15 ans et plus");
    expect(ageProblem("15")).toBe("");
    expect(ageProblem("16.5")).toBe("Indique ton âge.");
    expect(ageProblem("300")).toContain("pas valide");
  });

  it("goes to Google through the API and comes back here", () => {
    expect(googleHref(17, "/lecon/nouvelle?enonce=x")).toBe("/api/auth/google?age=17&next=%2Flecon%2Fnouvelle%3Fenonce%3Dx");
    expect(hereWithout({ pathname: "/lecon/nouvelle", search: "?enonce=x&compte=age" })).toBe("/lecon/nouvelle?enonce=x");
    expect(hereWithout({ pathname: "/tableaux", search: "?compte=ok" })).toBe("/tableaux");
  });

  it("says the return of a sign-in", () => {
    expect(returnMessage("ok")).toBe("");
    expect(returnMessage(null)).toBe("");
    expect(returnMessage("annule")).toBe("Connexion annulée.");
    expect(returnMessage("age")).toContain("15 ans");
    expect(returnMessage("google")).toContain("n'a pas abouti");
  });

  it("asks the account past 10 minutes of lesson without one", () => {
    const store = memory();
    expect(anonTime(store)).toBe(0);
    addAnonTime(store, FREE_LESSON_MS - 1000);
    const anon = { comptes: true, connecte: false, eleve: null };
    expect(mustAsk(anon, anonTime(store))).toBe(false);
    expect(mustAsk(anon, addAnonTime(store, 1000))).toBe(true);
    expect(mustAsk({ ...anon, connecte: true, eleve: { id: "s", email: "e", nom: null, age: 16 } }, FREE_LESSON_MS * 2)).toBe(false);
    expect(mustAsk(NOBODY, FREE_LESSON_MS * 2)).toBe(false); // no accounts on this API
    expect(addAnonTime(store, -5)).toBe(FREE_LESSON_MS);
  });
});
