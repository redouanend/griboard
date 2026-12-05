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

  /** `holder` starts speaking: every other voice stops. Returns the release. */
  claim(holder: Holder): () => void {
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
    for (const h of this.holders) if (h !== holder) return true;
    return false;
  }

  /** Tests: nobody holds the floor. */
  reset(): void {
    this.holders.clear();
  }

  /** How many voices hold the floor (at most one). */
  get count(): number {
    return this.holders.size;
  }
}

/** One floor for the page (the lesson screen, the loader, Gribou, the tutor cards). */
export const floor = new VoiceFloor();
