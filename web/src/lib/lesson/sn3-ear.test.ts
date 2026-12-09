// SN3: the listening signal (the board freezes as soon as a voice is heard) and the microphone
// cut while the tab is hidden.
import { describe, expect, it, vi } from "vitest";

import type { BoardState } from "@/lib/board/state";

import { Ear, EAR_MS, heldBoard, micAllowed } from "./ear";

const board = (n: number, draw: number) => ({ board: n, els: [{ id: "t", draw }] }) as unknown as BoardState;

describe("the listening signal (SN3)", () => {
  it("is on at the first voice, off a moment after the last one", () => {
    vi.useFakeTimers();
    const seen: boolean[] = [];
    const ear = new Ear((on) => seen.push(on));
    ear.heard();
    expect(seen).toEqual([true]); // at once, before any transcript
    vi.advanceTimersByTime(EAR_MS - 100);
    ear.heard(); // still speaking: stays on, told once
    vi.advanceTimersByTime(EAR_MS - 100);
    expect(seen).toEqual([true]);
    vi.advanceTimersByTime(200);
    expect(seen).toEqual([true, false]); // a noise, an echo: the lesson shows again
    ear.heard();
    ear.stop();
    ear.stop();
    expect(seen).toEqual([true, false, true, false]);
    vi.advanceTimersByTime(EAR_MS * 2);
    expect(seen).toHaveLength(4);
    vi.useRealTimers();
  });

  it("freezes the writing on the board of the moment the voice was heard", () => {
    const heard = board(1, 0.4);
    expect(heldBoard(board(1, 0.9), heard)).toBe(heard); // the pen did not move
    const now = board(1, 0.9);
    expect(heldBoard(now, null)).toBe(now);
    const next = board(2, 0.1);
    expect(heldBoard(next, heard)).toBe(next); // another board: never an old page
  });
});

describe("the microphone and a hidden tab (SN3)", () => {
  it("is cut while the tab is hidden and opens again by itself", () => {
    expect(micAllowed(true, false)).toBe(true);
    expect(micAllowed(true, true)).toBe(false); // hidden: cut (the lesson goes on)
    expect(micAllowed(true, false)).toBe(true); // back: the listening is wanted again
    expect(micAllowed(false, false)).toBe(false); // cut by the student: stays cut
  });
});
