"use client";
// Loads an example, prepares it with the API (/scenario/preparer), waits for the board fonts,
// then shows the lesson screen. URL parameters: ?fps=1 (frames per second), ?vitesse= (tests),
// ?retard=temps:N:ms or figure:<id>:ms (a beat or a figure generated late, S08e).
import dynamic from "next/dynamic";
import { useEffect, useState } from "react";

import { clearWidths, loadFonts } from "@/lib/board/fonts";
import type { Prepared } from "@/lib/board/prepared";
import { parseDelay } from "@/lib/lesson/cahier";
import { lessonSource } from "@/lib/lesson/examples";
import type { Scenario } from "@/lib/scenario/types";

import "@/lib/board/fonts.css";

// MathJax runs in the browser only (no server rendering of the board).
const LessonScreen = dynamic(() => import("@/lib/lesson/LessonScreen").then((m) => m.LessonScreen), { ssr: false });

type Ready = Prepared & { scenario: Scenario };

export function LessonLoader({ name }: { name: string }) {
  const [prepared, setPrepared] = useState<Ready | null>(null);
  const [error, setError] = useState("");
  const [params, setParams] = useState<URLSearchParams | null>(null);
  useEffect(() => {
    let live = true;
    (async () => {
      try {
        setParams(new URLSearchParams(window.location.search));
        const src = await fetch(lessonSource(name) ?? "");
        const raw = await src.json();
        if (!src.ok) throw new Error(raw.detail ?? `erreur ${src.status}`);
        const res = await fetch("/api/scenario/preparer", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify(raw),
        });
        const body = await res.json();
        if (!res.ok || !body.scenario || !body.layout) throw new Error(body.detail ?? `erreur ${res.status}`);
        await loadFonts();
        clearWidths();
        if (live) setPrepared(body);
      } catch (e) {
        if (live) setError((e as Error).message);
      }
    })();
    return () => {
      live = false;
    };
  }, [name]);
  if (error) return <p className="lesson-loading" role="alert">La leçon n&apos;a pas pu être chargée ({error}).</p>;
  if (!prepared) return <p className="lesson-loading">Préparation du tableau…</p>;
  const speed = Number(params?.get("vitesse"));
  return (
    <LessonScreen name={name} prepared={prepared} showFps={params?.get("fps") === "1"}
      testSpeed={Number.isFinite(speed) && speed > 0 ? speed : undefined} delay={parseDelay(params?.get("retard"))} />
  );
}
