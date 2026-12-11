// R19: the direct orders (the same table of cases as pytest), their history, the bar.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

import { NO_EDITS, NO_HISTORY, run, withUi } from "./actions";
import { CONFIRM, CONFIRM_TEXT, cleanOrder, heardFor, matchOrder, needsApi, schemaId, type OrderName } from "./orders";
import { SITUATIONS } from "./tutors";

interface Case {
  texte: string;
  ordre: OrderName | null;
  etape?: number;
  valeur?: "oui" | "non";
  cible?: string; // R25
}
const cases: Case[] = JSON.parse(readFileSync(join(__dirname, "../../../../api/tests/fixtures/ordres.json"), "utf8")).cas;

describe("R19: the table of cases (shared with pytest)", () => {
  it("has at least 60 cases, not-orders included", () => {
    expect(cases.length).toBeGreaterThanOrEqual(60);
    expect(cases.filter((c) => c.ordre === null).length).toBeGreaterThanOrEqual(15);
  });
  it.each(cases.map((c) => [c.texte, c] as const))("%s", (_, c) => {
    const got = matchOrder(c.texte);
    if (c.ordre === null) return expect(got).toBeNull();
    expect(got).toEqual({ ordre: c.ordre, ...(c.etape !== undefined ? { etape: c.etape } : {}), ...(c.valeur ? { valeur: c.valeur } : {}), ...(c.cible ? { cible: c.cible } : {}) });
  });
});

describe("R19: cleaning and confirmations", () => {
  it("cleans like the API", () => {
    expect(cleanOrder("Euh… Efface-moi le TABLEAU, s'il te plaît !")).toBe("efface moi le tableau");
    expect(cleanOrder("Vas-y, stp")).toBe("");
  });
  it("each order is confirmed by a phrase of the tutors, and written", () => {
    for (const [name, s] of Object.entries(CONFIRM)) {
      expect(SITUATIONS).toContain(s);
      expect(CONFIRM_TEXT[name as OrderName]).toBeTruthy();
    }
  });
  it("only moves in the plan wait for the API", () => {
    expect(needsApi({ ordre: "etape", etape: 2 })).toBe(true);
    expect(needsApi({ ordre: "effacer_tableau" })).toBe(false);
  });
  it("the sentence leaves the bar 1.5 s after an action, stays 6 s otherwise", () => {
    expect(heardFor(true)).toBe(1500);
    expect(heardFor(false)).toBe(6000);
  });
});

describe("R19: « efface le schéma » and « remets » on a setting", () => {
  const el = (id: string, type: string, extra: Record<string, unknown> = {}) => ({ id, draw: 1, erase: 0, el: { type, ...extra } });
  it("the last figure shown, else the last drawing outside a figure", () => {
    expect(schemaId([el("f1", "figure"), el("t1", "text"), el("f2", "figure")], [])).toBe("f2");
    expect(schemaId([el("f1", "figure"), el("f2", "figure")], ["f2"])).toBe("f1");
    expect(schemaId([el("a", "arrow"), el("c", "circle", { in: "f9" }), el("t", "text")], [])).toBe("a");
    expect(schemaId([el("t", "text")], [])).toBeNull();
  });
  it("a speed changed by an order is put back by « remets », then again by « rétablis »", () => {
    const h = withUi(NO_HISTORY, NO_EDITS, { name: "vitesse", before: 1, after: 0.75 });
    const undo = run(NO_EDITS, h, [{ nom: "annuler" }], []);
    expect(undo.ui).toEqual([{ name: "vitesse", value: 1 }]);
    expect(undo.failed).toBe("");
    const redo = run(NO_EDITS, undo.history, [{ nom: "retablir" }], []);
    expect(redo.ui).toEqual([{ name: "vitesse", value: 0.75 }]);
    expect(withUi(NO_HISTORY, NO_EDITS, { name: "sous_titres", before: true, after: true })).toBe(NO_HISTORY);
  });
});
