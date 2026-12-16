// A2: the one-click unsubscribe of the reminders (the link in their footer): /rappels?jeton=…
// No sign-in: the signed token says the account. « Annuler » takes the reminders back.
import type { Metadata } from "next";
import { Suspense } from "react";

import { RemindersPage } from "@/components/compte/RemindersPage";
import { LegalFooter } from "@/components/legal/LegalFooter";
import { HeaderStart } from "@/components/nav/BackLink";
import { NOINDEX } from "@/lib/seo/site";

import "@/lib/board/fonts.css";
import "../home.css";

export const metadata: Metadata = { title: "Rappels par e-mail · Griboard", robots: NOINDEX };

export default function RemindersRoute() {
  return (
    <div className="home-page account-page">
      <header className="home-header">
        <HeaderStart />
      </header>
      <main className="cp-main">
        <Suspense fallback={<p className="cp-loading" aria-busy="true" />}>
          <RemindersPage />
        </Suspense>
      </main>
      <LegalFooter />
    </div>
  );
}
