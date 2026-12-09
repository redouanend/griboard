"use client";
// S14e: the boards of the student, read after the first render. B0a: from the server once
// signed in (lib/compte/boards.ts), read again when the account changes.
import { useEffect, useState } from "react";

import { onMe } from "@/lib/compte/account";
import { boardStore } from "@/lib/compte/boards";

import type { SavedBoard } from "./store";

/** `null` until read. */
export function useBoards(): SavedBoard[] | null {
  const [boards, setBoards] = useState<SavedBoard[] | null>(null);
  useEffect(() => {
    let on = true;
    const read = () => {
      void boardStore().then((store) => store.list()).then((list) => {
        if (on) setBoards(list);
      });
    };
    read();
    const off = onMe(read);
    return () => {
      on = false;
      off();
    };
  }, []);
  return boards;
}
