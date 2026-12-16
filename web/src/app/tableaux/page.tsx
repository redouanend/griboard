// S14e: « Mes tableaux » in full: the lessons of the student by date, with filters and search.
import type { Metadata } from "next";

import { AccountButton } from "@/components/compte/AccountButton";
import { KeepBoards } from "@/components/compte/KeepBoards";
import { LegalFooter } from "@/components/legal/LegalFooter";
import { TimePill } from "@/components/offers/TimePill";
import { BoardList } from "@/components/tableaux/BoardList";
import { HeaderStart } from "@/components/nav/BackLink";
import { NOINDEX } from "@/lib/seo/site";

import "@/lib/board/fonts.css";
import "../home.css";

export const metadata: Metadata = { title: "Mes tableaux · Griboard", robots: NOINDEX };

export default function BoardsPage() {
  return (
    <div className="home-page boards-page">
      <header className="home-header">
        <HeaderStart />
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
