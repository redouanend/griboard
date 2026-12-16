// B0a: the page of the magic link. Opening it signs nobody in (mail scanners open links):
// the student presses « Me connecter », which uses the link once.
// B0b: a real layout: the logo at the top, the card centred on the paper of the site.
import type { Metadata } from "next";

import { HeaderStart } from "@/components/nav/BackLink";
import { NOINDEX } from "@/lib/seo/site";

import { MagicLink } from "./MagicLink";

import "@/lib/board/fonts.css";
import "../home.css";
import "./connexion.css";

export const metadata: Metadata = { title: "Connexion · Griboard", robots: NOINDEX };

export default function ConnexionPage() {
  return (
    <div className="home-page connexion-page">
      <header className="home-header">
        <HeaderStart />
      </header>
      <main className="connexion-main">
        <section className="connexion-card" data-testid="connexion-card">
          <h1>Connexion à Griboard</h1>
          <MagicLink />
        </section>
      </main>
    </div>
  );
}
