// B0e: « Mon compte » (from the « Compte » button). P1: the mock-up of 15/12 (cards: minutes,
// offer, tutor, way of learning, boards, data) and « ← Retour » (components/compte/AccountOverview.tsx).
import type { Metadata } from "next";

import { AccountOverview } from "@/components/compte/AccountOverview";
import { LegalFooter } from "@/components/legal/LegalFooter";
import { HeaderStart } from "@/components/nav/BackLink";
import { NOINDEX } from "@/lib/seo/site";

import "@/lib/board/fonts.css";
import "../home.css";

export const metadata: Metadata = { title: "Mon compte · Griboard", robots: NOINDEX };

export default function AccountPage() {
  return (
    <div className="home-page account-page">
      <header className="home-header">
        <HeaderStart />
      </header>
      <main className="cp-main">
        <AccountOverview />
      </main>
      <LegalFooter />
    </div>
  );
}
