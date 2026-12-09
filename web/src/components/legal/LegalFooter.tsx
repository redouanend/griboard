// B0e: the links to the legal pages (foot of the home page, of the legal pages, of « Mes tableaux »).
import Link from "next/link";

import { LEGAL_LINKS } from "@/lib/legal/texts";

import "./legal.css";

export function LegalFooter() {
  return (
    <footer className="legal-footer" data-testid="legal-footer">
      {LEGAL_LINKS.map((l) => (
        <Link key={l.doc} href={`/${l.doc}`} data-legal={l.doc}>{l.label}</Link>
      ))}
    </footer>
  );
}
