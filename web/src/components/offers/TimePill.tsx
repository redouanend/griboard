"use client";
// S14d: the time pill at the top right (home page and lesson). A free student: « 12 min cette
// semaine » then the turquoise button « Passer à Major »; a subscriber: the minutes left only.
// B0b: the real balance of the API (GET /temps, then each report of the lesson), the rest shown
// in lessons (« il te reste environ 2 leçons »). Without accounts (no database): the SIMULATED
// values of lib/offers/offers.ts.
import { useEffect, useState } from "react";

import { readPlan, simulatedAsked, timeLeft, type TimeLeft } from "@/lib/offers/offers";
import { currentBalance, lessonsLine, onBalance, pillLabel, type Balance } from "@/lib/temps/temps";

import { MajorDialog } from "./MajorDialog";
import { PaymentReturn } from "./PaymentReturn";
import "./offers.css";

/** SN3: `onOpen`, called when the window « Passer à Major » opens (the lesson pauses). */
export function TimePill({ place, onOpen }: { place: "home" | "lesson"; onOpen?: () => void }) {
  const [time, setTime] = useState<TimeLeft | null>(null);
  const [open, setOpen] = useState(false);
  useEffect(() => {
    let on = true;
    const show = (b: Balance) => {
      if (!on) return;
      // read in the browser only (the address and the storage), after the first render
      // the developer setting (`?offre=`, kept in the browser) still shows the simulated values
      if (!b.comptes || simulatedAsked(window.location.search, window.localStorage)) setTime(timeLeft(readPlan(window.location.search, window.localStorage)));
      // B0e: without an account, the minutes an account gets (no lesson without one)
      else if (!b.connecte && b.offertes) setTime({ plan: "gratuit", minutes: b.offertes, label: pillLabel(b), upgrade: true, lessons: "en créant ton compte" });
      // A1: an admin: « ∞ admin », never « Passer à Major » (laid out as a subscriber's pill)
      else if (b.admin) setTime({ plan: "abonne", minutes: b.minutes, label: pillLabel(b), upgrade: false, lessons: lessonsLine(b), admin: true });
      else setTime({ plan: b.abonne ? "abonne" : "gratuit", minutes: b.minutes, label: pillLabel(b), upgrade: !b.abonne, lessons: lessonsLine(b) });
    };
    void currentBalance().then(show);
    const off = onBalance(show);
    return () => {
      on = false;
      off();
    };
  }, []);
  if (!time) return <div className={`time-pill at-${place}`} data-slot="temps" data-testid="time-pill" hidden />;
  return (
    <>
      <div className={`time-pill at-${place}`} data-slot="temps" data-testid="time-pill" data-plan={time.plan} data-minutes={Math.floor(time.minutes)} data-admin={time.admin ? "1" : undefined}>
        <span className="time-pill-left" title={time.lessons ? `Temps de leçon restant : ${time.lessons}` : "Temps de leçon restant (valeur d'essai)"}>
          {time.label}
          {time.lessons && <small className="time-pill-lessons" data-testid="time-pill-lessons">{time.lessons}</small>}
        </span>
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
      <PaymentReturn />
    </>
  );
}
