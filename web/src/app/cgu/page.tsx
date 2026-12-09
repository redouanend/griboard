// B0e: CGU (text: lib/legal/texts.tsx).
import type { Metadata } from "next";

import { LegalPage } from "@/components/legal/LegalPage";

import "@/lib/board/fonts.css";
import "../home.css";

export const metadata: Metadata = { title: "CGU · Griboard" };

export default function Page() {
  return <LegalPage doc="cgu" />;
}
