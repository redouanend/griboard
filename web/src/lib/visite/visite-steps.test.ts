// SG2: the guided tour by Gribou: one offer per student, started again from the menu « ⋯ »,
// an absent element skipped.
import { describe, expect, it } from "vitest";

import {
  bubbleSpot, keepVisite, LAST, mayPropose, nextPresent, onOpen, onRunning, onStart, openFor, phraseUrl, PROPOSAL, readMs, readTexts, readVisite,
  startVisite, stepsOf, STEPS, tellRunning, VISITE_KEY,
} from "./visite-steps";

function memory() {
  const data = new Map<string, string>();
  return { data, getItem: (k: string) => data.get(k) ?? null, setItem: (k: string, v: string) => void data.set(k, v) };
}
const TEXTS = { [PROPOSAL]: "Bravo pour ton premier tableau ! Je te montre deux ou trois astuces ?", question: "Ici, tu poses ta question.", [LAST]: "Voilà !" };

describe("the offer at the end of the first board", () => {
  it("comes once per student, whatever the answer", () => {
    const store = memory();
    expect(mayPropose(store, TEXTS)).toBe(true);
    keepVisite(store, { proposee: true }); // shown on the end card
    expect(mayPropose(store, TEXTS)).toBe(false); // second board: no offer
    expect(JSON.parse(store.data.get(VISITE_KEY)!)).toEqual({ proposee: true, faite: false }); // one key, ready for the account
    keepVisite(store, { faite: true });
    expect(readVisite(store)).toEqual({ proposee: true, faite: true });
  });
  it("needs the texts of the tour, and survives a broken storage", () => {
    expect(mayPropose(memory(), null)).toBe(false);
    expect(mayPropose(memory(), { question: "x" })).toBe(false); // no offer phrase
    const broken = { getItem: () => "{oops", setItem: () => { throw new Error("QuotaExceededError"); } };
    expect(readVisite(broken)).toEqual({ proposee: false, faite: false });
    expect(() => keepVisite(broken, { proposee: true })).not.toThrow();
  });
  it("reads the texts from the API with care", () => {
    expect(readTexts({ etapes: { question: " Ici. ", main: 3, menu: "" } })).toEqual({ question: "Ici." });
    expect(readTexts({ etapes: {} })).toBeNull();
    expect(readTexts(null)).toBeNull();
  });
});

describe("started again from the menu « ⋯ »", () => {
  it("the menu starts the tour even once the offer was made", () => {
    const bus = new EventTarget();
    const store = memory();
    keepVisite(store, { proposee: true, faite: true });
    let started = 0;
    const off = onStart(() => started++, bus);
    startVisite(bus); // « Visite guidée » in the menu
    expect(started).toBe(1);
    off();
    startVisite(bus);
    expect(started).toBe(1);
  });
  it("a closed menu is opened while it is shown, then closed; the lesson hears that the tour runs", () => {
    const bus = new EventTarget();
    const seen: string[] = [];
    onOpen((what, open) => seen.push(`${what}:${open}`), bus);
    onRunning((running) => seen.push(`running:${running}`), bus);
    tellRunning(true, bus);
    openFor("menu", true, bus);
    openFor("menu", false, bus);
    tellRunning(false, bus);
    expect(seen).toEqual(["running:true", "menu:true", "menu:false", "running:false"]);
  });
});

describe("the steps", () => {
  it("the lesson, then the home page; every element by its attribute", () => {
    expect(stepsOf("lecon").map((s) => s.id)).toEqual(["question", "main", "detail", "focus", "menu"]);
    expect(stepsOf("accueil").map((s) => s.id)).toEqual(["modes", "fichier", "lien", "tableaux", "major"]);
    expect(STEPS.filter((s) => s.opens).map((s) => `${s.id}:${s.opens}`)).toEqual(["detail:bloc", "menu:menu"]);
    expect(phraseUrl("focus")).toBe("/api/voix/gribou/dire/visite.focus");
  });
  it("an absent element is skipped (narrow screen, menu, nothing drawn)", () => {
    const steps = stepsOf("lecon");
    const absent = new Set(["main", "detail"]);
    const present = (s: { id: string }) => !absent.has(s.id);
    expect(nextPresent(steps, 0, present)).toBe(0);
    expect(nextPresent(steps, 1, present)).toBe(3); // « main » and « detail » skipped: Focus
    expect(nextPresent(steps, 5, present)).toBe(-1); // the end of the page
    expect(nextPresent(steps, 0, () => false)).toBe(-1);
  });
  it("a phrase not heard stays long enough to be read", () => {
    expect(readMs("Focus cache tout le reste : juste toi et le tableau.")).toBeGreaterThan(3500);
  });
});

describe("the bubble", () => {
  const area = { x: 0, y: 0, w: 1280, h: 720 };
  const hits = (a: { x: number; y: number; w: number; h: number }, b: typeof a) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
  it("goes above Gribou, never over the element shown", () => {
    const target = { x: 400, y: 300, w: 400, h: 50 };
    const g = { x: 810, y: 293, w: 64, h: 64 };
    const b = bubbleSpot(g, target, area, 290, 110);
    expect(b.y + 110).toBeLessThanOrEqual(g.y);
    expect(hits({ ...b, w: 290, h: 110 }, target)).toBe(false);
  });
  it("by an open menu at the top right: beside Gribou, away from the menu", () => {
    const menu = { x: 1030, y: 60, w: 230, h: 420 };
    const g = { x: 956, y: 239, w: 64, h: 64 };
    const b = bubbleSpot(g, menu, area, 290, 110);
    expect(hits({ ...b, w: 290, h: 110 }, menu)).toBe(false);
    expect(b.x + 290).toBeLessThanOrEqual(menu.x);
  });
});
