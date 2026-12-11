// B1 (DECISIONS 11/12 03 h 10): « Écriture du tableau », « Manuscrite » or « Imprimée », kept in
// the browser (the settings) and on the account (signed in: every device shows the same board).
// The account wins when the lesson opens; a choice made here is written to both.
import { useCallback, useEffect, useRef } from "react";

import { currentMe, saveBoardWriting } from "@/lib/compte/account";

import { withWriting, writingOf, type Settings, type Writing } from "./settings";

type SetSetting = <K extends keyof Settings>(k: K, v: Settings[K]) => void;

/** The keys to write so that `s` shows the writing `w` (none when it already does). */
export function writingChanges(s: Settings, w: Writing): Partial<Pick<Settings, "font" | "handFont">> {
  const next = withWriting(s, w);
  const out: Partial<Pick<Settings, "font" | "handFont">> = {};
  if (next.font !== s.font) out.font = next.font;
  if (next.handFont !== s.handFont) out.handFont = next.handFont;
  return out;
}

export function useBoardWriting(loaded: boolean, settings: Settings, set: SetSetting): (w: Writing) => void {
  const now = useRef(settings);
  useEffect(() => {
    now.current = settings;
  });
  const apply = useCallback((w: Writing) => {
    const changes = writingChanges(now.current, w);
    if (changes.handFont !== undefined) set("handFont", changes.handFont);
    if (changes.font !== undefined) set("font", changes.font);
  }, [set]);
  // the account's choice, once the browser's settings are read
  useEffect(() => {
    if (!loaded) return;
    let live = true;
    void currentMe().then((me) => {
      const w = me.eleve?.ecriture;
      if (live && w && w !== writingOf(now.current)) apply(w);
    });
    return () => {
      live = false;
    };
  }, [loaded, apply]);
  return useCallback((w: Writing) => {
    apply(w);
    void currentMe().then((me) => {
      if (me.connecte && me.eleve?.ecriture !== w) void saveBoardWriting(w);
    });
  }, [apply]);
}
