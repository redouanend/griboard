// SN3: the listening signal. As soon as the student's voice is detected (before any word is
// recognised), the board stops writing and « Je t'écoute… » is shown; with no voice heard for
// EAR_MS (a noise, an echo), or once the recognition took over, the lesson shows again as it is.
// The voice of the tutor is not cut here (it goes lower, S13q): only the words decide to cut.
import type { BoardState } from "@/lib/board/state";

export const EAR_MS = 1500; // like DUCK_MS: the tutor's voice stays lower as long

type Timers = { setTimeout: (fn: () => void, ms: number) => number; clearTimeout: (id: number) => void };

/** On at the first voice heard, off EAR_MS after the last one (or at once with `stop`). */
export class Ear {
  private timer = 0;
  private on = false;
  constructor(
    private change: (on: boolean) => void,
    private ms = EAR_MS,
    private w: Timers = globalThis as unknown as Timers,
  ) {}

  heard(): void {
    this.w.clearTimeout(this.timer);
    this.timer = this.w.setTimeout(() => this.set(false), this.ms);
    this.set(true);
  }

  stop(): void {
    this.w.clearTimeout(this.timer);
    this.set(false);
  }

  private set(on: boolean): void {
    if (on === this.on) return;
    this.on = on;
    this.change(on);
  }
}

/** The board shown while the student's voice is heard: the one of the moment it was heard
 * (`held`), as long as the lesson is still on the same board; else the board of now. */
export function heldBoard(now: BoardState, held: BoardState | null): BoardState {
  return held && held.board === now.board ? held : now;
}

/** The microphone may listen: wanted by the student and the tab shown (decision of 08/12: a
 * hidden tab keeps the lesson going with the microphone cut, opened again when it is back). */
export function micAllowed(wanted: boolean, tabHidden: boolean): boolean {
  return wanted && !tabHidden;
}
