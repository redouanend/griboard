"use client";
// S14d: the time pill at the top right (home page and lesson). A free student: « 12 min cette
// semaine » then the turquoise button « Voir les offres » (P2: was « Passer à Major », a name no
// offer has); a subscriber: the minutes left only.
// B0b: the real balance of the API (GET /temps, then each report of the lesson), the rest shown
// in lessons (« il te reste environ 2 leçons »). Without accounts (no database): the SIMULATED
// values of lib/offers/offers.ts.
// P2: the minutes are a button: a click (Enter, Space) opens the small window TimeWindow.
import { usePathname } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";

import { readPlan, simulatedAsked, timeLeft, type TimeLeft } from "@/lib/offers/offers";
import { pillWindowOf } from "@/lib/offers/pillWindow";
import { currentBalance, lessonsLine, onBalance, pillLabel, type Balance } from "@/lib/temps/temps";

import { MajorDialog } from "./MajorDialog";
import { PaymentReturn } from "./PaymentReturn";
import { TimeWindow } from "./TimeWindow";
import { useGrid } from "./useGrid";
import "./offers.css";

/** SN3: `onOpen`, called when the window of the offers opens (the lesson pauses). */
export function TimePill({ place, onOpen }: { place: "home" | "lesson"; onOpen?: () => void }) {
  const [time, setTime] = useState<TimeLeft | null>(null);
  const [open, setOpen] = useState(false);
  const [held, setHeld] = useState<Balance | null>(null); // P2: the real balance (the window)
  // P2: the small window, open on the page where it was opened (closed by any navigation)
  const [menuAt, setMenuAt] = useState<string | null>(null);
  const trigger = useRef<HTMLButtonElement | null>(null);
  const grid = useGrid();
  const path = usePathname();
  const menu = menuAt !== null && menuAt === path;
  const closeMenu = useCallback(() => setMenuAt(null), []);
  useEffect(() => {
    let on = true;
    const show = (b: Balance) => {
      if (!on) return;
      setHeld(b.comptes && !simulatedAsked(window.location.search, window.localStorage) ? b : null);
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
        <button
          type="button"
          ref={trigger}
          className="time-pill-left"
          data-action="time-window-open"
          aria-haspopup="dialog"
          aria-expanded={menu}
          aria-controls={menu ? "time-window" : undefined}
          title={time.lessons ? `Temps de leçon restant : ${time.lessons}` : "Temps de leçon restant (valeur d'essai)"}
          data-short={`${Math.floor(time.minutes)} min`}
          onClick={() => setMenuAt(menu ? null : path)}
        >
          <span className="time-pill-full">{time.label}</span>
          {time.lessons && <small className="time-pill-lessons" data-testid="time-pill-lessons">{time.lessons}</small>}
        </button>
        {time.upgrade && (
          <button type="button" className="time-pill-major" data-action="major-open" data-visite="major" aria-haspopup="dialog" onClick={() => {
            onOpen?.();
            setOpen(true);
          }}>
            Voir les offres
          </button>
        )}
        {menu && <TimeWindow content={pillWindowOf({ balance: held, time, grid, today: new Date() })} onClose={closeMenu} anchor={trigger} />}
      </div>
      {open && <MajorDialog onClose={() => setOpen(false)} />}
      <PaymentReturn />
    </>
  );
}
