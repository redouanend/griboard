// SEO1: the web manifest (name, colours, icons made by scripts/images-site.mjs).
import type { MetadataRoute } from "next";

import { manifestOf } from "@/lib/seo/routes";

export default function manifest(): MetadataRoute.Manifest {
  return manifestOf();
}
