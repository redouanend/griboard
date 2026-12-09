// SN3: the small arrow of an annotation, from its text to the element it annotates.
import { describe, expect, it } from "vitest";

import { ANNOTATE_GAP, annotationArrow } from "./marks";
import type { Box } from "./prepared";

const ends = (d: string) => {
  const n = d.match(/-?\d+(\.\d+)?/g)!.map(Number);
  return { a: [n[0], n[1]], b: [n[n.length - 2], n[n.length - 1]] };
};
const target: Box = [100, 100, 120, 50];

describe("the arrow of an annotation (SN3)", () => {
  it("goes from the text to its target, in the room left between them", () => {
    const right = annotationArrow([100 + 120 + ANNOTATE_GAP, 110, 90, 30], target, 1)!;
    const { a, b } = ends(right.shaft);
    expect(a[0]).toBeGreaterThan(b[0]); // from the right, towards the target
    expect(b[0]).toBeGreaterThan(100 + 120);
    expect(a[0]).toBeLessThan(100 + 120 + ANNOTATE_GAP);
    expect(b[1]).toBeGreaterThanOrEqual(100);
    expect(b[1]).toBeLessThanOrEqual(150);
    expect(right.head).toContain(`L${b[0]} ${b[1]}`); // the head ends on the tip

    const below = ends(annotationArrow([110, 150 + ANNOTATE_GAP, 80, 30], target, 1)!.shaft);
    expect(below.a[1]).toBeGreaterThan(below.b[1]);
    expect(below.b[1]).toBeGreaterThan(150);
    const left = ends(annotationArrow([100 - ANNOTATE_GAP - 60, 110, 60, 30], target, 1)!.shaft);
    expect(left.a[0]).toBeLessThan(left.b[0]);
    expect(left.b[0]).toBeLessThan(100);
  });

  it("draws nothing when the text touches or covers its target", () => {
    expect(annotationArrow([100 + 120 + 16, 110, 90, 30], target, 1)).toBeNull(); // no room
    expect(annotationArrow([120, 110, 40, 20], target, 1)).toBeNull(); // inside
  });

  it("is the same at each render", () => {
    const from: Box = [300, 110, 90, 30];
    expect(annotationArrow(from, target, 7)).toEqual(annotationArrow(from, target, 7));
  });
});
