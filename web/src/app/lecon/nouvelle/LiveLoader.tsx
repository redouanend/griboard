"use client";
// Live generation (S08h): /lecon/nouvelle?enonce=…&mode=…&niveau=…&arrets=… asks the API for a
// lesson (POST /generation/lecon, server-sent events), prepares the steps received so far
// (/scenario/preparer?partiel=1) and plays them while the next ones are written: the lesson
// waits on « Visualisation… » when the next beat has not come yet. ?vitesse= (tests).
import dynamic from "next/dynamic";
import { useEffect, useReducer, useRef, useState } from "react";

import { clearWidths, loadFonts } from "@/lib/board/fonts";
import type { Prepared } from "@/lib/board/prepared";
import { failureText, LIVE_START, liveReducer, liveRequest, partialScenario, readEvents } from "@/lib/lesson/live";
import type { Scenario } from "@/lib/scenario/types";

import "@/lib/board/fonts.css";

const LessonScreen = dynamic(() => import("@/lib/lesson/LessonScreen").then((m) => m.LessonScreen), { ssr: false });

type Ready = Prepared & { scenario: Scenario };

export function LiveLoader() {
  const [live, dispatch] = useReducer(liveReducer, LIVE_START);
  const [prepared, setPrepared] = useState<Ready | null>(null);
  const [error, setError] = useState("");
  const [speed, setSpeed] = useState<number | undefined>(undefined);
  const started = useRef(false); // one request, even when React runs the effect twice (dev)
  // preparations are numbered: an older answer that comes after a newer one is dropped
  const asked = useRef(0);
  const applied = useRef(0);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    (async () => {
      try {
        const params = new URLSearchParams(window.location.search);
        const v = Number(params.get("vitesse"));
        if (Number.isFinite(v) && v > 0) setSpeed(v);
        const req = liveRequest(params);
        if (!req) throw new Error("Aucun énoncé : écris ton exercice ou la notion à expliquer.");
        const [res] = await Promise.all([
          fetch("/api/generation/lecon", {
            method: "POST",
            headers: { "content-type": "application/json" },
            body: JSON.stringify(req),
          }),
          loadFonts().then(clearWidths),
        ]);
        if (res.status === 409) throw new Error(failureText("busy"));
        if (!res.ok || !res.body) throw new Error(`erreur ${res.status}`);
        for await (const ev of readEvents(res.body)) dispatch(ev);
      } catch (e) {
        setError((e as Error).message);
      }
    })();
  }, []);

  // each new step: the lesson received so far is prepared again (layout of the notebook)
  useEffect(() => {
    const scenario = partialScenario(live);
    if (!scenario) return;
    const seq = ++asked.current;
    (async () => {
      try {
        const res = await fetch("/api/scenario/preparer?partiel=1", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify(scenario),
        });
        const body = await res.json();
        if (!res.ok || !body.scenario || !body.layout) throw new Error(body.detail ?? `erreur ${res.status}`);
        if (seq <= applied.current) return;
        applied.current = seq;
        setPrepared(body);
      } catch (e) {
        if (!applied.current) setError((e as Error).message);
      }
    })();
  }, [live]);

  const failed = live.done && live.status === "echec" && !prepared;
  if (error || failed) {
    return (
      <p className="lesson-loading" role="alert" data-testid="live-error">
        {error || failureText(live.reason)}
      </p>
    );
  }
  if (!prepared) {
    return (
      <p className="lesson-loading" role="status" data-testid="live-waiting">
        {live.position ? `Le tuteur termine d'autres leçons (place ${live.position})…` : "Le tuteur prépare ta leçon…"}
      </p>
    );
  }
  // the lesson ends after its last step only once that step is prepared
  const done = live.done && prepared.scenario.steps.length >= live.steps.length;
  return <LessonScreen name="nouvelle" prepared={prepared} testSpeed={speed} live={{ done }} />;
}
