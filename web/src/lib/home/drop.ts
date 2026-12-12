// A3: a document dragged anywhere on the home page is taken (as on Claude). Only a drag that
// carries files (`dataTransfer.types` holds "Files") opens the veil: a text, a link or a drag
// inside the page (the shelf « Mes tableaux »…) does nothing. The enters and leaves are
// counted (every child element fires its own pair), so the veil does not blink; it goes when
// the file leaves the window, when it is dropped, or on Escape.

type Types = ArrayLike<string> | Iterable<string> | null | undefined;

/** True when the drag carries files from the computer (not a text, a link, an element). */
export function carriesFiles(types: Types): boolean {
  if (!types) return false;
  return Array.from(types as ArrayLike<string>).includes("Files");
}

export type DropStep = "enter" | "leave" | "drop" | "escape";

/** The count of nested enters after a step; the veil is shown while it is above 0. */
export function dropDepth(depth: number, step: DropStep): number {
  if (step === "enter") return depth + 1;
  if (step === "leave") return Math.max(0, depth - 1);
  return 0; // dropped, Escape
}

export interface DropHandlers {
  /** The veil is shown (true) or hidden (false); called on changes only. */
  shown: (on: boolean) => void;
  /** The first file dropped (the others are ignored, as with the « Fichier » button). */
  file: (f: File) => void;
}

interface DragLike extends Event {
  dataTransfer?: { types?: Types; files?: ArrayLike<File> | null; dropEffect?: string } | null;
  key?: string;
}

/** Watches the drags of files over `win` (the window); returns the function that stops it. */
export function watchFileDrops(handlers: DropHandlers, win: EventTarget = window): () => void {
  let depth = 0;
  let on = false;
  const set = (next: number) => {
    depth = next;
    if (on !== depth > 0) {
      on = depth > 0;
      handlers.shown(on);
    }
  };
  const files = (e: DragLike) => carriesFiles(e.dataTransfer?.types);

  const enter = (e: Event) => {
    if (!files(e as DragLike)) return;
    e.preventDefault();
    set(dropDepth(depth, "enter"));
  };
  const over = (e: Event) => {
    const d = e as DragLike;
    if (!files(d)) return;
    e.preventDefault(); // lets the drop happen here (not the browser opening the file)
    if (d.dataTransfer) d.dataTransfer.dropEffect = "copy";
  };
  const leave = (e: Event) => {
    const d = e as DragLike;
    if (!files(d)) return;
    // the count only (Safari gives no relatedTarget): back at 0, the file has left the window
    set(dropDepth(depth, "leave"));
  };
  const drop = (e: Event) => {
    const d = e as DragLike;
    if (!files(d)) return;
    e.preventDefault();
    set(dropDepth(depth, "drop"));
    const f = d.dataTransfer?.files?.[0];
    if (f) handlers.file(f);
  };
  const key = (e: Event) => {
    if ((e as DragLike).key === "Escape" && on) set(dropDepth(depth, "escape"));
  };

  win.addEventListener("dragenter", enter);
  win.addEventListener("dragover", over);
  win.addEventListener("dragleave", leave);
  win.addEventListener("drop", drop);
  win.addEventListener("keydown", key);
  return () => {
    win.removeEventListener("dragenter", enter);
    win.removeEventListener("dragover", over);
    win.removeEventListener("dragleave", leave);
    win.removeEventListener("drop", drop);
    win.removeEventListener("keydown", key);
  };
}
