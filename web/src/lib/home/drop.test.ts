// A3: a document dragged anywhere on the home page (no browser: a plain EventTarget).
import { describe, expect, it, vi } from "vitest";

import { carriesFiles, dropDepth, watchFileDrops } from "./drop";

const file = { name: "cours.pdf" } as File;

function drag(type: string, types: string[], extra: Record<string, unknown> = {}) {
  const e = new Event(type, { cancelable: true });
  Object.assign(e, { dataTransfer: { types, files: types.includes("Files") ? [file] : [], dropEffect: "none" }, ...extra });
  return e;
}

describe("A3: drag a document anywhere on the home page", () => {
  it("only a drag of files from the computer counts", () => {
    expect(carriesFiles(["Files"])).toBe(true);
    expect(carriesFiles(["application/x-moz-file", "Files"])).toBe(true);
    expect(carriesFiles(["text/plain"])).toBe(false);
    expect(carriesFiles(["text/uri-list", "text/plain"])).toBe(false); // a link
    expect(carriesFiles([])).toBe(false);
    expect(carriesFiles(null)).toBe(false);
  });

  it("the count of enters and leaves", () => {
    expect(dropDepth(0, "enter")).toBe(1);
    expect(dropDepth(2, "leave")).toBe(1);
    expect(dropDepth(0, "leave")).toBe(0);
    expect(dropDepth(3, "drop")).toBe(0);
    expect(dropDepth(3, "escape")).toBe(0);
  });

  it("the veil holds while moving between the elements (no blinking), goes when the file leaves the window", () => {
    const win = new EventTarget();
    const shown = vi.fn();
    const off = watchFileDrops({ shown, file: vi.fn() }, win);
    win.dispatchEvent(drag("dragenter", ["Files"])); // the page
    win.dispatchEvent(drag("dragenter", ["Files"])); // the title
    win.dispatchEvent(drag("dragleave", ["Files"])); // the page left for the title
    win.dispatchEvent(drag("dragenter", ["Files"])); // the field
    win.dispatchEvent(drag("dragleave", ["Files"]));
    expect(shown.mock.calls).toEqual([[true]]);
    win.dispatchEvent(drag("dragleave", ["Files"])); // the page left: out of the window
    expect(shown.mock.calls).toEqual([[true], [false]]);
    off();
  });

  it("the drop takes the first file and lets the page keep it (not the browser)", () => {
    const win = new EventTarget();
    const shown = vi.fn();
    const take = vi.fn();
    watchFileDrops({ shown, file: take }, win);
    const over = drag("dragover", ["Files"]);
    win.dispatchEvent(drag("dragenter", ["Files"]));
    win.dispatchEvent(over);
    expect(over.defaultPrevented).toBe(true);
    const drop = drag("drop", ["Files"]);
    win.dispatchEvent(drop);
    expect(drop.defaultPrevented).toBe(true);
    expect(take).toHaveBeenCalledWith(file);
    expect(shown.mock.calls).toEqual([[true], [false]]);
  });

  it("a text, a link or a drag inside the page: no veil, nothing taken, the default kept", () => {
    const win = new EventTarget();
    const shown = vi.fn();
    const take = vi.fn();
    watchFileDrops({ shown, file: take }, win);
    for (const types of [["text/plain"], ["text/uri-list", "text/plain"], ["application/x-griboard"]]) {
      const enter = drag("dragenter", types);
      win.dispatchEvent(enter);
      const drop = drag("drop", types);
      win.dispatchEvent(drop);
      expect(enter.defaultPrevented).toBe(false);
      expect(drop.defaultPrevented).toBe(false);
    }
    expect(shown).not.toHaveBeenCalled();
    expect(take).not.toHaveBeenCalled();
  });

  it("Escape hides the veil; stopped, nothing is watched", () => {
    const win = new EventTarget();
    const shown = vi.fn();
    const off = watchFileDrops({ shown, file: vi.fn() }, win);
    win.dispatchEvent(drag("dragenter", ["Files"]));
    win.dispatchEvent(Object.assign(new Event("keydown"), { key: "Escape" }));
    expect(shown.mock.calls).toEqual([[true], [false]]);
    off();
    win.dispatchEvent(drag("dragenter", ["Files"]));
    expect(shown).toHaveBeenCalledTimes(2);
  });
});
