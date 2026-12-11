// A3: at the end of a lesson the notebook zooms out to show itself whole, above the end band
// (`bottom` screen px); the band closed, the camera goes back to the lesson.
import { useEffect, useRef } from "react";

import { ROOM_BOTTOM, ROOM_TOP, screenView, VIEW_W, type Camera, type Insets } from "@/lib/board/camera";

type Box = [number, number, number, number];

/** The view that shows the whole notebook (`height` high) above a band of `bottom` px. */
export function wholeView(height: number, screen: readonly [number, number], insets: Insets, bottom: number): Box {
  const room: Insets = { ...insets, bottom: Math.max(insets.bottom, bottom + 16) };
  // screenView keeps a margin above and below a view of the lesson: the box given is grown so
  // that, those taken off, the whole notebook is what fits
  const h = Math.max(1, height) / (1 - ROOM_TOP - ROOM_BOTTOM);
  return screenView([0, -h * ROOM_TOP, VIEW_W, h], screen, room) as Box;
}

export function useEndOverview(camera: Camera | undefined, height: number | undefined, screen: readonly [number, number], insets: Insets, bottom: number): void {
  const shown = useRef(false);
  useEffect(() => {
    if (!camera || !height || screen[0] <= 0) return;
    if (bottom > 0) {
      shown.current = true;
      camera.look(wholeView(height, screen, insets, bottom));
    } else if (shown.current) {
      shown.current = false;
      camera.backToLive();
    }
  }, [bottom, height, screen[0], screen[1]]); // eslint-disable-line react-hooks/exhaustive-deps -- the camera is read live
}
