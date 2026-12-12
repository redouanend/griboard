// A3: a drag of the computer's files, made in the page (Playwright cannot drag a real file
// from the desktop): a DataTransfer holding the file, and the events the browser would send.
import type { JSHandle, Locator, Page } from "@playwright/test";

export interface DropFile {
  name: string;
  mimeType: string;
  buffer: Buffer;
}

/** A DataTransfer with one file (or, with `text`, a text only: no file). */
export function dataTransfer(page: Page, file: DropFile | null, text = ""): Promise<JSHandle<DataTransfer>> {
  const f = file ? { name: file.name, type: file.mimeType, bytes: [...file.buffer] } : null;
  return page.evaluateHandle(({ f, text }) => {
    const dt = new DataTransfer();
    if (f) dt.items.add(new File([new Uint8Array(f.bytes)], f.name, { type: f.type }));
    if (text) dt.setData("text/plain", text);
    return dt;
  }, { f, text });
}

/** The file dragged over `target` (enter then over): the veil should show. */
export async function dragOver(target: Locator, dt: JSHandle<DataTransfer>) {
  await target.dispatchEvent("dragenter", { dataTransfer: dt, bubbles: true, cancelable: true });
  await target.dispatchEvent("dragover", { dataTransfer: dt, bubbles: true, cancelable: true });
}

/** The file dragged then dropped on `target`. */
export async function dropOn(page: Page, target: Locator, file: DropFile) {
  const dt = await dataTransfer(page, file);
  await dragOver(target, dt);
  await target.dispatchEvent("drop", { dataTransfer: dt, bubbles: true, cancelable: true });
}
