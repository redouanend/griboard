// B0e: Confidentialité (text: lib/legal/texts.tsx).
import type { Metadata } from "next";

import { LegalPage } from "@/components/legal/LegalPage";
import { publicPage } from "@/lib/seo/site";

import "@/lib/board/fonts.css";
import "../home.css";

export const metadata: Metadata = publicPage({
  title: "Confidentialité · Griboard",
  description: "Comment Griboard traite tes données : ce qui est gardé, pourquoi, combien de temps, et comment les exporter ou les effacer.",
  path: "/confidentialite",
});

export default function Page() {
  return <LegalPage doc="confidentialite" />;
}
