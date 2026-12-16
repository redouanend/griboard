// P2: the one logo of the site: « Griboard » in Caveat with its turquoise stroke, the same size
// and colour on every page, never coloured or underlined as a link (its style is loaded with
// it, not by the page's stylesheet: /offres showed it in link blue).
import Link from "next/link";

import "@/lib/board/fonts.css";
import "./logo.css";

const STROKE = (
  <svg width="150" height="10" viewBox="0 0 150 10" aria-hidden="true">
    <path d="M2 6 Q70 1 148 5" stroke="#0E8C96" strokeWidth="4" fill="none" strokeLinecap="round" />
  </svg>
);

interface LogoProps {
  /** null: no link (the home page). */
  href?: string | null;
  /** A full load (the lesson being written is left for good). */
  reload?: boolean;
  className?: string;
  testId?: string;
}

export function Logo({ href = "/", reload = false, className = "", testId }: LogoProps) {
  const cls = `gb-logo home-logo ${className}`.trim();
  if (href === null) {
    return (
      <span className={cls} data-testid={testId}>
        Griboard{STROKE}
      </span>
    );
  }
  if (reload) {
    return (
      <a className={cls} href={href} data-testid={testId} aria-label="Griboard, retour à l'accueil">
        Griboard{STROKE}
      </a>
    );
  }
  return (
    <Link className={cls} href={href} data-testid={testId} aria-label="Griboard, retour à l'accueil">
      Griboard{STROKE}
    </Link>
  );
}
