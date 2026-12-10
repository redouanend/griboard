"use client";
// B0e: a legal page (mentions légales, CGU, CGV, confidentialité): the text of lib/legal/texts.tsx
// with the facts of the API (GET /legal). In developer mode (?dev=1) a banner says the text is a
// draft to be read again (never shown to the students).
import Link from "next/link";
import { useEffect, useState } from "react";

import { fetchFacts, LEGAL_DATE, LEGAL_NUMBER, LEGAL_TITLES, legalBody, NO_FACTS, type Facts, type LegalDoc } from "@/lib/legal/texts";

import { useGrid } from "@/components/offers/useGrid";

import { LegalFooter } from "./LegalFooter";
import "./legal.css";

export function LegalPage({ doc }: { doc: LegalDoc }) {
  const [facts, setFacts] = useState<Facts>(NO_FACTS);
  const [dev, setDev] = useState(false);
  const grid = useGrid(); // B0h: the prices and minutes of the API
  useEffect(() => {
    let on = true;
    void fetchFacts().then((f) => on && setFacts(f));
    void Promise.resolve().then(() => on && setDev(new URLSearchParams(window.location.search).get("dev") === "1"));
    return () => {
      on = false;
    };
  }, []);
  return (
    <div className="home-page legal-page" data-testid="legal-page" data-doc={doc}>
      <header className="home-header">
        <Link className="home-logo" href="/" aria-label="Griboard, retour à l'accueil">
          Griboard
          <svg width="150" height="10" viewBox="0 0 150 10" aria-hidden="true">
            <path d="M2 6 Q70 1 148 5" stroke="#0E8C96" strokeWidth="4" fill="none" strokeLinecap="round" />
          </svg>
        </Link>
      </header>
      <main className="legal-main">
        {dev && <p className="legal-draft" role="note" data-testid="legal-draft">Brouillon à faire relire (juriste) : texte non définitif.</p>}
        <h1>{LEGAL_TITLES[doc]}</h1>
        <p className="legal-version" data-testid="legal-version">Version {LEGAL_NUMBER} du {LEGAL_DATE}</p>
        {legalBody(doc, facts, grid)}
      </main>
      <LegalFooter />
    </div>
  );
}
