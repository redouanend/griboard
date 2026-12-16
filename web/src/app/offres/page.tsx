// SEO1: the public page of the offers (indexed, in the sitemap): the grid of lib/offers/grille.json
// (the copy of api/app/grille.py, checked by pytest) laid out on the server, Product/Offer read in
// the same grid. P2: the columns of Redouane's mock-up (OffersBoard, the grid of the API).
import type { Metadata } from "next";

import { AccountButton } from "@/components/compte/AccountButton";
import { LegalFooter } from "@/components/legal/LegalFooter";
import { HeaderStart } from "@/components/nav/BackLink";
import { TimePill } from "@/components/offers/TimePill";
import { DEFAULT_GRID, euros, minutesRangeOf } from "@/lib/offers/offers";
import { jsonLd, productLd, publicPage } from "@/lib/seo/site";

import { OffersBoard } from "./OffersBoard";

import "@/lib/board/fonts.css";
import "../home.css";
import "./offres.css";

const grid = DEFAULT_GRID;
const [fewest, most] = minutesRangeOf(grid);
// D2: the lowest monthly price without commitment (never the annual price brought down to a month).
const lowest = Math.min(...grid.offres.filter((o) => o.mois === 1).map((o) => o.cents));

export const metadata: Metadata = publicPage({
  title: "Offres et prix · Griboard",
  description: `Essentiel, Plus ou Intensif : de ${fewest} à ${most} minutes de tableau par mois, dès ${euros(lowest)} par mois sans engagement. ${grid.gratuit.offertes} minutes de tableau offertes pour commencer, une fois par personne.`,
  path: "/offres",
});

export default function OffersPage() {
  return (
    <div className="home-page offres-page" data-testid="offres-page">
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: jsonLd(productLd(grid)) }} />
      <header className="home-header">
        <HeaderStart />
        <div className="home-pills">
          <TimePill place="home" />
          <AccountButton />
        </div>
      </header>
      <main className="offres-main">
        <OffersBoard />
      </main>
      <LegalFooter />
    </div>
  );
}
