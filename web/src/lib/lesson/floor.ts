// S13r: never two voices at once. Every voice of the application (the step's voice, a
// relance or « D'accord… », the answer to an intervention, Gribou, the opening phrases) takes
// the floor before it plays: a new voice stops the one playing (its promise resolves), and
// the step's voice never starts while another voice holds the floor (it waits, then goes on).
// The felt-tip noise is not a voice: it never takes the floor.

export interface Holder {
  stop: () => void;
}

export class VoiceFloor {
  private holders = new Set<Holder>();
  private student = false;

  /** S13u: the student speaks (words recognised, not an echo): every voice stops at once and
   * none starts (a phrase is stopped as soon as it claims, the step's voice waits) until the
   * student is done. Never a voice over the student. */
  studentSpeaks(on: boolean): void {
    this.student = on;
    if (!on) return;
    for (const h of [...this.holders]) {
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

  /** `holder` starts speaking: every other voice stops. Returns the release. */
  claim(holder: Holder): () => void {
    if (this.student) {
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
    return () => {
      this.holders.delete(holder);
    };
  }

  /** Another voice than `holder` holds the floor. */
  busy(holder?: Holder): boolean {
    if (this.student) return true;
    for (const h of this.holders) if (h !== holder) return true;
    return false;
  }

  /** Tests: nobody holds the floor. */
  reset(): void {
    this.holders.clear();
    this.student = false;
  }

  /** How many voices hold the floor (at most one). */
  get count(): number {
    return this.holders.size;
  }
}

/** One floor for the page (the lesson screen, the loader, Gribou, the tutor cards). */
export const floor = new VoiceFloor();
