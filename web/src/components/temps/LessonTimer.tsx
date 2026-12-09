"use client";
// B0b: the time of a lesson « au fil », sent to the API (pieces of time, every REPORT_MS and
// when the page or the lesson leaves). Counted: the lesson active (reading, waiting for an
// answer, exchanges); not counted: a pause, a hidden tab past 2 minutes (bounded by the API).
// The API never stops a lesson already started, even when the balance reaches 0.
import { useEffect, useRef } from "react";

import { LessonClock, reportTime, REPORT_MS, TICK_MS, type PieceState } from "@/lib/temps/temps";

export function LessonTimer({ lessonId, active, speed }: { lessonId: string; active: boolean; speed: number }) {
  const now = useRef({ active, speed });
  useEffect(() => {
    now.current = { active, speed };
  }, [active, speed]);
  useEffect(() => {
    if (!lessonId) return;
    const clock = new LessonClock();
    const state = (): PieceState => (!now.current.active ? "pause" : document.visibilityState === "hidden" ? "cache" : "actif");
    const tick = () => clock.tick(Date.now(), state(), now.current.speed);
    const send = () => {
      tick();
      void reportTime(lessonId, clock.take());
    };
    tick();
    const ticks = window.setInterval(tick, TICK_MS);
    const reports = window.setInterval(send, REPORT_MS);
    const onHide = () => {
      if (document.visibilityState === "hidden") send();
      else tick();
    };
    document.addEventListener("visibilitychange", onHide);
    window.addEventListener("pagehide", send);
    return () => {
      window.clearInterval(ticks);
      window.clearInterval(reports);
      document.removeEventListener("visibilitychange", onHide);
      window.removeEventListener("pagehide", send);
      send();
    };
  }, [lessonId]);
  return null;
}
