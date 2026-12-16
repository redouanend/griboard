"use client";
// B2: the replay of a shared board, played by the lesson's player (LessonScreen) with the voice
// kept in the cache (`live.voices`), in « J'écoute »: the « À toi » boxes are said with their
// answer, nothing waits for the viewer. No call to a model nor to a voice: the layout only is
// asked (/scenario/preparer, as « Relire »). The student's questions (when shared) show on a
// yellow post-it when the step that answers them starts. « Essayer Griboard » stays at the top.
import dynamic from "next/dynamic";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { BackLink } from "@/components/nav/BackLink";

import { readJson, unreachableText } from "@/lib/api";
import { clearWidths, loadFonts } from "@/lib/board/fonts";
import type { Prepared } from "@/lib/board/prepared";
import { GribouFigure } from "@/lib/lesson/GribouFigure";
import { loadSettings, preparerUrl } from "@/lib/lesson/settings";
import { questionsAt, readReplay, type Replay, type ReplayQuestion } from "@/lib/replay/replay";
import type { Scenario } from "@/lib/scenario/types";
import { useTabTitle } from "@/lib/seo/useTabTitle";

// MOB1: the start card is an export card: its sheet comes with the page (it was unstyled until
// a lesson component loaded it)
import "@/components/export/export.css";
import "@/components/replay/replay.css";

const LessonScreen = dynamic(() => import("@/lib/lesson/LessonScreen").then((m) => m.LessonScreen), { ssr: false });

type Ready = Prepared & { scenario: Scenario };
const GONE = "Ce replay n'existe pas, ou son auteur a arrêté de le partager.";

async function prepare(replay: Replay, font: string): Promise<Ready> {
  const res = await fetch(preparerUrl(font, true), {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ header: replay.lesson.header, steps: replay.lesson.steps, fil: { sans_solution: [], ...(replay.fil ?? {}) } }),
  });
  const out = await readJson(res);
  if (!out) throw new Error(unreachableText(res.status));
  if (!res.ok || !out.scenario || !out.layout) throw new Error(out.detail ?? `erreur ${res.status}`);
  return out;
}

export function ReplayPlayer({ token }: { token: string }) {
  const [replay, setReplay] = useState<Replay | null>(null);
  const [prepared, setPrepared] = useState<Ready | null>(null);
  const [error, setError] = useState("");
  const [go, setGo] = useState(false);
  const [asked, setAsked] = useState<ReplayQuestion[]>([]);
  const font = useRef("");
  useTabTitle(replay?.title);
  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const res = await fetch(`/api/replay/${encodeURIComponent(token)}?vue=1`, { cache: "no-store" });
        if (res.status === 404) throw new Error(GONE);
        const got = readReplay(await readJson(res));
        if (!res.ok || !got) throw new Error(unreachableText(res.status));
        if (!alive) return;
        setReplay(got);
        font.current = loadSettings(window.localStorage).font;
        const [body] = await Promise.all([prepare(got, font.current), loadFonts().then(clearWidths)]);
        if (alive) setPrepared(body);
      } catch (e) {
        if (alive) setError((e as Error).message);
      }
    })();
    return () => {
      alive = false;
    };
  }, [token]);
  const onFont = useCallback((key: string) => {
    if (!replay || key === font.current) return;
    font.current = key;
    prepare(replay, key).then((body) => font.current === key && setPrepared(body), () => undefined);
  }, [replay]);
  const ids = useMemo(() => replay?.lesson.steps.map((s) => s.id) ?? [], [replay]);
  const live = useMemo(() => {
    if (!replay) return undefined;
    return {
      done: true,
      mode: "expose" as const,
      voices: replay.voices,
      voicePause: replay.pause,
      voiceStepPause: replay.stepPause,
      voicePauses: replay.pauses,
      onStepStart: (stepId: string) => setAsked(questionsAt(replay.questions, ids, stepId)),
    };
  }, [replay, ids]);

  const top = (
    <div className="replay-top">
      <BackLink />
      <span className="replay-badge" data-testid="replay-badge">Replay</span>
      <Link className="replay-try" href="/" data-action="replay-try" prefetch={false}>Essayer Griboard</Link>
    </div>
  );
  if (error) {
    return (
      <>
        {top}
        <div className="replay-error" role="alert" data-testid="replay-error">
          <span className="replay-gribou"><GribouFigure mood="puzzled" /></span>
          <p>{error}</p>
        </div>
      </>
    );
  }
  if (!prepared || !replay || !live) return <p className="lesson-loading" role="status">Préparation du replay…</p>;
  if (!go) {
    return (
      <>
        {top}
        <div className="export-backdrop">
          <div className="export-card replay-card" role="dialog" aria-labelledby="replay-start-title" data-testid="replay-start">
            <h2 id="replay-start-title">{replay.title}</h2>
            <p className="export-lead">Un tableau expliqué à voix haute par un tuteur Griboard. Monte le son !</p>
            <div className="export-actions">
              <button type="button" className="export-go" data-action="replay-play" onClick={() => setGo(true)}>▶ Regarder le replay</button>
            </div>
          </div>
        </div>
      </>
    );
  }
  return (
    <>
      {top}
      {asked.length > 0 && (
        <div className="replay-question" role="note" data-testid="replay-question">
          <b>La question de l&apos;élève</b>
          {asked.map((q, i) => <p key={i}>{q.text}</p>)}
        </div>
      )}
      <LessonScreen name={`replay-${token}`} prepared={prepared} onFont={onFont} live={live} />
    </>
  );
}
