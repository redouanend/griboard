// B0e: Mentions légales (text: lib/legal/texts.tsx).
import type { Metadata } from "next";

import { LegalPage } from "@/components/legal/LegalPage";

import "@/lib/board/fonts.css";
import "../home.css";

export const metadata: Metadata = { title: "Mentions légales · Griboard" };

export default function Page() {
  return <LegalPage doc="mentions-legales" />;
}
