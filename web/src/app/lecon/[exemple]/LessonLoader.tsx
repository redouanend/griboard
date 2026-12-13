"use client";
// Loads an example, prepares it with the API (/scenario/preparer), waits for the board fonts,
// then shows the lesson screen. URL parameters: ?fps=1 (frames per second), ?vitesse= (tests),
// ?retard=temps:N:ms or figure:<id>:ms (a beat or a figure generated late, S08e).
import { readJson, unreachableText } from "@/lib/api";
import dynamic from "next/dynamic";
import { useCallback, useEffect, useRef, useState } from "react";

import { clearWidths, loadFonts } from "@/lib/board/fonts";
import type { Prepared } from "@/lib/board/prepared";
import { parseDelay } from "@/lib/lesson/cahier";
import { lessonSource } from "@/lib/lesson/examples";
import { loadSettings, preparerUrl } from "@/lib/lesson/settings";
import type { Scenario } from "@/lib/scenario/types";
import { useTabTitle } from "@/lib/seo/useTabTitle";

import "@/lib/board/fonts.css";

// MathJax runs in the browser only (no server rendering of the board).
const LessonScreen = dynamic(() => import("@/lib/lesson/LessonScreen").then((m) => m.LessonScreen), { ssr: false });

type Ready = Prepared & { scenario: Scenario };

async function prepare(raw: unknown, font: string): Promise<Ready> {
  const res = await fetch(preparerUrl(font), {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(raw),
  });
  const body = await readJson(res); // B0g: a bare « Internal Server Error » is not JSON
  if (!body) throw new Error(unreachableText(res.status));
  if (!res.ok || !body.scenario || !body.layout) throw new Error(body.detail ?? `erreur ${res.status}`);
  return body;
}

// M1: `source`, another address of the scenario (a lesson of the bench on /dev/banc)
export function LessonLoader({ name, source: from }: { name: string; source?: string }) {
  const [prepared, setPrepared] = useState<Ready | null>(null);
  const [error, setError] = useState("");
  const [params, setParams] = useState<URLSearchParams | null>(null);
  const source = useRef<unknown>(null); // the scenario as written, prepared again for a new font
  const font = useRef("");
  useTabTitle(prepared?.scenario.header.title); // SEO1: the tab says the title of the board
  useEffect(() => {
    let live = true;
    (async () => {
      try {
        setParams(new URLSearchParams(window.location.search));
        const src = await fetch(from ?? lessonSource(name) ?? "");
        const raw = await src.json();
        if (!src.ok) throw new Error(raw.detail ?? `erreur ${src.status}`);
        source.current = raw;
        font.current = loadSettings(window.localStorage).font; // S08n: lines cut with it
        const body = await prepare(raw, font.current);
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
  }, [name, from]);
  // S08n: another font chosen in the settings: the notebook is laid out again with it
  const onFont = useCallback((key: string) => {
    if (!source.current || key === font.current) return;
    font.current = key;
    prepare(source.current, key).then((body) => {
      if (font.current === key) setPrepared(body);
    }, () => undefined); // the lesson goes on with the previous layout
  }, []);
  if (error) return <p className="lesson-loading" role="alert">La leçon n&apos;a pas pu être chargée ({error}).</p>;
  if (!prepared) return <p className="lesson-loading">Préparation du tableau…</p>;
  const speed = Number(params?.get("vitesse"));
  return (
    <LessonScreen name={name} prepared={prepared} onFont={onFont} showFps={params?.get("fps") === "1"}
      testSpeed={Number.isFinite(speed) && speed > 0 ? speed : undefined} delay={parseDelay(params?.get("retard"))} />
  );
}
