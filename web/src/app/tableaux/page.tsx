// S14e: « Mes tableaux » in full: the lessons of the student by date, with filters and search.
import type { Metadata } from "next";
import Link from "next/link";

import { AccountButton } from "@/components/compte/AccountButton";
import { KeepBoards } from "@/components/compte/KeepBoards";
import { LegalFooter } from "@/components/legal/LegalFooter";
import { TimePill } from "@/components/offers/TimePill";
import { BoardList } from "@/components/tableaux/BoardList";
import { NOINDEX } from "@/lib/seo/site";

import "@/lib/board/fonts.css";
import "../home.css";

export const metadata: Metadata = { title: "Mes tableaux · Griboard", robots: NOINDEX };

export default function BoardsPage() {
  return (
    <div className="home-page boards-page">
      <header className="home-header">
        <Link className="home-logo" href="/" aria-label="Griboard, retour à l'accueil">
          Griboard
          <svg width="150" height="10" viewBox="0 0 150 10" aria-hidden="true">
            <path d="M2 6 Q70 1 148 5" stroke="#0E8C96" strokeWidth="4" fill="none" strokeLinecap="round" />
          </svg>
        </Link>
        <div className="home-pills">
          <TimePill place="home" />
          {/* B0e: the account (e-mail, settings, sign out) */}
          <AccountButton />
        </div>
      </header>
      <main className="boards-main">
        <h1>Mes tableaux</h1>
        <KeepBoards />
        <BoardList />
      </main>
      <LegalFooter />
    </div>
  );
}
