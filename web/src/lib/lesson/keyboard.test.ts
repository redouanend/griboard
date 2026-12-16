import { describe, expect, it } from "vitest";

import { keyboardInset } from "./keyboard";

describe("MOB1: keyboardInset", () => {
  it("is the layout viewport hidden below the visual one", () => {
    expect(keyboardInset(844, 514, 0)).toBe(330);
    expect(keyboardInset(844, 514, 30)).toBe(300);
  });
  it("is 0 with no keyboard, or for a browser bar that moves", () => {
    expect(keyboardInset(844, 844, 0)).toBe(0);
    expect(keyboardInset(844, 790, 0)).toBe(0);
  });
});
