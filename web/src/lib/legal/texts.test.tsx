// B0e: the legal texts: every page says what the session asked, none of the words of the
// avenant, the facts of the API or « à compléter ».
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import DEFAULT_JSON from "@/lib/offers/grille.json";
import { DEFAULT_GRID, euros } from "@/lib/offers/offers";

import { FORBIDDEN_WORDS, LEGAL_LINKS, legalBody, NO_FACTS, readFacts, type LegalDoc } from "./texts";

const text = (doc: LegalDoc, facts = NO_FACTS) => renderToStaticMarkup(<>{legalBody(doc, facts)}</>).replace(/<[^>]+>/g, " ").replace(/&#x27;|&#39;/g, "'");

describe("the legal texts (B0e)", () => {
  it("never use the words of the avenant", () => {
    for (const { doc } of LEGAL_LINKS) {
      const t = text(doc).toLowerCase();
      for (const word of FORBIDDEN_WORDS) expect(t, `${doc}: ${word}`).not.toContain(word);
    }
  });

  it("R22: §6 says « Un cours » (text and plan, 30 days after its last use, with the account)", () => {
    const cgu = text("cgu");
    expect(cgu).toContain("Quand tu choisis « Un cours »");
    expect(cgu).toContain("le plan de ce cours");
    expect(cgu).toContain("30 jours après la dernière fois que tu utilises ce cours");
    expect(cgu).toContain("quand tu effaces ton compte");
    expect(cgu).not.toContain("Mon examen");
    expect(text("confidentialite")).toContain("30 jours après ta dernière utilisation de ce cours");
  });

  it("say what the law asks", () => {
    const m = text("mentions-legales");
    expect(m).toContain("SIREN 131 805 814");
    expect(m).toContain("OVH SAS");
    expect(m).toContain("TVA non applicable, art. 293 B du CGI");
    expect(m).toContain("intelligence artificielle");
    const cgu = text("cgu");
    expect(cgu).toContain("15 ans et plus");
    expect(cgu).toContain("peuvent contenir des erreurs");
    const cgv = text("cgv");
    for (const s of ["minutes", "Résiliation", "rétractation", "14 jours", "médiateur", "293 B"]) expect(cgv).toContain(s);
    for (const o of DEFAULT_GRID.offres) expect(cgv).toContain(euros(o.cents)); // T1: the grid's prices
    const minutes = (id: string) => DEFAULT_JSON.offres.find((o) => o.id === id)!.minutes;
    for (const id of ["essentiel_mensuel", "plus_mensuel", "intensif_mensuel"]) expect(cgv).toContain(`${minutes(id)} minutes par mois`);
    expect(cgv).toContain(`${minutes("pass")} minutes pendant 7 jours`);
    for (const id of ["essentiel_trimestriel", "intensif_annuel"]) expect(cgv).toContain(euros(DEFAULT_GRID.offres.find((o) => o.id === id)!.facture_cents));
    expect(cgv).not.toMatch(/étudiant/i); // T1: the Étudiant offer is gone
    expect(text("cgu")).toContain(`puis ${DEFAULT_GRID.gratuit.semaine} minutes par semaine`);
    expect(DEFAULT_GRID.gratuit.semaine).toBe(10); // T1: 10 min per week (was 15)
    const privacy = text("confidentialite");
    for (const s of ["Anthropic", "Google", "Speechify", "Stripe", "Resend", "OVH", "Mistral AI", "États-Unis", "Exporter mes données", "gb_session", "aucun bandeau", "15 ans"]) {
      expect(privacy).toContain(s);
    }
  });

  it("show the facts of the API, or say they are to fill", () => {
    expect(text("cgv")).toContain("[nom du médiateur : à compléter]");
    const facts = readFacts({ ...NO_FACTS, mediateur_nom: "CM2C", adresse: "1 rue X, 34000 Montpellier", editeur: 42 });
    expect(facts.editeur).toBe("");
    expect(text("cgv", facts)).toContain("CM2C");
    expect(text("mentions-legales", facts)).toContain("1 rue X, 34000 Montpellier");
  });
});
