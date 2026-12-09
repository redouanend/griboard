// B0a: the account of the student, on the page side (no network: fetch is simulated).
import { describe, expect, it } from "vitest";

import {
  csrfFrom, googleHref, hereWithout, NOBODY, readMe, returnMessage, writeInit,
} from "./account";
import { keepRequest, PENDING_KEY, PENDING_MAX_MS, takeRequest } from "./pending";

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

  it("B0g: no age any more, the first name still to ask is read", () => {
    const eleve = { id: "s2", email: "e@x.fr", nom: "Léa", age: null, prenom_a_demander: true };
    expect(readMe({ comptes: true, connecte: true, eleve }).eleve).toEqual(eleve);
    expect(readMe({ comptes: true, connecte: true, eleve: { ...eleve, prenom_a_demander: false } }).eleve).toEqual({ id: "s2", email: "e@x.fr", nom: "Léa", age: null });
  });

  it("goes to Google through the API and comes back here", () => {
    expect(googleHref("/lecon/nouvelle?enonce=x")).toBe("/api/auth/google?next=%2Flecon%2Fnouvelle%3Fenonce%3Dx&cgu=1");
    expect(hereWithout({ pathname: "/lecon/nouvelle", search: "?enonce=x&compte=age" })).toBe("/lecon/nouvelle?enonce=x");
    expect(hereWithout({ pathname: "/tableaux", search: "?compte=ok" })).toBe("/tableaux");
  });

  it("says the return of a sign-in", () => {
    expect(returnMessage("ok")).toBe("");
    expect(returnMessage(null)).toBe("");
    expect(returnMessage("annule")).toBe("Connexion annulée.");
    expect(returnMessage("age")).toContain("15 ans");
    expect(returnMessage("google")).toContain("n'a pas abouti");
    expect(returnMessage("cgu")).toContain("conditions d'utilisation");
  });

  it("keeps the request typed during the sign-in, once, one hour at most (B0e)", () => {
    const store = memory();
    keepRequest(store, { text: "Isole x dans 4x+3", mode: "exercise", link: "", pages: "", file: false }, 1000);
    expect(store.getItem(PENDING_KEY)).toContain("4x+3");
    expect(takeRequest(store, 2000)).toEqual({ text: "Isole x dans 4x+3", mode: "exercise", link: "", pages: "", file: false, at: 1000 });
    expect(takeRequest(store, 2000)).toBeNull(); // forgotten once taken
    keepRequest(store, { text: "x", mode: null, link: "", pages: "", file: true }, 0);
    expect(takeRequest(store, PENDING_MAX_MS + 1)).toBeNull(); // too old
    store.setItem(PENDING_KEY, "{pas du json");
    expect(takeRequest(store)).toBeNull();
    store.setItem(PENDING_KEY, JSON.stringify({ text: 3, mode: "autre", at: 5 }));
    expect(takeRequest(store, 10)).toEqual({ text: "", mode: null, link: "", pages: "", file: false, at: 5 });
  });
});
