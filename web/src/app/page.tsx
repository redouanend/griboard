// S14: the home page: « Qu'est-ce que tu veux apprendre ? » written with the felt pen, one
// field with the three modes in bubbles, example lessons as a watermark at the top. The choice
// of the tutor and the offers come with S14d, « Mes tableaux » with S14e.
import { HandTitle } from "@/components/home/HandTitle";
import { HomeForm } from "@/components/home/HomeForm";
import { Watermark } from "@/components/home/Watermark";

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
          {/* S14d: the time left and « Passer à Major » come here */}
          <div className="home-time" data-slot="temps" data-testid="home-time-slot" hidden />
          {/* the account comes with the accounts */}
          <button type="button" className="home-account" data-slot="compte" aria-label="Mon compte (bientôt)" title="Bientôt" disabled>
            <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
              <circle cx="12" cy="8.5" r="3.8" />
              <path d="M4.5 20 C5.5 15.5 9 14.2 12 14.2 C15 14.2 18.5 15.5 19.5 20" />
            </svg>
          </button>
        </div>
      </header>
      <main className="home-main">
        <HandTitle />
        <HomeForm />
      </main>
    </div>
  );
}
