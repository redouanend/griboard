// SEO1: what the search engines and the shared links see: the address of the site, the
// metadata of each public page, the private pages (never indexed), the structured data
// (Organization, Product/Offer read in the grid).
import type { Metadata } from "next";

import { DEFAULT_GRID, type Grid, type GridOffer } from "@/lib/offers/offers";

/** The public address (fixed at build time; production: https://griboard.fr). */
export const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL || "https://griboard.fr").replace(/\/+$/, "");
export const SITE_NAME = "Griboard";
/** The colour of the icon and of the browser bar (the felt-pen turquoise). */
export const THEME_COLOR = "#0E8C96";
export const BACKGROUND_COLOR = "#FBFAF6";
/** The promise (docs/MARKETING.md, 1). */
export const TAGLINE = "Ton prof particulier, à tout moment.";
export const SITE_DESCRIPTION =
  "Un tuteur IA qui explique au tableau, à voix haute, étape par étape, et attend tes réponses. Pose ta question ou envoie ton exercice : tu peux le couper à tout moment.";

/** The public pages, in the sitemap (never a lesson, a board, the account nor /admin). */
export const PUBLIC_PAGES: readonly { path: string; priority: number; changeFrequency: "weekly" | "monthly" | "yearly" }[] = [
  { path: "/", priority: 1, changeFrequency: "weekly" },
  { path: "/offres", priority: 0.8, changeFrequency: "monthly" },
  { path: "/cgu", priority: 0.2, changeFrequency: "yearly" },
  { path: "/cgv", priority: 0.2, changeFrequency: "yearly" },
  { path: "/confidentialite", priority: 0.2, changeFrequency: "yearly" },
  { path: "/mentions-legales", priority: 0.2, changeFrequency: "yearly" },
];

/** Never crawled: the API (nothing to read there, and a page rendered by a robot never calls it),
 * the development pages and /admin. The lessons, boards and account stay crawlable so that
 * their `noindex` is seen (a page blocked here can still be listed from a link). */
export const DISALLOWED: readonly string[] = ["/api/", "/admin", "/dev/"];

/** The shared image (src/app/opengraph-image.png, made by scripts/images-site.mjs): given again
 * by each public page, whose own `openGraph` would otherwise replace the one of the root. */
export const SHARED_IMAGE = { url: "/opengraph-image.png", width: 1200, height: 630, alt: "Griboard : un tuteur qui explique au tableau, à voix haute" };

/** A page never indexed (lessons, boards, account, sign in, /admin, development pages). */
export const NOINDEX: Metadata["robots"] = { index: false, follow: false };

/** Title, description, canonical address and shared card of a public page. */
export function publicPage({ title, description, path }: { title: string; description: string; path: string }): Metadata {
  return {
    title,
    description,
    alternates: { canonical: path },
    openGraph: { title, description, url: path, siteName: SITE_NAME, locale: "fr_FR", type: "website", images: [SHARED_IMAGE] },
    twitter: { card: "summary_large_image", title, description, images: [SHARED_IMAGE] },
  };
}

/** « La loi d'Ohm · Griboard »: the title of a tab (the site's name alone without a title). */
export function tabTitle(title: string | null | undefined): string {
  const t = (title ?? "").replace(/\s+/g, " ").trim();
  return t ? `${t} · ${SITE_NAME}` : SITE_NAME;
}

/** Organization (the home page). */
export function organizationLd(): Record<string, unknown> {
  return {
    "@context": "https://schema.org",
    "@type": "Organization",
    name: SITE_NAME,
    url: `${SITE_URL}/`,
    logo: `${SITE_URL}/icon-512.png`,
    description: SITE_DESCRIPTION,
  };
}

const PERIOD_DURATION: Record<number, string> = { 1: "P1M", 3: "P3M", 12: "P1Y" };
const price = (cents: number) => (cents / 100).toFixed(2);

function offerName(o: GridOffer): string {
  if (!o.periode) return o.nom;
  return `${o.nom} ${o.periode}`;
}

function offerLd(o: GridOffer): Record<string, unknown> {
  const subscription = o.mois > 0;
  return {
    "@type": "Offer",
    name: offerName(o),
    description: subscription ? `${o.minutes} minutes de leçon par mois` : `${o.minutes} minutes de leçon, valable ${o.jours} jours`,
    price: price(o.facture_cents),
    priceCurrency: "EUR",
    availability: "https://schema.org/InStock",
    url: `${SITE_URL}/offres`,
    ...(subscription
      ? {
          priceSpecification: {
            "@type": "UnitPriceSpecification",
            price: price(o.facture_cents),
            priceCurrency: "EUR",
            billingDuration: PERIOD_DURATION[o.mois] ?? `P${o.mois}M`,
          },
        }
      : {}),
  };
}

/** Product with one Offer per line of the grid (the prices billed, in euros). */
export function productLd(grid: Grid = DEFAULT_GRID): Record<string, unknown> {
  const offers = grid.offres.map(offerLd);
  const prices = grid.offres.map((o) => o.facture_cents);
  return {
    "@context": "https://schema.org",
    "@type": "Product",
    name: SITE_NAME,
    description: SITE_DESCRIPTION,
    image: `${SITE_URL}/icon-512.png`,
    brand: { "@type": "Brand", name: SITE_NAME },
    offers: {
      "@type": "AggregateOffer",
      priceCurrency: "EUR",
      lowPrice: price(Math.min(...prices)),
      highPrice: price(Math.max(...prices)),
      offerCount: offers.length,
      offers,
    },
  };
}

/** JSON for a <script type="application/ld+json">: `<` escaped (never the end of the script). */
export function jsonLd(data: unknown): string {
  return JSON.stringify(data).replace(/</g, "\\u003c");
}
