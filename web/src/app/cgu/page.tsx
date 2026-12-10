// B0e: CGU (text: lib/legal/texts.tsx).
import type { Metadata } from "next";

import { LegalPage } from "@/components/legal/LegalPage";
import { publicPage } from "@/lib/seo/site";

import "@/lib/board/fonts.css";
import "../home.css";

export const metadata: Metadata = publicPage({
  title: "CGU · Griboard",
  description: "Conditions générales d'utilisation de Griboard : le compte, l'usage du tuteur, les minutes offertes et les règles du service.",
  path: "/cgu",
});

export default function Page() {
  return <LegalPage doc="cgu" />;
}
