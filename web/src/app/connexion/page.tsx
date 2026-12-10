// B0a: the page of the magic link. Opening it signs nobody in (mail scanners open links):
// the student presses « Me connecter », which uses the link once.
// B0b: a real layout: the logo at the top, the card centred on the paper of the site.
import type { Metadata } from "next";
import Link from "next/link";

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
        <Link className="home-logo" href="/" aria-label="Griboard, retour à l'accueil">
          Griboard
          <svg width="150" height="10" viewBox="0 0 150 10" aria-hidden="true">
            <path d="M2 6 Q70 1 148 5" stroke="#0E8C96" strokeWidth="4" fill="none" strokeLinecap="round" />
          </svg>
        </Link>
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
