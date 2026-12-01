// Aside lists (S08i): the item of the section in progress is highlighted, the finished ones ticked.
import { describe, expect, it } from "vitest";

import { asideMarks } from "./state";

describe("aside list progress", () => {
  it("highlights the item of the same rank as the section in progress", () => {
    expect(asideMarks({ current: -1, p: 1, ended: false }, 3)).toEqual({ ticks: [], current: null });
    expect(asideMarks({ current: 0, p: 1, ended: false }, 3)).toEqual({ ticks: [], current: 0 });
  });

  it("ticks the finished sections, the last tick traced with the next title", () => {
    expect(asideMarks({ current: 2, p: 0.5, ended: false }, 3)).toEqual({ ticks: [1, 0.5], current: 2 });
    expect(asideMarks({ current: 2, p: 1, ended: true }, 3)).toEqual({ ticks: [1, 1, 1], current: null });
  });

  it("shows nothing for a section with no item of its rank", () => {
    expect(asideMarks({ current: 4, p: 1, ended: false }, 3)).toEqual({ ticks: [1, 1, 1], current: null });
  });
});
