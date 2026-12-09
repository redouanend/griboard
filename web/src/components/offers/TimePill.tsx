"use client";
// S14d: the time pill at the top right (home page and lesson). A free student: « 18 min cette
// semaine » then the turquoise button « Passer à Major »; a subscriber: the minutes left only.
// SIMULATED values (lib/offers/offers.ts): no account nor quota before B0.
import { useEffect, useState } from "react";

import { readPlan, timeLeft, type TimeLeft } from "@/lib/offers/offers";

import { MajorDialog } from "./MajorDialog";
import "./offers.css";

/** SN3: `onOpen`, called when the window « Passer à Major » opens (the lesson pauses). */
export function TimePill({ place, onOpen }: { place: "home" | "lesson"; onOpen?: () => void }) {
  const [time, setTime] = useState<TimeLeft | null>(null);
  const [open, setOpen] = useState(false);
  useEffect(() => {
    // read in the browser only (the address and the storage), after the first render
    void Promise.resolve().then(() => setTime(timeLeft(readPlan(window.location.search, window.localStorage))));
  }, []);
  if (!time) return <div className={`time-pill at-${place}`} data-slot="temps" data-testid="time-pill" hidden />;
  return (
    <>
      <div className={`time-pill at-${place}`} data-slot="temps" data-testid="time-pill" data-plan={time.plan}>
        <span className="time-pill-left" title="Temps de leçon restant (valeur d'essai)">{time.label}</span>
        {time.upgrade && (
          <button type="button" className="time-pill-major" data-action="major-open" data-visite="major" aria-haspopup="dialog" onClick={() => {
            onOpen?.();
            setOpen(true);
          }}>
            Passer à Major
          </button>
        )}
      </div>
      {open && <MajorDialog onClose={() => setOpen(false)} />}
    </>
  );
}
