// SEO1: the development pages are never indexed (and robots.txt keeps the robots out).
import type { Metadata } from "next";

import { NOINDEX } from "@/lib/seo/site";

export const metadata: Metadata = { robots: NOINDEX };

export default function DevLayout({ children }: LayoutProps<"/dev">) {
  return children;
}
