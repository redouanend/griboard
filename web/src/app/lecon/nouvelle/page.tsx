// A lesson written live by the tutor (S08h): /lecon/nouvelle?enonce=…&mode=exercise|notion|exam
// &niveau=…&arrets=guide|explique. The steps are played as the API writes them.
import type { Metadata, Viewport } from "next";
import { Suspense } from "react";

import { LiveLoader } from "./LiveLoader";
import "../lecon.css";

export const metadata: Metadata = {
  title: "Nouvelle leçon · Griboard",
  appleWebApp: { capable: true, title: "Griboard", statusBarStyle: "black-translucent" },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
};

export default function NewLessonPage() {
  return (
    <Suspense fallback={<p className="lesson-loading">Le tuteur prépare ta leçon…</p>}>
      <LiveLoader />
    </Suspense>
  );
}
