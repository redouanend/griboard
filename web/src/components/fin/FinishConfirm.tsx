"use client";
// A3: « Terminer » asks first: the end brings the recap and the quiz.
import { useEffect, useRef } from "react";

export function FinishConfirm({ onYes, onNo }: { onYes: () => void; onNo: () => void }) {
  const yes = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    yes.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      e.preventDefault();
      onNo();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onNo]);
  return (
    <div className="resume-card finish-confirm" role="dialog" aria-modal="false" aria-label="Terminer la leçon ?" data-testid="finish-confirm">
      <p className="resume-title">Terminer la leçon ?</p>
      <p>Tu auras un récap et un quiz.</p>
      <div className="resume-actions">
        <button ref={yes} type="button" className="text-btn primary" data-action="end-lesson-confirm" onClick={onYes}>Terminer</button>
        <button type="button" className="text-btn" data-action="end-lesson-cancel" onClick={onNo}>Pas encore</button>
      </div>
    </div>
  );
}
