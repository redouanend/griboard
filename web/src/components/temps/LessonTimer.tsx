"use client";
// B0b: the time of a lesson « au fil », sent to the API (pieces of time, every REPORT_MS and
// when the page or the lesson leaves). Counted: the lesson active (reading, waiting for an
// answer, exchanges); not counted: a pause, a hidden tab past 2 minutes (bounded by the API).
// The API never stops a lesson already started, even when the balance reaches 0.
// B0g: active but not playing (the lesson waits) is « attente »: the API counts 2 minutes of it
// in a row at most, until the student acts (click, word, key, the tab shown again).
import { useEffect, useRef } from "react";

import { LessonClock, reportTime, REPORT_MS, STUDENT_ACTION, TICK_MS, type PieceState } from "@/lib/temps/temps";

export function LessonTimer({ lessonId, active, playing = true, speed }: { lessonId: string; active: boolean; playing?: boolean; speed: number }) {
  const now = useRef({ active, playing, speed });
  useEffect(() => {
    now.current = { active, playing, speed };
  }, [active, playing, speed]);
  useEffect(() => {
    if (!lessonId) return;
    const clock = new LessonClock();
    const state = (): PieceState =>
      !now.current.active ? "pause" : document.visibilityState === "hidden" ? "cache" : now.current.playing ? "actif" : "attente";
    const tick = () => clock.tick(Date.now(), state(), now.current.speed);
    const send = () => {
      tick();
      void reportTime(lessonId, clock.take());
    };
    tick();
    // B0g: an action of the student (a word goes through a key, a click or the microphone's
    // button; a spoken word is followed by the answer that plays: « actif »)
    const act = () => {
      tick();
      clock.act();
    };
    const acts = ["pointerdown", "keydown", STUDENT_ACTION] as const;
    acts.forEach((e) => window.addEventListener(e, act, { capture: true, passive: true }));
    const ticks = window.setInterval(tick, TICK_MS);
    const reports = window.setInterval(send, REPORT_MS);
    const onHide = () => {
      if (document.visibilityState === "hidden") send();
      else act(); // B0g: back on the tab is an action
    };
    document.addEventListener("visibilitychange", onHide);
    window.addEventListener("pagehide", send);
    return () => {
      window.clearInterval(ticks);
      window.clearInterval(reports);
      document.removeEventListener("visibilitychange", onHide);
      window.removeEventListener("pagehide", send);
      acts.forEach((e) => window.removeEventListener(e, act, { capture: true }));
      send();
    };
  }, [lessonId]);
  return null;
}
