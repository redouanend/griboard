import { describe, expect, it } from "vitest";

import { BOARD_GONE } from "@/lib/tableaux/store";

import { NEW_LESSON, RESUME_BOARD, goneChoices, resumeBoardHref } from "./gone";

describe("R20: a lesson really gone", () => {
  it("keeps the words « elle a expiré » for a lesson really gone", () => {
    expect(BOARD_GONE).toContain("elle a expiré");
  });

  it("offers to replay the board kept in this browser beside « Nouvelle leçon »", () => {
    const out = goneChoices("abc123", true, "https://griboard.fr/lecon/nouvelle?mode=notion&q=x&session=abc123");
    expect(out.map((c) => c.label)).toEqual([RESUME_BOARD, NEW_LESSON]);
    expect(out[0].action).toBe("resume-board");
    expect(out[0].href).toBe("/lecon/nouvelle?mode=notion&q=x&session=abc123");
    expect(out[1].href).toBe("/lecon/nouvelle");
  });

  it("offers only « Nouvelle leçon » without a board kept here", () => {
    expect(goneChoices("abc123", false, "/lecon/nouvelle?session=abc123").map((c) => c.action)).toEqual(["new-lesson"]);
    expect(goneChoices("", true, "/lecon/nouvelle").map((c) => c.action)).toEqual(["new-lesson"]);
  });

  it("puts the lesson in the address when it was not there", () => {
    expect(resumeBoardHref("zz9", "/lecon/nouvelle?mode=exercise")).toBe("/lecon/nouvelle?mode=exercise&session=zz9");
    expect(resumeBoardHref("zz9", "/lecon/nouvelle?session=old")).toBe("/lecon/nouvelle?session=zz9");
  });
});
