// E1: the page « Mon examen »: /examen?id=… (a page kept in « Mes tableaux »), or
// /examen?lecture=…&demande=… / /examen?demande=… (made now, from the home page).
import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { AccountButton } from "@/components/compte/AccountButton";
import { ExamView } from "@/components/examen/ExamView";
import { LegalFooter } from "@/components/legal/LegalFooter";
import { TimePill } from "@/components/offers/TimePill";
import { NOINDEX } from "@/lib/seo/site";

import "@/lib/board/fonts.css";
import "../home.css";

export const metadata: Metadata = { title: "Mon examen · Griboard", robots: NOINDEX };

export default function ExamPageRoute() {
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
          <AccountButton />
        </div>
      </header>
      <main className="boards-main exam-main">
        <Suspense fallback={<p className="boards-note" aria-busy="true" />}>
          <ExamView />
        </Suspense>
      </main>
      <LegalFooter />
    </div>
  );
}
