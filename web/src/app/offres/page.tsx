// SEO1: the public page of the offers (indexed, in the sitemap): the grid of lib/offers/grille.json
// (the copy of api/app/grille.py, checked by pytest) laid out on the server, Product/Offer read in
// the same grid. Choosing and paying stay in the window « Passer à Major ».
import type { Metadata } from "next";
import Link from "next/link";

import { AccountButton } from "@/components/compte/AccountButton";
import { LegalFooter } from "@/components/legal/LegalFooter";
import { TimePill } from "@/components/offers/TimePill";
import { DEFAULT_GRID, euros, INCLUDED, OFFRES, PERIODES, PHRASES, billingOf, minutesRangeOf, passOf } from "@/lib/offers/offers";
import { VAT_LINE } from "@/lib/paiement/paiement";
import { jsonLd, productLd, publicPage } from "@/lib/seo/site";

import { OffersChoose } from "./OffersChoose";

import "@/lib/board/fonts.css";
import "../home.css";
import "./offres.css";

const grid = DEFAULT_GRID;
const [fewest, most] = minutesRangeOf(grid);
// D2: the lowest monthly price without commitment (never the annual price brought down to a month).
const lowest = Math.min(...grid.offres.filter((o) => o.mois === 1).map((o) => o.cents));

export const metadata: Metadata = publicPage({
  title: "Offres et prix · Griboard",
  description: `Essentiel, Plus ou Intensif : de ${fewest} à ${most} minutes de leçon au tableau par mois, dès ${euros(lowest)} par mois sans engagement. ${grid.gratuit.offertes} minutes offertes pour commencer, une fois par personne.`,
  path: "/offres",
});

export default function OffersPage() {
  const pass = passOf(grid);
  return (
    <div className="home-page offres-page" data-testid="offres-page">
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: jsonLd(productLd(grid)) }} />
      <header className="home-header">
        <Link className="home-logo" href="/" aria-label="Griboard, retour à l'accueil">
          Griboard
          <svg width="150" height="10" viewBox="0 0 150 10" aria-hidden="true">
            <path d="M2 6 Q70 1 148 5" stroke="#0E8C96" strokeWidth="4" fill="none" strokeLinecap="round" />
          </svg>
        </Link>
        <div className="home-pills">
          <TimePill place="home" />
          <AccountButton />
        </div>
      </header>
      <main className="offres-main">
        <h1>Les offres</h1>
        <p className="offres-free" data-testid="offres-free">
          {grid.gratuit.offertes} minutes offertes pour commencer, une fois par personne, puis {grid.gratuit.semaine} minutes par semaine, sans payer.
        </p>
        <ul className="offres-grid">
          {OFFRES.map((offre) => {
            const lines = PERIODES.map((p) => grid.offres.find((o) => o.id === `${offre}_${p.id}`)).filter((o) => !!o);
            const first = lines[0];
            if (!first) return null;
            return (
              <li key={offre} className={first.en_avant ? "featured" : undefined} data-offre={offre}>
                <h2>{first.nom}</h2>
                <p className="offres-minutes">{first.minutes} min par mois</p>
                <p className="offres-phrase">{PHRASES[offre]}</p>
                <ul className="offres-ticks">
                  {INCLUDED.map((t) => <li key={t}>{t}</li>)}
                </ul>
                <table className="offres-prices">
                  <tbody>
                    {lines.map((o) => (
                      <tr key={o.id} data-offer={o.id}>
                        <th scope="row">{PERIODES.find((p) => p.id === o.periode)?.label}</th>
                        <td><strong>{euros(o.cents)}</strong> / mois<small>{billingOf(o)}</small></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </li>
            );
          })}
        </ul>
        <p className="offres-pass" data-testid="offres-pass">
          <strong>{pass.name}</strong> : {euros(pass.cents)}, payé une fois, {pass.minutes} minutes pendant {pass.jours} jours.
        </p>
        <OffersChoose />
        <p className="offres-vat">
          {VAT_LINE}. Voir les <Link href="/cgv">conditions générales de vente</Link>.
        </p>
      </main>
      <LegalFooter />
    </div>
  );
}
