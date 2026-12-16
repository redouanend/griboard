"use client";
// MOB1: the height of the on-screen keyboard of a phone. The browser shrinks the visual viewport
// (iOS Safari, Chrome by default) and leaves the layout one: a bar fixed at the bottom would sit
// under the keyboard. The lesson lifts its answer bar by this height (CSS `--kb`).
import { useEffect, useState } from "react";

/** Screen px hidden by the keyboard: the layout viewport below the visual one (0 when closed,
 * or under 80 px: a browser bar that moves, not a keyboard). */
export function keyboardInset(innerHeight: number, vvHeight: number, vvTop: number): number {
  const hidden = Math.round(innerHeight - vvHeight - vvTop);
  return hidden >= 80 ? hidden : 0;
}

export function useKeyboardInset(): number {
  const [kb, setKb] = useState(0);
  useEffect(() => {
    const vv = window.visualViewport;
    if (!vv) return;
    const update = () => setKb(keyboardInset(window.innerHeight, vv.height, vv.offsetTop));
    update();
    vv.addEventListener("resize", update);
    vv.addEventListener("scroll", update);
    return () => {
      vv.removeEventListener("resize", update);
      vv.removeEventListener("scroll", update);
    };
  }, []);
  return kb;
}
