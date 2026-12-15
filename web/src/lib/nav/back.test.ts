import { describe, expect, it } from "vitest";

import { backTarget, loadTrail, placeOf, readTrail, recordPage, TRAIL_KEY, withPage } from "./back";

function memory(): Storage {
  const data = new Map<string, string>();
  return {
    getItem: (k: string) => data.get(k) ?? null,
    setItem: (k: string, v: string) => void data.set(k, v),
    removeItem: (k: string) => void data.delete(k),
    clear: () => data.clear(),
    key: () => null,
    get length() {
      return data.size;
    },
  };
}

describe("P1 BackLink: where « Retour » goes", () => {
  it("goes to the previous page of the site, named when known", () => {
    const t = withPage(withPage(null, "/lecon/nouvelle?enonce=x"), "/compte");
    expect(backTarget(t, "/compte")).toEqual({ href: "/lecon/nouvelle?enonce=x", label: "Retour au tableau", history: true });
    expect(backTarget(withPage(withPage(null, "/tableaux"), "/offres"), "/offres").label).toBe("Retour à mes tableaux");
    expect(backTarget(withPage(withPage(null, "/"), "/cgu"), "/cgu").label).toBe("Retour à l'accueil");
  });

  it("reached directly: the home page", () => {
    expect(backTarget(null, "/compte")).toEqual({ href: "/", label: "Retour à l'accueil", history: false });
    expect(backTarget(withPage(null, "/compte"), "/compte")).toEqual({ href: "/", label: "Retour à l'accueil", history: false });
  });

  it("a trail not written yet for this page: its current page is the previous one", () => {
    expect(backTarget(withPage(null, "/tableaux"), "/compte").href).toBe("/tableaux");
  });

  it("an unknown page: « Retour »", () => {
    expect(backTarget(withPage(withPage(null, "/connexion"), "/cgv"), "/cgv").label).toBe("Retour");
    expect(placeOf("/lecon/cone/recap")).toBe("");
  });

  it("the referrer when the tab kept nothing, never another site", () => {
    expect(backTarget(null, "/cgu", "/offres").href).toBe("/offres");
    expect(backTarget(null, "/cgu", "//evil.example/x").href).toBe("/");
    expect(backTarget(null, "/cgu", "https://evil.example/").href).toBe("/");
  });

  it("a reload changes nothing; the trail is read with care", () => {
    const store = memory();
    recordPage(store, "/");
    recordPage(store, "/compte");
    recordPage(store, "/compte");
    expect(loadTrail(store)).toEqual({ prev: "/", here: "/compte" });
    store.setItem(TRAIL_KEY, "{oops");
    expect(loadTrail(store)).toBeNull();
    expect(readTrail(JSON.stringify({ prev: "//x", here: "/a" }))).toEqual({ prev: null, here: "/a" });
  });
});
