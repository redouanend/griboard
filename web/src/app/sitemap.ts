// SEO1: sitemap.xml: the public pages only (lib/seo/site.ts, PUBLIC_PAGES).
import type { MetadataRoute } from "next";

import { sitemapOf } from "@/lib/seo/routes";

export default function sitemap(): MetadataRoute.Sitemap {
  return sitemapOf();
}
