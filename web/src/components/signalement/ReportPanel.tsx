"use client";
// B0e: « Signaler un problème » (menu « ⋯ » of the lesson, the end card): a category, a free
// text; the lesson, its board and its step are joined automatically. Sent to the API (kept,
// e-mailed to the team; 5 per hour per account).
import { useState } from "react";

import { AccountDialog } from "@/components/compte/AccountDialog";
import { CATEGORIES, sendReport, type Category, type ReportContext } from "@/lib/signalement/signalement";

import "./signalement.css";

export function ReportPanel({ context, onClose, className = "panel report" }: { context: ReportContext; onClose: () => void; className?: string }) {
  const [category, setCategory] = useState<Category>("erreur");
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState("");
  const [error, setError] = useState("");
  const [account, setAccount] = useState(false);
  const submit = async () => {
    setBusy(true);
    setError("");
    const out = await sendReport(category, text, context, window.location.pathname);
    setBusy(false);
    if (out.ok) setDone(out.message);
    else {
      setError(out.message);
      if (out.code === "compte") setAccount(true);
    }
  };
  return (
    <aside className={className} aria-label="Signaler un problème" data-testid="report-panel">
      <div className="panel-head"><h2>Signaler un problème</h2><button className="icon-btn" onClick={onClose} aria-label="Fermer">×</button></div>
      {done ? (
        <p role="status" data-testid="report-sent">{done}</p>
      ) : (
        <>
          <fieldset className="report-kinds">
            <legend className="muted">Quel genre de problème ?{context.step ? ` (étape ${context.step})` : ""}</legend>
            {CATEGORIES.map((c) => (
              <label key={c.value} className="check">
                <input type="radio" name="report-kind" value={c.value} data-report={c.value} checked={category === c.value} onChange={() => setCategory(c.value)} /> {c.label}
              </label>
            ))}
          </fieldset>
          <textarea value={text} onChange={(e) => setText(e.target.value)} rows={4} maxLength={2000} aria-label="Ce qui ne va pas"
            data-field="report-text" placeholder="Un calcul faux, un dessin qui déborde, une phrase pas claire…" />
          <button className="text-btn primary" data-action="report-send" onClick={() => void submit()} disabled={!text.trim() || busy}>Envoyer</button>
          {error && <p className="report-error" role="alert" data-testid="report-error">{error}</p>}
        </>
      )}
      {account && <AccountDialog reason="reglages" onClose={() => setAccount(false)} />}
    </aside>
  );
}
