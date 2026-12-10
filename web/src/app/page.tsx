// S14: the home page: « Qu'est-ce que tu veux apprendre ? » written with the felt pen, one
// field with the three modes in bubbles, example lessons as a watermark at the top. S14d: the
// time pill and « Passer à Major » at the top right, Gribou at the bottom left (the choice of
// the tutor is on the board, once the lesson is asked). S14e: the shelf « Mes tableaux » on the left.
import type { Metadata } from "next";

import { AccountButton } from "@/components/compte/AccountButton";
import { HandTitle } from "@/components/home/HandTitle";
import { HomeForm } from "@/components/home/HomeForm";
import { Watermark } from "@/components/home/Watermark";
import { LegalFooter } from "@/components/legal/LegalFooter";
import { TimePill } from "@/components/offers/TimePill";
import { Shelf } from "@/components/tableaux/Shelf";
import { jsonLd, organizationLd, publicPage, SITE_DESCRIPTION, SITE_NAME, TAGLINE } from "@/lib/seo/site";
import { Visite } from "@/lib/visite/Visite";

import "@/lib/board/fonts.css";
import "./home.css";

// SEO1: the title and description of the home page, and who publishes the site (Organization)
export const metadata: Metadata = publicPage({
  title: `${SITE_NAME} · ${TAGLINE.replace(/\.$/, "")}`,
  description: SITE_DESCRIPTION,
  path: "/",
});

export default function Home() {
  return (
    <div className="home-page">
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: jsonLd(organizationLd()) }} />
      <Watermark />
      <header className="home-header">
        <span className="home-logo" data-testid="home-logo">
          Griboard
          <svg width="150" height="10" viewBox="0 0 150 10" aria-hidden="true">
            <path d="M2 6 Q70 1 148 5" stroke="#0E8C96" strokeWidth="4" fill="none" strokeLinecap="round" />
          </svg>
        </span>
        <div className="home-pills">
          {/* S14d: the time left and « Passer à Major » (simulated values until the accounts) */}
          <TimePill place="home" />
          {/* B0e: the account (e-mail, settings, sign out), or the account window */}
          <AccountButton />
        </div>
      </header>
      {/* S14e: the lessons already made, kept in the browser (none: no shelf) */}
      <Shelf />
      <main className="home-main">
        <HandTitle />
        <HomeForm />
      </main>
      {/* S14d: Gribou, the mascot, at the bottom left (as on the board) */}
      {/* eslint-disable-next-line @next/next/no-img-element -- a small static drawing */}
      <img className="home-gribou" src="/gribou.svg" alt="Gribou" width={56} height={56} data-testid="home-gribou" />
      {/* SG2: the rest of Gribou's guided tour, begun at the end of a lesson */}
      <Visite page="accueil" />
      {/* B0e: mentions légales, CGU, CGV, confidentialité */}
      <LegalFooter />
    </div>
  );
}
