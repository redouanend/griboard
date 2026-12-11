"use client";
// B2 (DECISIONS 11/12 03 h 10): « Partager le replay » of a board, from the end of a lesson (A3)
// and from « Mes tableaux ». A small window on our cream paper: « Inclure mes questions »
// (unticked: only the tutor's answers stay), then the link, « Copier le lien » and « Arrêter le
// partage ». The lesson comes from the copy kept in this browser (lib/lesson/revisit.ts); the
// preview is the board drawn whole off screen when the lesson is open (B1's export).
import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";

import { withWholeBoard } from "@/components/export/BoardDownload";
import { rasterize, standaloneSvg } from "@/lib/export/board-export";
import { boardSource } from "@/lib/export/source";
import { loadKept } from "@/lib/lesson/live";
import { loadLesson } from "@/lib/lesson/revisit";
import { loadSettings } from "@/lib/lesson/settings";
import { myReplays, questionsOf, replayUrl, shareBody, shareReplay, stopReplay, type ReplayLink } from "@/lib/replay/replay";

import "../export/export.css";
import "./replay.css";

const PREVIEW_W = 1200;
const PREVIEW_H = 630;

/** The top of the board as a 1200 × 630 JPEG (base64), "" when the board is not on screen. */
async function previewOfBoard(): Promise<string> {
  const source = boardSource();
  if (!source) return "";
  try {
    return await withWholeBoard(source.render, async (svg) => {
      const { markup, w, h } = await standaloneSvg(svg);
      const scale = PREVIEW_W / w;
      const canvas = await rasterize(markup, w, Math.min(h, PREVIEW_H / scale), scale, source.paper);
      const out = document.createElement("canvas");
      out.width = PREVIEW_W;
      out.height = PREVIEW_H;
      const ctx = out.getContext("2d");
      if (!ctx) return "";
      ctx.fillStyle = source.paper;
      ctx.fillRect(0, 0, PREVIEW_W, PREVIEW_H);
      ctx.drawImage(canvas, 0, 0);
      return out.toDataURL("image/jpeg", 0.82).split(",", 2)[1] ?? "";
    });
  } catch {
    return ""; // no preview: the link is made all the same
  }
}

export function ShareReplayButton({ boardId, className, label = "Partager le replay", icon, testid = "replay-open", onLink }: {
  boardId: string;
  className: string;
  label?: string;
  icon?: string;
  testid?: string;
  onLink?: (link: ReplayLink | null) => void;
}) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" className={className} data-action="replay-open" data-testid={testid} onClick={() => setOpen(true)}>
        {icon && <span aria-hidden="true">{icon}</span>}{label}
      </button>
      {open && typeof document !== "undefined" && createPortal(<ShareReplayDialog boardId={boardId} onLink={onLink} onClose={() => setOpen(false)} />, document.body)}
    </>
  );
}

export function ShareReplayDialog({ boardId, onClose, onLink }: { boardId: string; onClose: () => void; onLink?: (link: ReplayLink | null) => void }) {
  const [link, setLink] = useState<ReplayLink | null | undefined>(undefined); // undefined: being read
  const [withQuestions, setWithQuestions] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);
  const [kept] = useState(() => (typeof window === "undefined" ? null : loadLesson(window.localStorage, boardId)));
  const [questions] = useState(() => (typeof window === "undefined" ? [] : questionsOf(loadKept(window.localStorage, boardId).events)));
  const close = useRef(onClose);
  useEffect(() => {
    close.current = onClose;
  });
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        close.current();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);
  useEffect(() => {
    let on = true;
    void myReplays().then((all) => {
      if (!on) return;
      const mine = all[boardId] ?? null;
      setLink(mine);
      if (mine) setWithQuestions(mine.questions);
    });
    return () => {
      on = false;
    };
  }, [boardId]);
  const url = link ? replayUrl(window.location.origin, link.token) : "";
  const tell = (l: ReplayLink | null) => {
    setLink(l);
    onLink?.(l);
  };
  const create = async () => {
    if (!kept) return;
    setBusy(true);
    setError("");
    const preview = await previewOfBoard();
    const tutor = loadSettings(window.localStorage).tutor;
    const out = await shareReplay(boardId, shareBody(kept, { withQuestions, questions, tutor, preview }));
    setBusy(false);
    if ("error" in out) setError(out.error);
    else tell(out);
  };
  const stop = async () => {
    setBusy(true);
    setError("");
    const ok = await stopReplay(boardId);
    setBusy(false);
    if (ok) tell(null);
    else setError("Le partage n'a pas pu être arrêté : réessaie.");
  };
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
    } catch {
      setError("Copie impossible ici : sélectionne le lien et copie-le.");
    }
  };
  return (
    <div className="export-backdrop" onClick={(e) => { if (e.target === e.currentTarget && !busy) onClose(); }}>
      <div className="export-card replay-card" role="dialog" aria-modal="true" aria-labelledby="replay-title" data-testid="replay-dialog">
        <button type="button" className="export-close" aria-label="Fermer" onClick={onClose}>×</button>
        <h2 id="replay-title">Partager ton replay</h2>
        <p className="export-lead">
          Un lien rejoue ton tableau avec la voix du tuteur, sans compte. Ton prénom et ton document n&apos;y sont jamais.
        </p>
        {!kept && !link && link !== undefined && (
          <p className="export-error" role="alert" data-testid="replay-no-copy">
            Ce tableau n&apos;est pas gardé sur cet appareil : ouvre-le sur l&apos;appareil où tu l&apos;as fait pour le partager.
          </p>
        )}
        {(kept || link) && (
          <label className="replay-check">
            <input type="checkbox" data-testid="replay-questions" checked={withQuestions} disabled={busy || !kept}
              onChange={(e) => setWithQuestions(e.target.checked)} />
            <span>
              Inclure mes questions
              <small>{questions.length ? ` (${questions.length})` : " (tu n'en as pas posé)"} : sinon, seules les réponses du tuteur restent.</small>
            </span>
          </label>
        )}
        {link && (
          <div className="replay-link" data-testid="replay-link">
            <input readOnly value={url} aria-label="Lien du replay" onFocus={(e) => e.currentTarget.select()} />
          </div>
        )}
        {busy && <p className="export-progress" role="status">Je prépare ton replay…</p>}
        {error && <p className="export-error" role="alert" data-testid="replay-error">{error}</p>}
        <div className="export-actions">
          {link ? (
            <>
              <button type="button" className="export-go" data-action="replay-copy" disabled={busy} onClick={() => void copy()}>
                {copied ? "Lien copié" : "Copier le lien"}
              </button>
              {kept && link.questions !== withQuestions && (
                <button type="button" className="export-cancel" data-action="replay-update" disabled={busy} onClick={() => void create()}>Mettre à jour</button>
              )}
              <button type="button" className="export-cancel" data-action="replay-stop" disabled={busy} onClick={() => void stop()}>Arrêter le partage</button>
            </>
          ) : (
            <>
              <button type="button" className="export-go" data-action="replay-create" disabled={busy || !kept || link === undefined} onClick={() => void create()}>
                Partager le replay
              </button>
              <button type="button" className="export-cancel" onClick={onClose}>Annuler</button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
