// B0a: the page of the magic link. Opening it signs nobody in (mail scanners open links):
// the student presses « Me connecter », which uses the link once.
import type { Metadata } from "next";

import { MagicLink } from "./MagicLink";

import "../home.css";

export const metadata: Metadata = { title: "Connexion · Griboard", robots: { index: false } };

export default function ConnexionPage() {
  return (
    <div className="home-page">
      <main className="boards-main">
        <h1>Connexion à Griboard</h1>
        <MagicLink />
      </main>
    </div>
  );
}
