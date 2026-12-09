// S14: the home page: « Qu'est-ce que tu veux apprendre ? » written with the felt pen, one
// field with the three modes in bubbles, example lessons as a watermark at the top. S14d: the
// time pill and « Passer à Major » at the top right, Gribou at the bottom left (the choice of
// the tutor is on the board, once the lesson is asked). S14e: the shelf « Mes tableaux » on the left.
import { HandTitle } from "@/components/home/HandTitle";
import { HomeForm } from "@/components/home/HomeForm";
import { Watermark } from "@/components/home/Watermark";
import { TimePill } from "@/components/offers/TimePill";
import { Shelf } from "@/components/tableaux/Shelf";
import { Visite } from "@/lib/visite/Visite";

import "@/lib/board/fonts.css";
import "./home.css";

export default function Home() {
  return (
    <div className="home-page">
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
          {/* the account comes with the accounts */}
          <button type="button" className="home-account" data-slot="compte" aria-label="Mon compte (bientôt)" title="Bientôt" disabled>
            <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
              <circle cx="12" cy="8.5" r="3.8" />
              <path d="M4.5 20 C5.5 15.5 9 14.2 12 14.2 C15 14.2 18.5 15.5 19.5 20" />
            </svg>
          </button>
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
    </div>
  );
}
