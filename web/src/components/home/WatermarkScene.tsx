"use client";
// S14: one scene of the watermark: an example lesson played by the real player and the real
// board, from a given step, without voice, controls or questions (a question is passed).
import { useEffect, useRef } from "react";

import { Board } from "@/lib/board/Board";
import { DEFAULT_FONT } from "@/lib/board/fonts";
import type { Prepared } from "@/lib/board/prepared";
import { usePlayer } from "@/lib/board/usePlayer";
import type { Scenario } from "@/lib/scenario/types";

export type ReadyScene = Prepared & { scenario: Scenario };

export function WatermarkScene({ prepared, step }: { prepared: ReadyScene; step: number }) {
  const p = usePlayer(prepared.scenario, { autoplay: true });
  const { waiting, decide, goToStep, seg } = p;
  const started = useRef(false);
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    if (step > 0) goToStep(step);
  }, [goToStep, step]);
  useEffect(() => {
    if (waiting) decide(seg.stepId, false); // nobody answers here: the lesson goes on
  }, [waiting, decide, seg.stepId]);
  return <Board prepared={prepared} state={p.state} theme="light" font={DEFAULT_FONT} openNotes={p.openNotes} shifts={p.shifts} />;
}
