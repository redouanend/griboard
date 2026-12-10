import { describe, expect, it } from "vitest";

import { eur, fetchBoard, searchRows, sortRows, type StudentRow } from "./admin";

const row = (email: string, extra: Partial<StudentRow> = {}): StudentRow => ({
  id: email,
  email,
  prenom: "",
  inscrit: "2026-12-01T10:00:00+00:00",
  visite: null,
  offre: "gratuit",
  offre_nom: "Gratuit",
  fin: null,
  resiliation: false,
  lecons: 0,
  minutes_mois: 0,
  minutes_total: 0,
  minutes_restantes: 0,
  cout_usd: { jour: 0, mois: 0, total: 0 },
  ca_eur: 0,
  marge_eur: 0,
  ...extra,
});

const rows = [
  row("lea@exemple.fr", { prenom: "Léa", offre_nom: "Mensuel", marge_eur: 5.2, cout_usd: { jour: 0, mois: 0.1, total: 0.4 } }),
  row("bob@exemple.fr", { prenom: "Bob", marge_eur: -0.3, cout_usd: { jour: 0, mois: 0, total: 0.1 }, inscrit: "2026-12-05T10:00:00+00:00" }),
  row("zoe@exemple.fr", { offre_nom: "Annuel", resiliation: true, marge_eur: 1, cout_usd: { jour: 0, mois: 0, total: 2 } }),
];

describe("B0h: the students' table of /admin", () => {
  it("sorts on a number, a text or a date, both ways", () => {
    expect(sortRows(rows, "marge_eur", false).map((r) => r.email)).toEqual(["lea@exemple.fr", "zoe@exemple.fr", "bob@exemple.fr"]);
    expect(sortRows(rows, "cout", true).map((r) => r.email)).toEqual(["bob@exemple.fr", "lea@exemple.fr", "zoe@exemple.fr"]);
    expect(sortRows(rows, "email", true)[0].email).toBe("bob@exemple.fr");
    expect(sortRows(rows, "inscrit", false)[0].email).toBe("bob@exemple.fr");
    expect(rows[0].email).toBe("lea@exemple.fr"); // a copy, never the list itself
  });

  it("searches the e-mail, the first name and the offer, accents and case ignored", () => {
    expect(searchRows(rows, "lea").map((r) => r.email)).toEqual(["lea@exemple.fr"]);
    expect(searchRows(rows, "LÉA mensuel")).toHaveLength(1);
    expect(searchRows(rows, "annuel resiliation").map((r) => r.email)).toEqual(["zoe@exemple.fr"]);
    expect(searchRows(rows, "  ")).toHaveLength(3);
    expect(searchRows(rows, "personne")).toHaveLength(0);
  });

  it("reads the answer, or says the page is reserved", async () => {
    const refused = (async () => new Response("{}", { status: 403 })) as unknown as typeof fetch;
    expect(await fetchBoard(refused)).toEqual({ ok: false, message: "Page réservée." });
    const down = (async () => { throw new Error("x"); }) as unknown as typeof fetch;
    expect(await fetchBoard(down)).toEqual({ ok: false, message: "L'API ne répond pas." });
    expect(eur(12.5)).toBe("12,50 €");
  });
});
