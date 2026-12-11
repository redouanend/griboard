// B1: the board the lesson can give to « Télécharger » (the lesson's menu and the end of the
// lesson, A3). The lesson screen says how to draw its board whole (no camera); the download
// draws it off screen only when asked.
import type { ReactElement } from "react";

export interface BoardSource {
  title: string;
  render: () => ReactElement; // the board drawn whole, light paper
  blocks: [number, number][]; // [top, bottom] of the blocks of the notebook (page cuts)
  paper: string;
}

let current: BoardSource | null = null;

export function setBoardSource(source: BoardSource | null): void {
  current = source;
}

export function boardSource(): BoardSource | null {
  return current;
}
