// S14e: one notebook of « Mes tableaux »: the colour of its subject, its title handwritten
// (Caveat). A click opens the lesson again (S11g); a lesson the API no longer has is not a link.
import Link from "next/link";
import type { CSSProperties, ReactNode } from "react";

import { BOARD_GONE, boardHref, type SavedBoard } from "@/lib/tableaux/store";
import { subjectLook } from "@/lib/tableaux/subject";

export function Notebook({ board, className, children }: { board: SavedBoard; className: string; children: ReactNode }) {
  const look = subjectLook(board.subject);
  const style = { "--cover": look.paper, "--spine": look.ink } as CSSProperties;
  const shared = { className, style, "data-board": board.id, "data-subject": board.subject, "data-state": board.state };
  if (board.state === "expiree") {
    return (
      <div {...shared} title={BOARD_GONE} aria-disabled="true">
        {children}
      </div>
    );
  }
  return (
    <Link {...shared} href={boardHref(board)} prefetch={false}>
      {children}
    </Link>
  );
}
