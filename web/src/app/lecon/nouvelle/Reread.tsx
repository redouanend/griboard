"use client";
// SN4: a lesson the API no longer has (≈ 1 h), read again from the copy kept in this browser
// (lib/lesson/revisit.ts). Only the layout is asked to the API (/scenario/preparer: no model,
// nothing generated again): no voice, no question to the tutor; the answers are checked by the
// code, as in the examples. The position kept by the lesson « au fil » is taken up.
import { readJson, unreachableText } from "@/lib/api";
import dynamic from "next/dynamic";
import { useCallback, useEffect, useRef, useState } from "react";

import { clearWidths, loadFonts } from "@/lib/board/fonts";
import type { Prepared } from "@/lib/board/prepared";
import { REREAD_NOTE, type KeptLesson } from "@/lib/lesson/revisit";
import { loadSettings, preparerUrl } from "@/lib/lesson/settings";
import type { Scenario } from "@/lib/scenario/types";
import { useTabTitle } from "@/lib/seo/useTabTitle";

const LessonScreen = dynamic(() => import("@/lib/lesson/LessonScreen").then((m) => m.LessonScreen), { ssr: false });

type Ready = Prepared & { scenario: Scenario };

async function prepare(lesson: KeptLesson, font: string): Promise<Ready> {
  const res = await fetch(preparerUrl(font, true), {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(lesson),
  });
  const body = await readJson(res); // B0g: a bare « Internal Server Error » is not JSON
  if (!body) throw new Error(unreachableText(res.status));
  if (!res.ok || !body.scenario || !body.layout) throw new Error(body.detail ?? `erreur ${res.status}`);
  return body;
}

export function Reread({ id, lesson }: { id: string; lesson: KeptLesson }) {
  const [prepared, setPrepared] = useState<Ready | null>(null);
  useTabTitle(lesson.header?.title); // SEO1: the tab says the title of the board
  const [error, setError] = useState("");
  const [noteOpen, setNoteOpen] = useState(true);
  const font = useRef("");
  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        font.current = loadSettings(window.localStorage).font;
        const [body] = await Promise.all([prepare(lesson, font.current), loadFonts().then(clearWidths)]);
        if (alive) setPrepared(body);
      } catch (e) {
        if (alive) setError((e as Error).message);
      }
    })();
    return () => {
      alive = false;
    };
  }, [lesson]);
  const onFont = useCallback((key: string) => {
    if (key === font.current) return;
    font.current = key;
    prepare(lesson, key).then((body) => {
      if (font.current === key) setPrepared(body);
    }, () => undefined); // the lesson goes on with the previous layout
  }, [lesson]);
  if (error) {
    return (
      <p className="lesson-loading" role="alert" data-testid="reread-error">
        Cette leçon ne peut plus être relue ({error}).{" "}
        {/* eslint-disable-next-line @next/next/no-html-link-for-pages -- a full load: a new lesson */}
        <a className="text-btn" href="/lecon/nouvelle">Nouvelle leçon</a>
      </p>
    );
  }
  if (!prepared) return <p className="lesson-loading" role="status">Préparation du tableau…</p>;
  return (
    <>
      {noteOpen && (
        <p className="reread-note" role="status" data-testid="reread-note">
          {REREAD_NOTE}{" "}
          <button type="button" className="text-btn" data-action="reread-close" onClick={() => setNoteOpen(false)}>Compris</button>
        </p>
      )}
      <LessonScreen name={`relire-${id}`} prepared={prepared} onFont={onFont} resumeFrom={`fil-${id}`} />
    </>
  );
}
