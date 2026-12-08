import { describe, expect, it, vi } from "vitest";

import { onAway, pageHidden } from "./away";
import { FeltSound } from "./felt";

function fakeDoc() {
  const doc = new EventTarget() as EventTarget & { visibilityState: DocumentVisibilityState };
  doc.visibilityState = "visible";
  return doc;
}

describe("away", () => {
  it("onAway fires when the page is left; a hidden tab is not a page left (S13zf)", () => {
    const doc = fakeDoc();
    const win = new EventTarget();
    const away = vi.fn();
    const off = onAway(away, win as never);
    doc.visibilityState = "hidden";
    doc.dispatchEvent(new Event("visibilitychange"));
    expect(away).toHaveBeenCalledTimes(0);
    win.dispatchEvent(new Event("pagehide"));
    expect(away).toHaveBeenCalledTimes(1);
    off();
    win.dispatchEvent(new Event("pagehide"));
    expect(away).toHaveBeenCalledTimes(1);
  });

  it("pageHidden reads the visibility", () => {
    expect(pageHidden({ visibilityState: "hidden" })).toBe(true);
    expect(pageHidden({ visibilityState: "visible" })).toBe(false);
    expect(pageHidden(undefined)).toBe(false);
  });
});

describe("FeltSound.stop (S13e)", () => {
  it("silences and suspends the audio, which comes back with unlock", () => {
    const ramps: number[] = [];
    const node = () => ({ connect: vi.fn(function (this: unknown, n: unknown) { return n; }), disconnect: vi.fn() });
    const ctx = {
      state: "running" as AudioContextState, currentTime: 0, sampleRate: 8000,
      suspend: vi.fn(function (this: { state: string }) { this.state = "suspended"; return Promise.resolve(); }),
      resume: vi.fn(function (this: { state: string }) { this.state = "running"; return Promise.resolve(); }),
      close: vi.fn(() => Promise.resolve()),
      destination: {},
      createBuffer: () => ({ getChannelData: () => new Float32Array(16) }),
      createBufferSource: () => ({ ...node(), start: vi.fn() }),
      createBiquadFilter: () => ({ ...node(), frequency: { value: 0 }, Q: { value: 0 } }),
      createGain: () => ({ ...node(), gain: { value: 0, cancelScheduledValues: vi.fn(), setTargetAtTime: (v: number) => ramps.push(v) } }),
      createOscillator: () => ({ ...node(), frequency: { value: 0 }, start: vi.fn() }),
    };
    const g = globalThis as unknown as { AudioContext?: unknown };
    const before = g.AudioContext;
    g.AudioContext = function () { return ctx; } as unknown;
    try {
      const felt = new FeltSound();
      felt.unlock();
      felt.set(0.5);
      felt.stop();
      expect(ramps.at(-1)).toBe(0);
      expect(ctx.suspend).toHaveBeenCalled();
      felt.unlock();
      expect(ctx.resume).toHaveBeenCalled();
    } finally {
      g.AudioContext = before;
    }
  });
});
