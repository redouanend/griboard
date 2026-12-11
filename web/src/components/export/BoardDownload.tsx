"use client";
// B1 (DECISIONS 11/12 03 h 10): « Télécharger » the board, from the lesson's menu (« ⋯ ») and
// from the end of the lesson (A3). A small window on our cream paper: image (PNG) or PDF (A4
// pages, or one tall page), a progress bar while the file is made in the browser. The board is
// drawn whole off screen (no camera), then exported (lib/export/board-export.ts).
import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { createRoot } from "react-dom/client";

import { EXPORT_FORMATS, exportBoard, saveFile, type ExportFormat } from "@/lib/export/board-export";
import { boardSource } from "@/lib/export/source";

import "./export.css";

const frame = () => new Promise<void>((ok) => requestAnimationFrame(() => ok()));

/** Draws the lesson's board whole off screen and hands its SVG to `take`; always cleaned up. */
export async function withWholeBoard<T>(render: () => React.ReactElement, take: (svg: SVGSVGElement) => Promise<T>): Promise<T> {
  const host = document.createElement("div");
  host.setAttribute("aria-hidden", "true");
  host.dataset.testid = "export-source";
  host.style.cssText = "position:fixed;left:-20000px;top:0;width:1600px;pointer-events:none;opacity:0;";
  document.body.appendChild(host);
  const root = createRoot(host);
  try {
    root.render(render());
    for (let i = 0; i < 40 && !host.querySelector("svg.board"); i++) await frame();
    await frame();
    await frame();
    await document.fonts?.ready;
    const svg = host.querySelector<SVGSVGElement>("svg.board");
    if (!svg) throw new Error("board");
    return await take(svg);
  } finally {
    root.unmount();
    host.remove();
  }
}

export function BoardDownload({ className, label = "Télécharger", icon, testid = "download-open", onOpen }: {
  className: string;
  label?: string;
  icon?: string; // the big buttons of the end show one
  testid?: string;
  onOpen?: () => void;
}) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" className={className} data-action="download" data-testid={testid}
        onClick={() => { onOpen?.(); setOpen(true); }}>
        {icon && <span aria-hidden="true">{icon}</span>}{label}
      </button>
      {open && typeof document !== "undefined" && createPortal(<DownloadDialog onClose={() => setOpen(false)} />, document.body)}
    </>
  );
}

function DownloadDialog({ onClose }: { onClose: () => void }) {
  const [format, setFormat] = useState<ExportFormat>("png");
  const [progress, setProgress] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [done, setDone] = useState("");
  const busy = progress !== null;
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
  const go = async () => {
    const source = boardSource();
    setError("");
    setDone("");
    if (!source) {
      setError("Le tableau n'est pas encore prêt.");
      return;
    }
    setProgress(0.05);
    try {
      const file = await withWholeBoard(source.render, (svg) =>
        exportBoard(svg, { format, title: source.title, paper: source.paper, blocks: source.blocks, onProgress: setProgress }));
      saveFile(file.blob, file.name);
      setDone(file.name);
    } catch {
      setError("Le fichier n'a pas pu être préparé. Réessaie, ou choisis l'autre format.");
    } finally {
      setProgress(null);
    }
  };
  return (
    <div className="export-backdrop" onClick={(e) => { if (e.target === e.currentTarget && !busy) onClose(); }}>
      <div className="export-card" role="dialog" aria-modal="true" aria-labelledby="export-title" data-testid="download-dialog">
        <button type="button" className="export-close" aria-label="Fermer" onClick={onClose}>×</button>
        <h2 id="export-title">Garder ton tableau</h2>
        <p className="export-lead">Le fichier est fait ici, dans ton navigateur, avec les formules et l&apos;écriture du tableau.</p>
        <fieldset className="export-formats" disabled={busy}>
          <legend className="sr-only">Format</legend>
          {EXPORT_FORMATS.map((f) => (
            <label key={f.key} className="export-format" data-checked={format === f.key ? "1" : "0"}>
              <input type="radio" name="export-format" value={f.key} checked={format === f.key} onChange={() => setFormat(f.key)}
                data-format={f.key} />
              <span className="export-format-label">{f.label}</span>
              <span className="export-format-hint">{f.hint}</span>
            </label>
          ))}
        </fieldset>
        {busy && (
          <div className="export-progress" role="status" data-testid="export-progress">
            <span>Je prépare ton fichier…</span>
            <progress max={1} value={progress ?? 0} aria-label="Préparation du fichier" />
          </div>
        )}
        {error && <p className="export-error" role="alert" data-testid="export-error">{error}</p>}
        {done && !busy && <p className="export-done" role="status" data-testid="export-done">C&apos;est prêt : {done}</p>}
        <div className="export-actions">
          <button type="button" className="export-go" data-action="download-go" disabled={busy} onClick={() => void go()}>Télécharger</button>
          <button type="button" className="export-cancel" onClick={onClose}>{done ? "Fermer" : "Annuler"}</button>
        </div>
      </div>
    </div>
  );
}
