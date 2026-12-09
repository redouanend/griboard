"use client";
// B0a: the account « au dernier moment » in a lesson. Without an account the lesson time is
// counted in this browser (only while the lesson plays); past 10 minutes the lesson pauses and
// the account window opens (again at each « Lecture » until the student signs in). The return
// of a sign-in (`?compte=`) that failed is said in the same window.
import { useEffect, useRef, useState } from "react";

import { addAnonTime, anonTime, mustAsk, returnMessage } from "@/lib/compte/account";

import { AccountDialog } from "./AccountDialog";
import { useMe } from "./useMe";

const TICK_MS = 1000;

export function AccountGate({ active, playing, pause }: { active: boolean; playing: boolean; pause: () => void }) {
  const me = useMe();
  const [open, setOpen] = useState(false);
  const [note, setNote] = useState("");
  const pauseRef = useRef(pause);
  useEffect(() => {
    pauseRef.current = pause;
  }, [pause]);
  useEffect(() => {
    if (!me) return;
    const said = returnMessage(new URLSearchParams(window.location.search).get("compte"));
    if (said && me.comptes && !me.connecte) {
      void Promise.resolve().then(() => {
        setNote(said);
        setOpen(true);
      });
    }
  }, [me]);
  useEffect(() => {
    if (!active || !playing || !me || !me.comptes || me.connecte) return;
    const stop = () => {
      pauseRef.current();
      setOpen(true);
    };
    if (mustAsk(me, anonTime(window.localStorage))) {
      void Promise.resolve().then(stop);
      return;
    }
    let last = Date.now();
    const id = window.setInterval(() => {
      const t = Date.now();
      const used = document.visibilityState === "visible" ? addAnonTime(window.localStorage, t - last) : anonTime(window.localStorage);
      last = t;
      if (mustAsk(me, used)) stop();
    }, TICK_MS);
    return () => window.clearInterval(id);
  }, [active, playing, me]);
  if (!open || !me || me.connecte) return null;
  return <AccountDialog reason={note && !mustAsk(me, anonTime(window.localStorage)) ? "reglages" : "temps"} note={note} onClose={() => setOpen(false)} />;
}
