// SEO1: robots.txt, sitemap.xml and the web manifest (app/robots.ts, app/sitemap.ts,
// app/manifest.ts only call these, so that the tests read them).
import type { MetadataRoute } from "next";

import { BACKGROUND_COLOR, DISALLOWED, PUBLIC_PAGES, SITE_DESCRIPTION, SITE_NAME, SITE_URL, THEME_COLOR } from "./site";

export function robotsOf(): MetadataRoute.Robots {
  return {
    // B2: the preview of a shared replay is read by the social networks (under /api/)
    rules: { userAgent: "*", allow: ["/", "/api/replay/"], disallow: [...DISALLOWED] },
    sitemap: `${SITE_URL}/sitemap.xml`,
    host: SITE_URL,
  };
}

export function sitemapOf(): MetadataRoute.Sitemap {
  return PUBLIC_PAGES.map((p) => ({
    url: `${SITE_URL}${p.path === "/" ? "/" : p.path}`,
    changeFrequency: p.changeFrequency,
    priority: p.priority,
  }));
}

export function manifestOf(): MetadataRoute.Manifest {
  return {
    name: SITE_NAME,
    short_name: SITE_NAME,
    description: SITE_DESCRIPTION,
    lang: "fr",
    start_url: "/",
    scope: "/",
    display: "standalone",
    background_color: BACKGROUND_COLOR,
    theme_color: THEME_COLOR,
    icons: [
      { src: "/icon-192.png", sizes: "192x192", type: "image/png", purpose: "any" },
      { src: "/icon-512.png", sizes: "512x512", type: "image/png", purpose: "any" },
      { src: "/icon-maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
  };
}
