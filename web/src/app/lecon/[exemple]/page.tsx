// Lesson screen (S06): plays one of the example scenarios, board in full page; /lecon/recette-NN
// plays an acceptance scenario of the prompt (S07).
import type { Metadata, Viewport } from "next";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { EXAMPLES, lessonSource } from "@/lib/lesson/examples";

import { LessonLoader } from "./LessonLoader";
import "../lecon.css";

export const metadata: Metadata = {
  title: "Leçon · Griboard",
  // iPhone: no real full screen for a page; added to the home screen, it opens without browser bars
  appleWebApp: { capable: true, title: "Griboard", statusBarStyle: "black-translucent" },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
};

export function generateStaticParams() {
  return EXAMPLES.map((exemple) => ({ exemple }));
}

type Params = Promise<{ exemple: string }>;

// the URL is read inside <Suspense> (cacheComponents: the shell stays instant)
export default function LessonPage({ params }: { params: Params }) {
  return (
    <Suspense fallback={<p className="lesson-loading">Préparation du tableau…</p>}>
      <Lesson params={params} />
    </Suspense>
  );
}

async function Lesson({ params }: { params: Params }) {
  const { exemple } = await params;
  if (!lessonSource(exemple)) notFound();
  return <LessonLoader name={exemple} />;
}
