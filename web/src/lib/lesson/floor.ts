// S13r: never two voices at once. Every voice of the application (the step's voice, a
// relance or « D'accord… », the answer to an intervention, Gribou, the opening phrases) takes
// the floor before it plays: a new voice stops the one playing (its promise resolves), and
// the step's voice never starts while another voice holds the floor (it waits, then goes on).
// The felt-tip noise is not a voice: it never takes the floor.

export interface Holder {
  stop: () => void;
  /** R32: the voice still plays (or is starting). A holder whose sound was paused or ended
   * without its end being seen (paused by the browser) no longer holds the floor: before, it
   * held it for ever and every beat of the steps went on without sound. */
  live?: () => boolean;
}

/** R32: how long a phrase may take to start playing (loading) before it is taken as gone. */
export const START_GRACE_MS = 4000;

/** R32 (R2 G2): a sound that plays without moving this long (the network stalled, no `ended`
 * nor `error`) is taken as gone. */
export const STALL_MS = 4000;

/** R32: `live` for a phrase played by `audio` since `since` (performance.now()): not ended,
 * playing (or still starting), and its time moved in the last STALL_MS. */
export function playing(audio: { paused: boolean; ended: boolean; currentTime?: number }, since: number, now: () => number = () => performance.now()): () => boolean {
  let last = audio.currentTime ?? 0;
  let moved = since;
  return () => {
    const t = now();
    const at = audio.currentTime ?? 0;
    if (at !== last) {
      last = at;
      moved = t;
    }
    if (audio.ended) return false;
    if (audio.paused) return t - since < START_GRACE_MS;
    if (audio.currentTime === undefined) return true; // no time to watch
    return t - moved < Math.max(STALL_MS, START_GRACE_MS);
  };
}

export class VoiceFloor {
  private holders = new Set<Holder>();
  private student = false;
  // R15 (retour 85): while the card of the tutors is open, only its voices (`card` holders) may
  // speak: every other voice is stopped as soon as it claims (as when the student speaks), and
  // the step's voice waits; the student speaking never cuts the voice of the card either
  private cards = 0;
  private cardHolders = new WeakSet<Holder>();

  /** R15: the card of the tutors opens (true) or closes (false). */
  cardOpen(on: boolean): void {
    this.cards = Math.max(0, this.cards + (on ? 1 : -1));
    if (!on) return;
    for (const h of [...this.holders]) {
      if (this.cardHolders.has(h)) continue;
      this.holders.delete(h);
      try {
        h.stop();
      } catch {
        /* a voice already gone */
      }
    }
  }

  get cardShown(): boolean {
    return this.cards > 0;
  }

  /** R15: `holder` is a voice of the card of the tutors (its preview). */
  markCard(holder: Holder): Holder {
    this.cardHolders.add(holder);
    return holder;
  }

  /** S13u: the student speaks (words recognised, not an echo): every voice stops at once and
   * none starts (a phrase is stopped as soon as it claims, the step's voice waits) until the
   * student is done. Never a voice over the student. */
  studentSpeaks(on: boolean): void {
    this.student = on;
    if (!on) return;
    for (const h of [...this.holders]) {
      if (this.cardHolders.has(h)) continue; // R15: the card's preview is not the lesson's
      this.holders.delete(h);
      try {
        h.stop();
      } catch {
        /* a voice already gone */
      }
    }
  }

  get studentSpeaking(): boolean {
    return this.student;
  }

  /** R32: the holders whose voice is gone (paused or ended unseen) are let go. */
  private prune(): void {
    for (const h of [...this.holders]) {
      let alive = true;
      try {
        alive = h.live ? h.live() : true;
      } catch {
        alive = false;
      }
      if (alive) continue;
      this.holders.delete(h);
      this.dropped += 1;
      try {
        h.stop(); // its promise resolves: nothing waits for it any more
      } catch {
        /* gone */
      }
    }
  }

  // R32 (R2 G2): while a voice holds the floor, it is looked at each second: a phrase whose
  // sound stalled or was paused unseen lets go even when nothing else asks for the floor
  private timer: ReturnType<typeof setInterval> | undefined;
  private watch(): void {
    if (this.timer !== undefined || typeof setInterval === "undefined") return;
    this.timer = setInterval(() => {
      this.prune();
      if (!this.holders.size) {
        clearInterval(this.timer);
        this.timer = undefined;
      }
    }, 1000);
  }

  /** R32: how many holders were let go because their voice was gone (journal, tests). */
  dropped = 0;

  /** `holder` starts speaking: every other voice stops. Returns the release. */
  claim(holder: Holder): () => void {
    const card = this.cardHolders.has(holder);
    if ((this.student && !card) || (this.cards > 0 && !card)) {
      // stopped right after its start (the caller sets the source and plays first)
      queueMicrotask(() => {
        try {
          holder.stop();
        } catch {
          /* gone */
        }
      });
      return () => undefined;
    }
    for (const h of [...this.holders]) {
      if (h === holder) continue;
      this.holders.delete(h);
      try {
        h.stop();
      } catch {
        /* a voice already gone */
      }
    }
    this.holders.add(holder);
    this.watch();
    return () => {
      this.holders.delete(holder);
    };
  }

  /** Another voice than `holder` holds the floor. */
  busy(holder?: Holder): boolean {
    this.prune();
    const card = !!holder && this.cardHolders.has(holder);
    if ((this.student || this.cards > 0) && !card) return true;
    for (const h of this.holders) if (h !== holder) return true;
    return false;
  }

  /** Tests: nobody holds the floor. */
  reset(): void {
    this.holders.clear();
    this.student = false;
    this.cards = 0;
    this.dropped = 0;
    clearInterval(this.timer);
    this.timer = undefined;
  }

  /** How many voices hold the floor (at most one). */
  get count(): number {
    return this.holders.size;
  }
}

/** One floor for the page (the lesson screen, the loader, Gribou, the tutor cards). */
export const floor = new VoiceFloor();
