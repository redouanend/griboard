// B0e: CGV (text: lib/legal/texts.tsx).
import type { Metadata } from "next";

import { LegalPage } from "@/components/legal/LegalPage";
import { publicPage } from "@/lib/seo/site";

import "@/lib/board/fonts.css";
import "../home.css";

export const metadata: Metadata = publicPage({
  title: "CGV · Griboard",
  description: "Conditions générales de vente de Griboard : les offres, leurs prix, le paiement et la résiliation.",
  path: "/cgv",
});

export default function Page() {
  return <LegalPage doc="cgv" />;
}
