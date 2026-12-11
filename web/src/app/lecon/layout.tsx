// SEO1: a lesson is never indexed (the examples, a lesson written live, a lesson read again);
// its tab says the title of its board (lib/seo/useTabTitle.ts).
import type { Metadata } from "next";

import { TermsGate } from "@/components/compte/TermsGate";
import { NOINDEX } from "@/lib/seo/site";

export const metadata: Metadata = { robots: NOINDEX };

// D3: « Les CGU ont changé » also for a lesson opened by a direct link (the API refuses to
// start it before: the window opens, then the start is tried again)
export default function LessonLayout({ children }: LayoutProps<"/lecon">) {
  return (
    <>
      {children}
      <TermsGate />
    </>
  );
}
