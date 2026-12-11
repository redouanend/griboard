// R23: the menu of an element clicked covers neither it nor another element when a free place
// exists, the element clicked is moved out from under the controls, and the room kept above
// the answer bar includes Gribou's bubble.
import { describe, expect, it } from "vitest";

import { barRoom, bubbleRoom } from "@/lib/lesson/bar-room";

import { MENU_GAP, menuPlace, menuSpot, revealShift } from "./menu-place";
import type { Box } from "./prepared";

const meets = (a: Box, b: Box) =>
  Math.min(a[0] + a[2], b[0] + b[2]) - Math.max(a[0], b[0]) > 0 && Math.min(a[1] + a[3], b[1] + b[3]) - Math.max(a[1], b[1]) > 0;

describe("menuSpot", () => {
  const bar: [number, number] = [520, 48];
  const view: Box = [0, 0, 1600, 900];

  it("goes above the element when nothing is written there", () => {
    const frame: Box = [16, 300, 600, 80];
    expect(menuSpot(frame, bar, [], view)).toEqual([16, 300 - MENU_GAP - 48]);
  });

  it("never sits on the section title written just above: below the element then (the capture of A1)", () => {
    const title: Box = [20, 240, 390, 56]; // « 1. Le problème »
    const frame: Box = [16, 300, 600, 80]; // the statement clicked
    const at = menuSpot(frame, bar, [title], view);
    const menu: Box = [at[0], at[1], ...bar];
    expect(meets(menu, title)).toBe(false);
    expect(meets(menu, frame)).toBe(false);
    expect(at[1]).toBe(300 + 80 + MENU_GAP);
  });

  it("at a side when above and below are written, never over the element", () => {
    const frame: Box = [16, 300, 600, 80];
    const others: Box[] = [[0, 230, 700, 66], [0, 384, 700, 80]];
    const at = menuSpot(frame, bar, others, view);
    const menu: Box = [at[0], at[1], ...bar];
    expect(at[0]).toBe(16 + 600 + MENU_GAP);
    for (const o of [...others, frame]) expect(meets(menu, o)).toBe(false);
  });

  it("stays on screen: below when above is past the top of the view", () => {
    const frame: Box = [16, 20, 600, 80];
    expect(menuSpot(frame, bar, [], view)[1]).toBe(20 + 80 + MENU_GAP);
  });

  it("covering something only when no place is free, never the element itself", () => {
    const frame: Box = [16, 300, 600, 80];
    const all: Box[] = [[0, 0, 1600, 296], [0, 384, 1600, 516], [620, 0, 980, 900]];
    const { at, free } = menuPlace(frame, bar, all, view);
    expect(free).toBe(false);
    expect(meets([at[0], at[1], ...bar], frame)).toBe(false);
  });
});

describe("revealShift", () => {
  const visible: Box = [0, 0, 1600, 900];
  const zoom: Box = [30, 760, 300, 60]; // « − + Vue d'ensemble », bottom left
  const bar: Box = [580, 820, 800, 80]; // the answer bar

  it("moves the board up so that the element ends above the control under it", () => {
    const el: Box = [16, 700, 600, 110];
    const [dx, dy] = revealShift(el, visible, [zoom, bar]);
    expect(dx).toBe(0);
    expect(el[1] + el[3] - dy).toBeLessThanOrEqual(zoom[1]);
  });

  it("does nothing for an element seen whole", () => {
    expect(revealShift([16, 200, 600, 110], visible, [zoom, bar])).toEqual([0, 0]);
  });

  it("brings down an element under the top pills, its top first", () => {
    const pills: Box = [0, 0, 1600, 70];
    const [, dy] = revealShift([16, 30, 600, 110], visible, [pills]);
    expect(30 - dy).toBeGreaterThanOrEqual(70);
  });
});

describe("barRoom", () => {
  it("keeps Gribou's bubble above the open bar in the room (the « À toi » box ends above it)", () => {
    expect(barRoom(130, false, 0)).toBe(74);
    expect(barRoom(130, false, 16)).toBe(74 + bubbleRoom(16));
    expect(bubbleRoom(16)).toBeGreaterThanOrEqual(16 * 1.35 + 2 * 0.6 * 16 + 5);
    expect(barRoom(30, true, 0)).toBe(0);
  });
});
