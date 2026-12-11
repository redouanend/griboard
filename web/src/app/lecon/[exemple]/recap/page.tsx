// A3: the recap of a lesson (/lecon/<lesson>/recap): the essential, the quiz, the memory cards.
// Never indexed (the layout of /lecon); the lesson's id is read inside <Suspense>.
import type { Metadata } from "next";
import { Suspense } from "react";

import { RecapView } from "@/components/fin/RecapView";

export const metadata: Metadata = { title: "Récap · Griboard" };

type Params = Promise<{ exemple: string }>;

export default function RecapPage({ params }: { params: Params }) {
  return (
    <Suspense fallback={<p className="lesson-loading">Préparation du récap…</p>}>
      <Recap params={params} />
    </Suspense>
  );
}

async function Recap({ params }: { params: Params }) {
  const { exemple } = await params;
  return <RecapView lesson={decodeURIComponent(exemple)} />;
}
