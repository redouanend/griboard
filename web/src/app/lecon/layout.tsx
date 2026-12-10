// SEO1: a lesson is never indexed (the examples, a lesson written live, a lesson read again);
// its tab says the title of its board (lib/seo/useTabTitle.ts).
import type { Metadata } from "next";

import { NOINDEX } from "@/lib/seo/site";

export const metadata: Metadata = { robots: NOINDEX };

export default function LessonLayout({ children }: LayoutProps<"/lecon">) {
  return children;
}
