// B0e: Mentions légales (text: lib/legal/texts.tsx).
import type { Metadata } from "next";

import { LegalPage } from "@/components/legal/LegalPage";
import { publicPage } from "@/lib/seo/site";

import "@/lib/board/fonts.css";
import "../home.css";

export const metadata: Metadata = publicPage({
  title: "Mentions légales · Griboard",
  description: "Mentions légales de Griboard : l'éditeur, l'hébergeur et le contact.",
  path: "/mentions-legales",
});

export default function Page() {
  return <LegalPage doc="mentions-legales" />;
}
