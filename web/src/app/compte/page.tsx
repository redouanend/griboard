// B0e: « Réglages du compte » (from the « Compte » button): who is signed in, the offer, export,
// sign out, erase (components/compte/AccountSection.tsx; B0g: no more in the lesson settings).
import type { Metadata } from "next";

import { NOINDEX } from "@/lib/seo/site";

import { AccountSection } from "@/components/compte/AccountSection";
import { LegalFooter } from "@/components/legal/LegalFooter";
import { Logo } from "@/components/brand/Logo";

import "@/lib/board/fonts.css";
import "../home.css";
import "../connexion/connexion.css";

export const metadata: Metadata = { title: "Mon compte · Griboard", robots: NOINDEX };

export default function AccountPage() {
  return (
    <div className="home-page connexion-page">
      <header className="home-header">
        <Logo />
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
