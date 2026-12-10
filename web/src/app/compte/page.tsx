// B0e: « Réglages du compte » (from the « Compte » button): who is signed in, the offer, export,
// sign out, erase (components/compte/AccountSection.tsx; B0g: no more in the lesson settings).
import type { Metadata } from "next";
import Link from "next/link";

import { NOINDEX } from "@/lib/seo/site";

import { AccountSection } from "@/components/compte/AccountSection";
import { LegalFooter } from "@/components/legal/LegalFooter";

import "@/lib/board/fonts.css";
import "../home.css";
import "../connexion/connexion.css";

export const metadata: Metadata = { title: "Mon compte · Griboard", robots: NOINDEX };

export default function AccountPage() {
  return (
    <div className="home-page connexion-page">
      <header className="home-header">
        <Link className="home-logo" href="/" aria-label="Griboard, retour à l'accueil">
          Griboard
          <svg width="150" height="10" viewBox="0 0 150 10" aria-hidden="true">
            <path d="M2 6 Q70 1 148 5" stroke="#0E8C96" strokeWidth="4" fill="none" strokeLinecap="round" />
          </svg>
        </Link>
      </header>
      <main className="connexion-main">
        <section className="connexion-card" data-testid="account-page" style={{ textAlign: "left" }}>
          <h1>Mon compte</h1>
          <AccountSection />
        </section>
      </main>
      <LegalFooter />
    </div>
  );
}
