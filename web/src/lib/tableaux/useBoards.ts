"use client";
// S14e: the boards of the student, read after the first render (the storage of the browser).
import { useEffect, useState } from "react";

import { localBoards, type SavedBoard } from "./store";

/** `null` until read. */
export function useBoards(): SavedBoard[] | null {
  const [boards, setBoards] = useState<SavedBoard[] | null>(null);
  useEffect(() => {
    let on = true;
    void localBoards(window.localStorage).list().then((list) => {
      if (on) setBoards(list);
    });
    return () => {
      on = false;
    };
  }, []);
  return boards;
}
