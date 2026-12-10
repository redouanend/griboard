"use client";
// S14e: the shelf « Mes tableaux » of the home page: floating on the left, away from the edge,
// one notebook per lesson (the most recent ones), « Tout voir » for the big page. It folds into
// one icon; folded or not is kept in the browser. No lesson yet: no shelf.
import Link from "next/link";
import { useEffect, useState } from "react";

import { SHELF_KEY } from "@/lib/tableaux/store";
import { useBoards } from "@/lib/tableaux/useBoards";

import { Notebook } from "./Notebook";
import "./tableaux.css";

/** The notebooks shown on the shelf (the big page has them all). */
export const SHELF_BOOKS = 5;
// below this width the open shelf would cover the title: it starts folded
const WIDE = "(min-width: 1100px)";

export function Shelf() {
  const boards = useBoards();
  const [open, setOpen] = useState<boolean | null>(null);
  // R11 (feedback 76): a narrow window never shows the shelf open by itself (it covered the left
  // of the title), even when it was left open on a large screen; a click opens it there anyway
  const [wide, setWide] = useState(true);
  const [narrowOpen, setNarrowOpen] = useState(false);
  useEffect(() => {
    const media = window.matchMedia(WIDE);
    const seen = () => {
      setWide(media.matches);
      if (!media.matches) setNarrowOpen(false);
    };
    void Promise.resolve().then(() => {
      let kept: string | null = null;
      try {
        kept = window.localStorage.getItem(SHELF_KEY);
      } catch {
        // storage refused: the default
      }
      seen();
      setOpen(kept === "1" ? true : kept === "0" ? false : media.matches);
    });
    media.addEventListener("change", seen);
    return () => media.removeEventListener("change", seen);
  }, []);
  const fold = (next: boolean) => {
    if (!wide) return setNarrowOpen(next); // the choice of a large screen stays as it was
    setOpen(next);
    try {
      window.localStorage.setItem(SHELF_KEY, next ? "1" : "0");
    } catch {
      // not kept
    }
  };
  if (!boards?.length || open === null) return null;
  if (wide ? !open : !narrowOpen) {
    return (
      <button type="button" className="shelf-icon" data-testid="shelf-icon" data-visite="tableaux" data-action="shelf-open" aria-label="Ouvrir Mes tableaux" aria-expanded="false" title="Mes tableaux" onClick={() => fold(true)}>
        <svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <rect x="4" y="4" width="4.5" height="16" rx="1" />
          <rect x="10" y="4" width="4.5" height="16" rx="1" />
          <path d="M16.6 6.2 L20.4 5.2 L23 18.6 L19.2 19.6 Z" transform="translate(-1.6 0)" />
        </svg>
      </button>
    );
  }
  return (
    <nav className="shelf" aria-label="Mes tableaux" data-testid="shelf" data-visite="tableaux">
      <div className="shelf-head">
        <span>Mes tableaux</span>
        <button type="button" data-action="shelf-fold" aria-label="Replier Mes tableaux" aria-expanded="true" onClick={() => fold(false)}>
          ‹
        </button>
      </div>
      {boards.slice(0, SHELF_BOOKS).map((b) => (
        <Notebook key={b.id} board={b} className="shelf-book">
          <span className="shelf-book-title">{b.title}</span>
          {b.state === "expiree" && <span className="shelf-book-gone">plus disponible</span>}
        </Notebook>
      ))}
      <Link className="shelf-all" href="/tableaux" data-action="shelf-all">
        Tout voir
      </Link>
    </nav>
  );
}
