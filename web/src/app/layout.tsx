import type { Metadata } from "next";

import "./globals.css";

export const metadata: Metadata = {
  title: "Griboard",
  description: "Un tuteur IA qui explique au tableau, à voix haute.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="fr">
      <body>{children}</body>
    </html>
  );
}
