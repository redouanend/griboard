import type { Metadata, Viewport } from "next";
import { Suspense } from "react";

import { PageTrail } from "@/components/nav/BackLink";
import { SITE_DESCRIPTION, SITE_NAME, SITE_URL, TAGLINE, THEME_COLOR } from "@/lib/seo/site";

import "./globals.css";

// SEO1: the address of the site (absolute links of the shared cards), the defaults of every
// page (each public page gives its title and description: lib/seo/site.ts, publicPage). The
// icons, the manifest and the shared image are files of app/ (scripts/images-site.mjs).
export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  applicationName: SITE_NAME,
  title: `${SITE_NAME} · ${TAGLINE.replace(/\.$/, "")}`,
  description: SITE_DESCRIPTION,
  openGraph: { siteName: SITE_NAME, locale: "fr_FR", type: "website" },
  twitter: { card: "summary_large_image" },
};

export const viewport: Viewport = { themeColor: THEME_COLOR };

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="fr">
      <body>
        {/* P1: the pages seen in this tab, for « ← Retour » */}
        <Suspense fallback={null}>
          <PageTrail />
        </Suspense>
        {children}
      </body>
    </html>
  );
}
