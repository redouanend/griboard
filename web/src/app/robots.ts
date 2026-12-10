// SEO1: robots.txt (lib/seo/routes.ts).
import type { MetadataRoute } from "next";

import { robotsOf } from "@/lib/seo/routes";

export default function robots(): MetadataRoute.Robots {
  return robotsOf();
}
