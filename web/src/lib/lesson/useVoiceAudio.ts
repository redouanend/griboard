"use client";
// S11c, S11e: the <audio> elements of the lesson's voice, behind a VoiceClock (voiceClock.ts),
// given to the player (usePlayer, option `voiceClock`): it asks the clock the time of each said
// beat, so the sound leads the time. The browser lets the sound play after a gesture: without
// one the beats go on silent (voiceClock.ts) and the lesson shows « Touche l'écran pour le son ».
import { useEffect, useState } from "react";

import { VoiceClock } from "./voiceClock";

export function useVoiceClock(): VoiceClock | null {
  const [clock, setClock] = useState<VoiceClock | null>(null);
  useEffect(() => {
    if (typeof Audio === "undefined") return;
    const c = new VoiceClock(() => new Audio(), window.location.href);
    setClock(c); // eslint-disable-line react-hooks/set-state-in-effect -- made once, in the browser
    return () => c.dispose();
  }, []);
  return clock;
}
