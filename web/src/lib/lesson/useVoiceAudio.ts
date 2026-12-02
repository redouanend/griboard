"use client";
// S11c: one <audio> element follows the player: the audio of the beat being played, from the
// player's time, at its speed (`playbackRate`, pitch kept), paused with it, put back in place
// after a jump (previous beat, seek, « Passer »). The beat lasts as long as its audio
// (`withVoice`), so the clock and the sound stay together; a drift over DRIFT_S is corrected.
// The browser lets the sound play after a gesture: « Lancer la leçon » is that gesture.
import { useEffect, useRef } from "react";

import type { Segment } from "@/lib/board/timing";

import { audioCommand, drifted } from "./voice";

export function useVoiceAudio(seg: Segment | undefined, t: number, playing: boolean, speed: number): void {
  const audio = useRef<HTMLAudioElement | null>(null);
  const cmd = audioCommand(seg, t, playing);
  const url = cmd.do === "play" ? cmd.url : "";

  useEffect(() => {
    if (typeof Audio === "undefined") return;
    const a = new Audio();
    a.preload = "auto";
    (a as HTMLAudioElement & { preservesPitch?: boolean }).preservesPitch = true;
    audio.current = a;
    return () => {
      a.pause();
      a.removeAttribute("src");
      audio.current = null;
    };
  }, []);

  useEffect(() => {
    const a = audio.current;
    if (a) a.playbackRate = speed;
  }, [speed]);

  // start, change or stop the sound
  useEffect(() => {
    const a = audio.current;
    if (!a) return;
    if (!url) {
      if (!a.paused) a.pause();
      return;
    }
    const src = new URL(url, window.location.href).href;
    if (a.src !== src) {
      a.src = src;
      a.currentTime = t;
    } else if (drifted(a.currentTime, t)) a.currentTime = t;
    a.playbackRate = speed;
    if (a.paused) void a.play().catch(() => undefined); // refused (no gesture yet): silent beat
  }, [url]); // eslint-disable-line react-hooks/exhaustive-deps -- the time is followed below

  // follow the player's time: a jump inside the beat puts the sound back in place
  useEffect(() => {
    const a = audio.current;
    if (!a || !url || a.seeking) return;
    if (drifted(a.currentTime, t)) a.currentTime = t;
    if (a.paused) void a.play().catch(() => undefined); // the same audio said again
  }, [t, url]);
}
