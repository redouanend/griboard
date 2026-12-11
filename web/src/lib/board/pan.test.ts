// Free moves of the notebook (S08j): bounds, elastic edge, zoom around the pointer, coast,
// speed of a drag, keys and wheel.
import { describe, expect, it } from "vitest";

import { panKey } from "@/lib/lesson/keys";
import { wheelPx, wheelZoom } from "@/lib/lesson/pan";

import {
  clampView, coast, coastDistance, COAST_TAU, dragSpeed, elasticView, rubber, viewBounds, zoomOf, zoomView, ZOOM_MAX, ZOOM_MIN,
} from "./camera";
import type { Box } from "./prepared";

const H = 3000; // notebook height
const near = (a: number[], b: number[], eps = 1e-6) => a.forEach((x, i) => expect(Math.abs(x - b[i])).toBeLessThan(eps));

describe("bounds of the view", () => {
  it("keeps a full-width view inside the notebook", () => {
    expect(clampView([0, -50, 1600, 900], H)).toEqual([0, 0, 1600, 900]);
    expect(clampView([0, 9999, 1600, 900], H)).toEqual([0, 2100, 1600, 900]);
    expect(clampView([-300, 500, 1600, 900], H)).toEqual([0, 500, 1600, 900]);
  });

  it("lets a zoomed view move across, and centres a view wider than the notebook", () => {
    expect(viewBounds([0, 0, 800, 450], H).x).toEqual([0, 800]);
    expect(clampView([900, 0, 800, 450], H)[0]).toBe(800);
    const wide: Box = [0, 0, 3200, 1800]; // zoom 0.5
    expect(clampView(wide, H)[0]).toBe(-800);
    expect(clampView([0, 5000, 3200, 1800], H)[1]).toBe(1200);
    expect(clampView([0, 100, 3200, 1800], 1000)[1]).toBe(0); // taller than the notebook: top
  });

  it("resists past an edge, never further than the view's size", () => {
    expect(rubber(0, 900)).toBe(0);
    expect(rubber(100, 900)).toBeLessThan(100);
    expect(rubber(1e6, 900)).toBeLessThan(900);
    expect(rubber(200, 900)).toBeGreaterThan(rubber(100, 900));
    const v = elasticView([0, -200, 1600, 900], H);
    expect(v[1]).toBeLessThan(0);
    expect(v[1]).toBeGreaterThan(-200);
    expect(elasticView([0, 500, 1600, 900], H)).toEqual([0, 500, 1600, 900]); // inside: as is
  });
});

describe("zoom of the student", () => {
  it("keeps the point under the pointer in place", () => {
    const v: Box = [0, 1000, 1600, 900];
    const [px, py] = [400, 1300];
    const z = zoomView(v, 2, px, py);
    expect(zoomOf(z)).toBeCloseTo(2);
    // the pointer's point is at the same fraction of the view before and after
    near([(px - z[0]) / z[2], (py - z[1]) / z[3]], [(px - v[0]) / v[2], (py - v[1]) / v[3]]);
    expect(z[3] / z[2]).toBeCloseTo(900 / 1600); // 16:9 kept
  });

  it("stays between the bounds", () => {
    expect(zoomOf(zoomView([0, 0, 1600, 900], 10, 800, 450))).toBe(ZOOM_MAX);
    expect(zoomOf(zoomView([0, 0, 1600, 900], 0.01, 800, 450))).toBe(ZOOM_MIN);
    expect(ZOOM_MIN).toBe(0.3); // A2: « − » goes down to 40 % of the lesson's view (a wide screen shows more)
    expect(ZOOM_MAX).toBe(2);
  });

  it("turns the wheel into px and zoom factors", () => {
    expect(wheelPx(3, 1, 600)).toBe(48); // lines
    expect(wheelPx(1, 2, 600)).toBe(600); // pages
    expect(wheelZoom(-100)).toBeGreaterThan(1); // wheel up: zoom in
    expect(wheelZoom(100)).toBeLessThan(1);
    expect(wheelZoom(100)).toBeCloseTo(wheelZoom(1000)); // a big notch is capped
    expect(wheelZoom(100) * wheelZoom(-100)).toBeCloseTo(1);
  });
});

describe("coast after a flick", () => {
  it("slows down and stops, over about v * tau", () => {
    let vel: [number, number] = [0, 2000];
    let total = 0;
    let frames = 0;
    while ((vel[0] || vel[1]) && frames < 1000) {
      const s = coast(vel, 1 / 60);
      total += s.d[1];
      expect(Math.abs(s.vel[1])).toBeLessThan(Math.abs(vel[1]));
      vel = s.vel;
      frames++;
    }
    expect(frames).toBeLessThan(200); // a short moment (a few seconds at most)
    expect(total).toBeGreaterThan(coastDistance(2000) * 0.97);
    expect(total).toBeLessThanOrEqual(coastDistance(2000));
    expect(coastDistance(1000)).toBeCloseTo(1000 * COAST_TAU);
  });

  it("measures the hand's speed over its last 100 ms, none when it stopped", () => {
    const s: [number, number, number][] = [[0, 0, 0], [950, 0, 0], [1000, 0, 50]];
    expect(dragSpeed(s, 1000)).toEqual([0, 1000]);
    expect(dragSpeed(s, 1300)).toEqual([0, 0]);
  });
});

describe("keys of the notebook", () => {
  it("moves with arrows and pages, zooms with + and -, leaves left / right to the beats", () => {
    expect(panKey({ key: "ArrowDown" })).toEqual({ dx: 0, dy: 0.2 });
    expect(panKey({ key: "PageUp" })).toEqual({ dx: 0, dy: -0.8 });
    expect(panKey({ key: "ArrowLeft" })).toBeNull();
    expect(panKey({ key: "ArrowRight", shiftKey: true })).toEqual({ dx: 0.2, dy: 0 });
    expect(panKey({ key: "+" })?.zoom).toBeGreaterThan(1);
    expect(panKey({ key: "-" })?.zoom).toBeLessThan(1);
    expect(panKey({ key: "ArrowDown", target: { tagName: "input" } })).toBeNull();
  });
});
